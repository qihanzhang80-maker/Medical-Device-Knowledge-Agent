"""
企业微信消息加解密。
实现官方文档的 SHA1 签名验证和 AES-256-CBC 消息加解密。
使用 cryptography 库，兼容 Windows/Linux/Mac。
"""
from __future__ import annotations
import base64
import hashlib
import os
import struct
import time
import xml.etree.ElementTree as ET
from typing import Optional
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from app.config import settings


class WeChatWorkCrypto:

    def __init__(self) -> None:
        self.token = settings.wecom_token
        self.encoding_aes_key = settings.wecom_encoding_aes_key
        self.corp_id = settings.wecom_corp_id
        if self.encoding_aes_key:
            self._aes_key = base64.b64decode(self.encoding_aes_key + "=")

    def verify_signature(self, timestamp: str, nonce: str, msg_encrypt: str, signature: str) -> bool:
        """验证企业微信消息签名。"""
        token = self.token
        items = sorted([token, timestamp, nonce, msg_encrypt])
        computed = hashlib.sha1("".join(items).encode("utf-8")).hexdigest()
        return computed == signature

    def verify_url_signature(self, timestamp: str, nonce: str, echostr: str, signature: str) -> bool:
        """验证 URL 接入签名（GET 请求）。加密模式需把 echostr 纳入签名。"""
        if self.encoding_aes_key and echostr:
            items = sorted([self.token, timestamp, nonce, echostr])
        else:
            items = sorted([self.token, timestamp, nonce])
        computed = hashlib.sha1("".join(items).encode("utf-8")).hexdigest()
        return computed == signature

    def decrypt_message(self, encrypt_msg: str) -> str:
        """AES-256-CBC 解密消息体。"""
        aes_key = self._aes_key
        cipher_text = base64.b64decode(encrypt_msg)
        iv = aes_key[:16]
        cipher = Cipher(algorithms.AES(aes_key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        plaintext = decryptor.update(cipher_text) + decryptor.finalize()
        # 去掉随机字符串（前16字节）和 PKCS7 padding
        plaintext = self._pkcs7_unpad(plaintext)
        # 结构：16字节随机 + 4字节消息长度 + 消息体 + corp_id
        msg_len = struct.unpack(">I", plaintext[16:20])[0]
        message = plaintext[20: 20 + msg_len].decode("utf-8")
        return message

    def encrypt_message(self, reply_msg: str, timestamp: Optional[str] = None, nonce: Optional[str] = None) -> str:
        """加密回复消息体，返回 XML 字符串。"""
        timestamp = timestamp or str(int(time.time()))
        nonce = nonce or os.urandom(8).hex()
        aes_key = self._aes_key
        iv = aes_key[:16]

        random_str = os.urandom(16)
        msg_bytes = reply_msg.encode("utf-8")
        corp_id_bytes = self.corp_id.encode("utf-8")
        msg_len = struct.pack(">I", len(msg_bytes))
        plaintext = random_str + msg_len + msg_bytes + corp_id_bytes
        plaintext = self._pkcs7_pad(plaintext)

        cipher = Cipher(algorithms.AES(aes_key), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        cipher_text = encryptor.update(plaintext) + encryptor.finalize()
        encrypt_msg = base64.b64encode(cipher_text).decode("utf-8")

        items = sorted([self.token, timestamp, nonce, encrypt_msg])
        signature = hashlib.sha1("".join(items).encode("utf-8")).hexdigest()

        return (
            f"<xml>"
            f"<Encrypt><![CDATA[{encrypt_msg}]]></Encrypt>"
            f"<MsgSignature><![CDATA[{signature}]]></MsgSignature>"
            f"<TimeStamp>{timestamp}</TimeStamp>"
            f"<Nonce><![CDATA[{nonce}]]></Nonce>"
            f"</xml>"
        )

    @staticmethod
    def _pkcs7_pad(data: bytes, block_size: int = 32) -> bytes:
        pad_len = block_size - len(data) % block_size
        return data + bytes([pad_len] * pad_len)

    @staticmethod
    def _pkcs7_unpad(data: bytes) -> bytes:
        pad_len = data[-1]
        return data[:-pad_len]


crypto = WeChatWorkCrypto()
