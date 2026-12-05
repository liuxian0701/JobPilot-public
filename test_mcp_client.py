import asyncio
import sys
import json
from fastmcp import Client
from fastmcp.client.transports import StdioTransport

transport = StdioTransport(
    command=sys.executable,
    args=["nowcoder_mcp.py"]
)

client = Client(transport)


async def main():
    async with client:
        result = await client.call_tool(
            "get_discuss_details",
            {
                "content_id": "955480505846091776"
            }
        )

        data = result.structured_content

        with open("post.json", "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)

        print("帖子保存成功！")


if __name__ == "__main__":
    asyncio.run(main())
