import asyncio
import sys
import sqlite3
from pathlib import Path
from contextlib import closing
from fastmcp import Client
from fastmcp.client.transports import StdioTransport

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "jobpilot.db"

def normalize_url(url):
    return url.split("?")[0].rstrip("/")


async def collect_posts(keyword, limit):
    if not DB_FILE.exists():
        raise RuntimeError("数据库不存在，请先运行 import_posts.py")

    client = Client(StdioTransport(command=sys.executable, args=[str(BASE_DIR / "nowcoder_mcp.py")]))
    interrupted = False

    with closing(sqlite3.connect(DB_FILE)) as conn:

        old_count = conn.execute(
            "SELECT COUNT(*) FROM posts"
        ).fetchone()[0]

        seen = {
            row[0] for row in conn.execute(
                "SELECT post_key FROM posts"
            )
        }

        new_count = 0
        duplicate_count = 0
        failed_count = 0
        processed = 0

        print(f"数据库已有帖子：{old_count}")

        try:
            async with client:
                result = await asyncio.wait_for(
                    client.call_tool(
                        "search",
                        {
                            "query": keyword,
                            "max_pages": 1,
                            "tag": 818,
                            "order": "create"
                        }
                    ),
                    timeout=60
                )

                if result.is_error:
                    raise ValueError("搜索失败")

                records = result.structured_content["records"]

                print(f"搜索到 {len(records)} 条结果")

                for record in records:

                    if processed >= limit:
                        break

                    rc_type = str(record.get("rc_type"))
                    title = record.get("title") or "无标题"

                    if rc_type == "207" and record.get("content_id"):
                        id_field = "content_id"
                        tool_name = "get_discuss_details"
                        post_id = str(record[id_field])
                        url = f"https://www.nowcoder.com/discuss/{post_id}"

                    elif rc_type == "201" and record.get("uuid"):
                        id_field = "uuid"
                        tool_name = "get_feed_details"
                        post_id = str(record[id_field])
                        url = f"https://www.nowcoder.com/feed/main/detail/{post_id}"

                    else:
                        continue

                    processed += 1
                    post_key = normalize_url(url)

                    if post_key in seen or f"{rc_type}:{post_id}" in seen:
                        duplicate_count += 1
                        print(f"跳过重复帖子：{title}")
                        continue

                    print(f"正在采集：{title}")

                    try:
                        detail = await asyncio.wait_for(
                            client.call_tool(
                                tool_name,
                                {id_field: post_id}
                            ),
                            timeout=30
                        )

                        data = detail.structured_content

                        if detail.is_error or not isinstance(data, dict):
                            raise ValueError("帖子详情无效")

                        content = data.get("content")

                        if not isinstance(content, str) or not content.strip():
                            raise ValueError("帖子正文为空")

                        title = data.get("title") or title
                        url = data.get("url") or url
                        post_key = normalize_url(url)

                        with conn:
                            cursor = conn.execute("""
                                INSERT OR IGNORE INTO posts
                                (post_key, title, content, url, rc_type)
                                VALUES (?, ?, ?, ?, ?)
                            """, (
                                post_key,
                                title,
                                content,
                                url,
                                rc_type
                            ))

                        seen.add(post_key)

                        if cursor.rowcount == 1:
                            new_count += 1
                            print("已保存至数据库")
                        else:
                            duplicate_count += 1

                    except Exception as error:
                        failed_count += 1
                        print(f"采集或保存失败：{error}")

                    await asyncio.sleep(1)

        except Exception as error:
            interrupted = True
            print(f"采集任务中断：{type(error).__name__}")

        total = conn.execute(
            "SELECT COUNT(*) FROM posts"
        ).fetchone()[0]

        print("\n========== 采集报告 ==========")
        print(f"历史帖子：{old_count}")
        print(f"新增帖子：{new_count}")
        print(f"重复帖子：{duplicate_count}")
        print(f"失败帖子：{failed_count}")
        print(f"数据库总数：{total}")
        return {
            "新增帖子数量": new_count,
            "重复帖子数量": duplicate_count,
            "采集失败数量": failed_count,
            "已处理数量": processed,
            "采集中断": interrupted,
        }


async def main():
    keyword = input("请输入搜索关键词：").strip()
    if not keyword:
        print("关键词不能为空！")
        return
    try:
        limit = int(input("请输入处理数量（1-10）："))
        if not 1 <= limit <= 10:
            raise ValueError
    except ValueError:
        print("请输入1到10之间的整数！")
        return
    from update_knowledge import update_guard
    with update_guard():
        await collect_posts(keyword, limit)


if __name__ == "__main__":
    asyncio.run(main())
