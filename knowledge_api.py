"""Read-only post browsing and single-worker collection jobs for the web workspace."""
from collections import OrderedDict
from contextlib import closing
import sqlite3
from threading import Lock
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from pydantic import BaseModel, Field

from execution_trace import ExecutionTrace
from update_knowledge import DB_FILE, UpdateBusy, update_knowledge

router = APIRouter(prefix="/api")
PAGE_SIZE = 10


@router.get("/posts")
def list_posts(q: str = Query("", max_length=200), page: int = Query(1, ge=1)):
    term = q.strip()
    where = " WHERE instr(lower(coalesce(title,'')), lower(?)) OR instr(lower(coalesce(content,'')), lower(?))" if term else ""
    args = (term, term) if term else ()
    with closing(sqlite3.connect(DB_FILE)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        total = db.execute("SELECT count(*) FROM posts" + where, args).fetchone()[0]
        pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        page = min(page, pages)
        rows = db.execute(
            "SELECT id, title, imported_at, substr(content,1,140) AS excerpt FROM posts" + where
            + " ORDER BY id DESC LIMIT ? OFFSET ?", (*args, PAGE_SIZE, (page - 1) * PAGE_SIZE)
        ).fetchall()
    return {"items": [dict(row) for row in rows], "page": page, "pages": pages, "total": total}


@router.get("/posts/{post_id}")
def read_post(post_id: int):
    with closing(sqlite3.connect(DB_FILE)) as db:
        db.row_factory = sqlite3.Row
        post = db.execute("SELECT id,title,content,url,imported_at FROM posts WHERE id=?", (post_id,)).fetchone()
    if post is None:
        raise HTTPException(404, "帖子不存在")
    return dict(post)


class CollectionRequest(BaseModel):
    request_id: UUID
    query: str = Field(min_length=1, max_length=200)
    limit: int = Field(ge=1, le=10, strict=True)


jobs = OrderedDict()
jobs_lock = Lock()


def job_view(job):
    return {**job, "steps": job["steps"].snapshot()}


def collect(job):
    try:
        result = update_knowledge(job["query"], job["limit"], job["steps"])
        final = {"status": "done" if result["更新状态"] == "更新完成" else "partial", "result": result}
    except UpdateBusy:
        final = {"status": "failed", "error": "已有知识库更新正在执行，请在完成后重试。"}
    except Exception as exc:
        print(f"采集异常：{type(exc).__name__}")
        final = {"status": "failed", "error": "采集未能完成，请检查后端日志。"}
    with jobs_lock:
        job.update(final)


@router.post("/collections", status_code=202)
def start_collection(request: CollectionRequest, tasks: BackgroundTasks):
    query = request.query.strip()
    if not query or "\n" in query or "\r" in query:
        raise HTTPException(400, "请输入单行采集关键词")
    with jobs_lock:
        job = jobs.get(request.request_id)
        if job:
            if (query, request.limit) != (job["query"], job["limit"]):
                raise HTTPException(409, "该请求编号已用于其他采集")
            return job_view(job)
        if any(item["status"] == "running" for item in jobs.values()):
            raise HTTPException(409, "已有采集任务正在运行")
        job = {"id": str(request.request_id), "status": "running", "query": query,
               "limit": request.limit, "steps": ExecutionTrace()}
        jobs[request.request_id] = job
        if len(jobs) > 64:
            jobs.popitem(last=False)
        tasks.add_task(collect, job)
        return job_view(job)


@router.get("/collections/{job_id}")
def collection_status(job_id: UUID):
    with jobs_lock:
        job = jobs.get(job_id)
        if job is None:
            raise HTTPException(404, "当前服务没有这次采集记录，请核对知识库。")
        return job_view(job)
