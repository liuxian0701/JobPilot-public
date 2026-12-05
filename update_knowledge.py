import os
import sys
import asyncio
import sqlite3
import subprocess
from pathlib import Path
from contextlib import closing, contextmanager

from execution_trace import ExecutionTrace

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "jobpilot.db"


def run_script(filename, input_text=None):

    result = subprocess.run(
        [sys.executable, str(BASE_DIR / filename)],
        input=input_text,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        cwd=BASE_DIR,
        env={**os.environ, "PYTHONUTF8": "1"},
        timeout=600
    )

    print(result.stdout)

    if result.returncode != 0:
        raise RuntimeError(
            f"{filename} 执行失败：{result.stderr}"
        )

    return result.stdout


def get_counts():

    with closing(sqlite3.connect(DB_FILE)) as conn:
        conn.execute("BEGIN")
        return {
            "帖子数量": conn.execute(
                "SELECT COUNT(*) FROM posts"
            ).fetchone()[0],

            "文本块数量": conn.execute(
                "SELECT COUNT(*) FROM post_chunks"
            ).fetchone()[0],

            "向量数量": conn.execute(
                "SELECT COUNT(*) FROM chunk_embeddings"
            ).fetchone()[0]
        }


def needs_rebuild():

    with closing(sqlite3.connect(DB_FILE)) as conn:

        missing_chunks = conn.execute("""
            SELECT COUNT(*) FROM posts AS p
            WHERE NOT EXISTS (
                SELECT 1 FROM post_chunks AS c
                WHERE c.post_id = p.id
            )
        """).fetchone()[0]

        missing_embeddings = conn.execute("""
            SELECT COUNT(*) FROM post_chunks AS c
            WHERE NOT EXISTS (
                SELECT 1 FROM chunk_embeddings AS e
                WHERE e.chunk_id = c.chunk_id
                AND e.dimension = 512
                AND e.model_name = 'BAAI/bge-small-zh-v1.5'
            )
        """).fetchone()[0]

        return bool(missing_chunks or missing_embeddings)


class UpdateBusy(RuntimeError):
    pass


@contextmanager
def update_guard():
    # A separate SQLite lock allows readers of the actual knowledge base to proceed.
    # The OS releases the transaction even if the updater process exits unexpectedly.
    with closing(sqlite3.connect(DB_FILE.with_suffix(".update.lock"), timeout=0)) as lock:
        try:
            lock.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as exc:
            if exc.sqlite_errorcode not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise
            raise UpdateBusy("已有知识库更新正在执行") from exc
        yield


def update_knowledge(query, limit=5, trace=None):
    from collect_posts import collect_posts

    query = query.strip()
    if not query or len(query) > 200 or "\n" in query or "\r" in query:
        raise ValueError("搜索关键词无效")
    if type(limit) is not int or not 1 <= limit <= 10:
        raise ValueError("采集数量必须在1到10之间")

    trace = trace or ExecutionTrace()
    with update_guard():
        before = get_counts()
        with trace.step("collect_posts") as finish:
            collected = asyncio.run(collect_posts(query, limit))
            added = collected["新增帖子数量"]
            duplicates = collected["重复帖子数量"]
            failed = collected["采集失败数量"]
            partial = collected["采集中断"] or failed > 0
            summary = f"新增 {added} 篇，重复 {duplicates} 篇，失败 {failed} 篇"
            if collected["采集中断"]:
                summary = "采集中断。" + summary
            finish(summary, "partial" if partial else "done")

        index_status = "无需重建"
        try:
            if added or needs_rebuild():
                with trace.step("build_chunks") as finish:
                    run_script("build_chunks.py")
                    finish(f"库内共 {get_counts()['文本块数量']} 个文本块")
                with trace.step("build_embeddings") as finish:
                    run_script("build_embeddings.py")
                    if needs_rebuild():
                        raise RuntimeError("索引不完整")
                    finish(f"库内共 {get_counts()['向量数量']} 个向量")
                index_status = "已更新"
        except Exception as exc:
            print(f"索引更新失败：{type(exc).__name__}")
            index_status = "更新失败"
            partial = True

        return {
            **collected,
            "搜索关键词": query,
            "处理上限": limit,
            "索引状态": index_status,
            "更新状态": "部分完成" if partial else "更新完成",
            "更新前": before,
            "更新后": get_counts(),
        }


def main():

    query = input("请输入更新关键词：").strip()

    try:
        result = update_knowledge(query, limit=5)

        print("\n========== 知识库更新报告 ==========")

        for key, value in result.items():
            print(f"{key}：{value}")

    except Exception as error:
        print(f"更新失败：{error}")


if __name__ == "__main__":
    main()
