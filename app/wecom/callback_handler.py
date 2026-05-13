"""
企业微信消息回调处理。
支持明文模式（开发测试）和加密模式（生产）。
"""
from __future__ import annotations
import logging
import xml.etree.ElementTree as ET
from typing import Optional
from app.wecom.crypto import crypto
from app.config import settings

logger = logging.getLogger(__name__)


class WeComCallbackHandler:

    def handle_url_verification(
        self, msg_signature: str, timestamp: str, nonce: str, echostr: str
    ) -> Optional[str]:
        """
        处理企业微信 URL 接入验证（GET 请求）。
        验签成功返回解密后的 echostr，否则返回 None。
        """
        if not settings.wecom_token:
            logger.warning("未配置 WECOM_TOKEN，跳过签名验证，直接返回 echostr（仅限开发）")
            return echostr

        if not crypto.verify_url_signature(timestamp, nonce, echostr, msg_signature):
            logger.error("URL 验证签名失败")
            return None

        # 如果配置了 AES Key，说明是加密模式，需要解密 echostr
        if settings.wecom_encoding_aes_key:
            try:
                return crypto.decrypt_message(echostr)
            except Exception as e:
                logger.error("echostr 解密失败：%s", e)
                return None

        return echostr

    def parse_message(
        self,
        body: bytes,
        msg_signature: Optional[str] = None,
        timestamp: Optional[str] = None,
        nonce: Optional[str] = None,
    ) -> Optional[dict]:
        """
        解析企业微信消息回调体（POST 请求）。
        返回标准化消息字典，解析失败返回 None。
        """
        try:
            root = ET.fromstring(body)
        except ET.ParseError as e:
            logger.error("XML 解析失败：%s", e)
            return None

        # 加密模式
        encrypt_node = root.find("Encrypt")
        if encrypt_node is not None and encrypt_node.text:
            if not settings.wecom_encoding_aes_key:
                logger.warning("收到加密消息但未配置 AES Key")
                return None
            if msg_signature and not crypto.verify_signature(timestamp, nonce, encrypt_node.text, msg_signature):
                logger.error("消息签名验证失败")
                return None
            try:
                decrypted_xml = crypto.decrypt_message(encrypt_node.text)
                root = ET.fromstring(decrypted_xml)
            except Exception as e:
                logger.error("消息解密失败：%s", e)
                return None

        def get_text(tag: str) -> str:
            node = root.find(tag)
            return node.text.strip() if node is not None and node.text else ""

        msg = {
            "from_user": get_text("FromUserName"),
            "to_user": get_text("ToUserName"),
            "msg_type": get_text("MsgType"),
            "msg_id": get_text("MsgId"),
            "create_time": get_text("CreateTime"),
        }

        if msg["msg_type"] == "text":
            msg["content"] = get_text("Content")
        elif msg["msg_type"] == "event":
            msg["event"] = get_text("Event")
            msg["event_key"] = get_text("EventKey")
        else:
            logger.info("忽略非文本消息类型：%s", msg["msg_type"])
            return None

        return msg

    def build_text_reply(self, to_user: str, from_user: str, content: str) -> str:
        """构建文本回复 XML（明文模式）。"""
        import time
        ts = int(time.time())
        return (
            f"<xml>"
            f"<ToUserName><![CDATA[{to_user}]]></ToUserName>"
            f"<FromUserName><![CDATA[{from_user}]]></FromUserName>"
            f"<CreateTime>{ts}</CreateTime>"
            f"<MsgType><![CDATA[text]]></MsgType>"
            f"<Content><![CDATA[{content}]]></Content>"
            f"</xml>"
        )


callback_handler = WeComCallbackHandler()
