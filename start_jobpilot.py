"""Start the personal Windows workspace from a source checkout."""
import os
from getpass import getpass

import uvicorn

from init_db import initialize
from local_access import configure_password


if __name__ == "__main__":
    configure_password()
    if not os.getenv("DEEPSEEK_API_KEY"):
        key = getpass("DeepSeek API Key（输入隐藏，回车跳过聊天）：")
        if key:
            os.environ["DEEPSEEK_API_KEY"] = key
    initialize()
    print("JobPilot 工作台 http://127.0.0.1:8000/  用户名 jobpilot")
    uvicorn.run("app:app", host="127.0.0.1", port=8000, workers=1, proxy_headers=False)
