"""Create an empty JobPilot knowledge base without replacing existing records."""
import sqlite3
from contextlib import closing
from pathlib import Path

DB_FILE = Path(__file__).resolve().with_name("jobpilot.db")


def initialize():
    with closing(sqlite3.connect(DB_FILE)) as db, db:
        db.executescript("""
            BEGIN;
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_key TEXT UNIQUE NOT NULL,
                title TEXT, content TEXT, url TEXT, rc_type TEXT,
                imported_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS post_chunks (
                chunk_id TEXT PRIMARY KEY,
                post_id INTEGER NOT NULL REFERENCES posts(id),
                chunk_index INTEGER NOT NULL, content TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS chunk_embeddings (
                chunk_id TEXT PRIMARY KEY REFERENCES post_chunks(chunk_id) ON DELETE CASCADE,
                model_name TEXT NOT NULL, dimension INTEGER NOT NULL, embedding BLOB NOT NULL
            );
        """)


if __name__ == "__main__":
    initialize()
    print("知识库表已就绪。")
