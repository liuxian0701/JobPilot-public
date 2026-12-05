import os
import requests
from getpass import getpass

API_URL = "https://api.deepseek.com/chat/completions"
MODEL_NAME = "deepseek-flash"


def get_api_key():
    return os.getenv("DEEPSEEK_API_KEY") or getpass(
        "请输入 API Key（输入时不显示）："
    )


def ask_llm(messages, api_key, *, json_output=False):

    response = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": MODEL_NAME,
            "messages": messages,
            **({"response_format": {"type": "json_object"}} if json_output else {}),
            "thinking": {"type": "disabled"},
            "stream": False
        },
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    return data["choices"][0]["message"]["content"]


def main():

    api_key = get_api_key()

    messages = [
        {
            "role": "system",
            "content": "你是JobPilot智能就业助手。"
        },
        {
            "role": "user",
            "content": "请用一句话介绍你自己。"
        }
    ]

    try:
        answer = ask_llm(messages, api_key)
        print("\n模型回答：")
        print(answer)

    except Exception as error:
        print(f"调用失败：{error}")


if __name__ == "__main__":
    main()
