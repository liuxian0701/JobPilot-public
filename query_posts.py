import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "jobpilot.db"


def search_posts(keyword, limit=10):
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT id, title, content, url
            FROM posts
            WHERE title LIKE ? OR content LIKE ?
            ORDER BY id DESC
            LIMIT ?
        """, (f"%{keyword}%", f"%{keyword}%", limit)).fetchall()

        return [dict(row) for row in rows]


def main():
    if not DB_FILE.exists():
        print("数据库不存在，请先运行 import_posts.py")
        return

    keyword = input("请输入查询关键词：").strip()

    if not keyword:
        print("关键词不能为空！")
        return

    posts = search_posts(keyword)

    print(f"\n本次返回 {len(posts)} 篇帖子")

    for post in posts:
        print("-" * 50)
        print(f"标题：{post['title']}")
        print(f"正文预览：{post['content'][:200]}")
        print(f"原始链接：{post['url']}")


if __name__ == "__main__":
    main()