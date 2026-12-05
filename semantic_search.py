import sqlite3
import numpy as np
from pathlib import Path
from contextlib import closing
from functools import lru_cache
from collections import Counter
from sentence_transformers import SentenceTransformer
from embedding_model import MODEL_NAME, MODEL_REVISION

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "jobpilot.db"

QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："

SYNONYMS = {
    "胡说八道": "幻觉",
    "瞎编": "幻觉",
    "编造答案": "幻觉",
    "智能体": "Agent",
    "工具调用": "Function Calling",
    "检索增强生成": "RAG",
    "文本向量化": "Embedding",
    "重排序": "Rerank"
}


@lru_cache(maxsize=1)
def get_model():
    return SentenceTransformer(
        MODEL_NAME,
        revision=MODEL_REVISION,
        device="cpu",
        local_files_only=True
    )


def expand_query(question):
    terms = []

    for word, synonym in SYNONYMS.items():
        if word.lower() in question.lower():
            terms.append(synonym)

    return list(dict.fromkeys(terms))


def semantic_search(question, top_k=5):

    with closing(sqlite3.connect(DB_FILE)) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT
                p.id AS post_id,
                p.title,
                p.url,
                c.chunk_id,
                c.content,
                e.embedding
            FROM chunk_embeddings AS e
            JOIN post_chunks AS c
                ON e.chunk_id = c.chunk_id
            JOIN posts AS p
                ON c.post_id = p.id
            WHERE e.model_name = ?
                AND e.dimension = 512
        """, (MODEL_NAME,)).fetchall()

    if not rows:
        return []

    model = get_model()

    # 查询扩展
    extra_terms = expand_query(question)

    queries = [question]

    if extra_terms:
        expanded = question + " " + " ".join(extra_terms)
        queries.append(expanded)

    query_vectors = model.encode(
        [QUERY_PREFIX + q for q in queries],
        normalize_embeddings=True
    )

    results = []

    for row in rows:

        vector = np.frombuffer(
            row["embedding"],
            dtype="<f4"
        )

        # 计算向量相似度
        score = float(np.max(query_vectors @ vector))

        # 关键词加权
        text = (
            (row["title"] or "") + " " + row["content"]
        ).lower()

        keyword_bonus = min(
            0.15,
            sum(
                0.15
                for term in extra_terms
                if term.lower() in text
            )
        )

        results.append({
            "post_id": row["post_id"],
            "title": row["title"],
            "url": row["url"],
            "chunk_id": row["chunk_id"],
            "content": row["content"],
            "score": score,
            "rank_score": score + keyword_bonus
        })

    results.sort(
        key=lambda item: item["rank_score"],
        reverse=True
    )

    # 限制同一篇帖子最多返回两个文本块
    selected = []
    source_count = Counter()

    for item in results:

        if source_count[item["post_id"]] >= 2:
            continue

        selected.append(item)
        source_count[item["post_id"]] += 1

        if len(selected) >= top_k:
            break

    return selected


def main():

    print("========== JobPilot 优化版语义检索 ==========")

    while True:

        question = input(
            "\n请输入你的问题（exit退出）："
        ).strip()

        if question.lower() == "exit":
            break

        if not question:
            continue

        terms = expand_query(question)

        if terms:
            print("查询扩展词：" + "、".join(terms))

        results = semantic_search(question)

        print(f"\n找到 {len(results)} 个相关文本块")

        for index, item in enumerate(results, 1):

            print("-" * 50)
            print(f"排名：{index}")
            print(f"向量相似度：{item['score']:.4f}")
            print(f"综合得分：{item['rank_score']:.4f}")
            print(f"标题：{item['title']}")
            print(f"内容：{item['content']}")
            print(f"来源：{item['url']}")


if __name__ == "__main__":
    main()
