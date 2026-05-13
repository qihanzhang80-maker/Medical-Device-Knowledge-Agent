"""
企业微信应用消息发送。
支持文本和 Markdown 格式，Access Token 自动缓存刷新（2小时有效期）。
"""
from __future__ import annotations
import time
import logging
import httpx
from app.config import settings

logger = logging.getLogger(__name__)

WECOM_API_BASE = "https://qyapi.weixin.qq.com/cgi-bin"


class WeComMessageSender:

    def __init__(self) -> None:
        self._access_token: str = ""
        self._token_expires_at: float = 0.0
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=10.0)
        return self._client

    async def _get_access_token(self) -> str:
        if time.time() < self._token_expires_at and self._access_token:
            return self._access_token

        if not settings.wecom_corp_id or not settings.wecom_secret:
            logger.warning("未配置企业微信 CorpId/Secret，跳过 token 获取")
            return ""

        client = await self._get_client()
        resp = await client.get(
            f"{WECOM_API_BASE}/gettoken",
            params={"corpid": settings.wecom_corp_id, "corpsecret": settings.wecom_secret},
        )
        data = resp.json()
        if data.get("errcode", -1) != 0:
            logger.error("获取企业微信 Access Token 失败：%s", data)
            return ""

        self._access_token = data["access_token"]
        self._token_expires_at = time.time() + data.get("expires_in", 7200) - 60
        return self._access_token

    async def send_text(self, user_id: str, content: str) -> bool:
        """向指定企业微信用户发送文本消息。"""
        token = await self._get_access_token()
        if not token:
            logger.warning("无法获取 Access Token，消息未发送")
            return False

        client = await self._get_client()
        payload = {
            "touser": user_id,
            "msgtype": "text",
            "agentid": settings.wecom_agent_id,
            "text": {"content": content},
        }
        resp = await client.post(
            f"{WECOM_API_BASE}/message/send",
            params={"access_token": token},
            json=payload,
        )
        data = resp.json()
        if data.get("errcode", -1) != 0:
            logger.error("企业微信消息发送失败：%s", data)
            return False
        return True

    async def send_markdown(self, user_id: str, content: str) -> bool:
        """发送 Markdown 格式消息（企业微信 Markdown 语法）。"""
        token = await self._get_access_token()
        if not token:
            return False

        client = await self._get_client()
        payload = {
            "touser": user_id,
            "msgtype": "markdown",
            "agentid": settings.wecom_agent_id,
            "markdown": {"content": content},
        }
        resp = await client.post(
            f"{WECOM_API_BASE}/message/send",
            params={"access_token": token},
            json=payload,
        )
        data = resp.json()
        if data.get("errcode", -1) != 0:
            logger.error("企业微信 Markdown 消息发送失败：%s", data)
            return False
        return True

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()


message_sender = WeComMessageSender()
