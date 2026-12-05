import sqlite3
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
JSON_FILE = BASE_DIR / "collected_posts.json"
DB_FILE = BASE_DIR / "jobpilot.db"


def main():
    with JSON_FILE.open("r", encoding="utf-8") as file:
        posts = json.load(file)

    with sqlite3.connect(DB_FILE) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_key TEXT UNIQUE NOT NULL,
                title TEXT,
                content TEXT,
                url TEXT,
                rc_type TEXT,
                imported_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        old_count = conn.execute(
            "SELECT COUNT(*) FROM posts"
        ).fetchone()[0]

        skipped = 0

        for post in posts:
            title = post.get("title") or "无标题"
            content = post.get("content") or ""
            url = post.get("url") or ""
            rc_type = str(post.get("rc_type", ""))

            post_id = post.get("content_id") or post.get("uuid")

            if url:
                post_key = url.split("?")[0].rstrip("/")
            elif post_id:
                post_key = f"{rc_type}:{post_id}"
            else:
                skipped += 1
                continue

            if not isinstance(content, str) or not content.strip():
                skipped += 1
                continue

            conn.execute("""
                INSERT OR IGNORE INTO posts
                (post_key, title, content, url, rc_type)
                VALUES (?, ?, ?, ?, ?)
            """, (post_key, title, content, url, rc_type))

        conn.commit()

        total = conn.execute(
            "SELECT COUNT(*) FROM posts"
        ).fetchone()[0]

        print("========== 数据库导入报告 ==========")
        print(f"JSON帖子数量：{len(posts)}")
        print(f"原有数据数量：{old_count}")
        print(f"本次新增数量：{total - old_count}")
        print(f"无效数据数量：{skipped}")
        print(f"数据库总数量：{total}")
        print(f"数据库位置：{DB_FILE}")


if __name__ == "__main__":
    main()