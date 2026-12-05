import sqlite3
import numpy as np
from pathlib import Path
from contextlib import closing
from sentence_transformers import SentenceTransformer
from embedding_model import MODEL_NAME, MODEL_REVISION

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "jobpilot.db"



def main():
    if not DB_FILE.exists():
        print("数据库不存在！")
        return

    with closing(sqlite3.connect(DB_FILE)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        chunks = conn.execute("""
            SELECT chunk_id, content
            FROM post_chunks
            ORDER BY post_id, chunk_index
        """).fetchall()

        if not chunks:
            print("没有文本块，请先运行 build_chunks.py")
            return

        print(f"待向量化文本块：{len(chunks)}")
        print("正在加载本地 Embedding 模型...")

        model = SentenceTransformer(
            MODEL_NAME,
            revision=MODEL_REVISION,
            device="cpu",
            local_files_only=True
        )

        texts = [chunk[1] for chunk in chunks]

        print("正在进行文本向量化...")

        embeddings = model.encode(
            texts,
            batch_size=16,
            normalize_embeddings=True,
            show_progress_bar=True
        )

        embeddings = np.asarray(embeddings, dtype="<f4")

        if embeddings.shape != (len(chunks), 512):
            raise ValueError("向量维度异常")

        if not np.isfinite(embeddings).all():
            raise ValueError("向量包含无效数值")

        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chunk_embeddings (
                    chunk_id TEXT PRIMARY KEY,
                    model_name TEXT NOT NULL,
                    dimension INTEGER NOT NULL,
                    embedding BLOB NOT NULL,
                    FOREIGN KEY (chunk_id)
                        REFERENCES post_chunks(chunk_id)
                        ON DELETE CASCADE
                )
            """)

            conn.execute("DELETE FROM chunk_embeddings")

            conn.executemany("""
                INSERT INTO chunk_embeddings
                (chunk_id, model_name, dimension, embedding)
                VALUES (?, ?, ?, ?)
            """, [
                (
                    chunk[0],
                    MODEL_NAME,
                    len(vector),
                    vector.tobytes()
                )
                for chunk, vector in zip(chunks, embeddings)
            ])

        total = conn.execute(
            "SELECT COUNT(*) FROM chunk_embeddings"
        ).fetchone()[0]

        print("\n========== 向量化报告 ==========")
        print(f"原始文本块数量：{len(chunks)}")
        print(f"成功保存向量：{total}")
        print(f"向量维度：{embeddings.shape[1]}")
        print(f"使用模型：{MODEL_NAME}")


if __name__ == "__main__":
    main()
