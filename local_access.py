"""HTTP boundary for the single-user loopback services."""
import base64
import binascii
import os
import secrets
from getpass import getpass

from starlette.datastructures import Headers, URL
from starlette.responses import PlainTextResponse


def configure_password():
    if not os.environ.get("JOBPILOT_LOCAL_PASSWORD"):
        password = getpass("本次本地登录密码（用户名 jobpilot，输入隐藏）：")
        if not password:
            raise SystemExit("本地登录密码不能为空。")
        os.environ["JOBPILOT_LOCAL_PASSWORD"] = password


class LocalAccess:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        headers = Headers(scope=scope)
        url = URL(scope=scope)
        origin = headers.get("origin")
        if url.hostname not in {"127.0.0.1", "localhost", "::1"} or (
            origin and origin != f"{url.scheme}://{url.netloc}"
        ):
            response = PlainTextResponse("仅允许本机同源访问", status_code=403)
        elif not (password := os.getenv("JOBPILOT_LOCAL_PASSWORD")):
            response = PlainTextResponse("请通过 start_jobpilot.py 配置本地登录密码", status_code=503)
        else:
            scheme, _, token = headers.get("authorization", "").partition(" ")
            try:
                credentials = base64.b64decode(token, validate=True)
            except (ValueError, binascii.Error):
                credentials = b""
            if scheme.lower() == "basic" and secrets.compare_digest(
                credentials, ("jobpilot:" + password).encode("utf-8")
            ):
                return await self.app(scope, receive, send)
            response = PlainTextResponse("需要本地登录", status_code=401, headers={
                "WWW-Authenticate": 'Basic realm="JobPilot", charset="UTF-8"',
                "Cache-Control": "no-store",
            })
        await response(scope, receive, send)
