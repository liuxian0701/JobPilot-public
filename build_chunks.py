import sqlite3
from pathlib import Path
from contextlib import closing

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "jobpilot.db"

CHUNK_SIZE = 400
CHUNK_OVERLAP = 80


def split_text(text):
    chunks = []
    start = 0

    while start < len(text):
        end = start + CHUNK_SIZE
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - CHUNK_OVERLAP

    return chunks


def main():
    if not DB_FILE.exists():
        print("数据库不存在！")
        return

    with closing(sqlite3.connect(DB_FILE)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS post_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    post_id INTEGER NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    FOREIGN KEY (post_id) REFERENCES posts(id)
                )
            """)

            posts = conn.execute("""
                SELECT id, title, content
                FROM posts
            """).fetchall()

            # 重新构建文本块，不删除原始帖子
            conn.execute("DELETE FROM post_chunks")

            total_chunks = 0

            for post_id, title, content in posts:
                chunks = split_text(content)

                for index, chunk in enumerate(chunks):
                    chunk_id = f"{post_id}:{index}"

                    conn.execute("""
                        INSERT INTO post_chunks
                        (chunk_id, post_id, chunk_index, content)
                        VALUES (?, ?, ?, ?)
                    """, (chunk_id, post_id, index, chunk))

                total_chunks += len(chunks)

                print(f"{title}：切分为 {len(chunks)} 个文本块")

        print("\n========== 文本切分报告 ==========")
        print(f"原始帖子数量：{len(posts)}")
        print(f"生成文本块数量：{total_chunks}")
        print(f"文本块最大长度：{CHUNK_SIZE}")
        print(f"文本重叠长度：{CHUNK_OVERLAP}")


if __name__ == "__main__":
    main()