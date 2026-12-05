import os
from pathlib import Path
from uuid import UUID, uuid4
from threading import Lock

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agent import run_turn, MAX_HISTORY
from execution_trace import ExecutionTrace
from knowledge_api import router as knowledge_router
from local_access import LocalAccess
from rag_answer import check_citations
from update_knowledge import get_counts


app = FastAPI(
    title="JobPilot",
    description="基于RAG与Agent的智能就业助手",
    version="1.0.0"
)

sessions = {}
executions = {}
executions_lock = Lock()
app.include_router(knowledge_router)
app.add_middleware(LocalAccess)
agent_lock = Lock()
WEB_DIR = Path(__file__).resolve().parent / "web"
app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    session_id: str | None = None
    execution_id: UUID | None = None


@app.get("/", response_class=FileResponse)
def home():
    return FileResponse(WEB_DIR / "index.html", media_type="text/html", headers={
        "Content-Security-Policy": "default-src 'self'; object-src 'none'; "
                                   "base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
        "Referrer-Policy": "no-referrer",
    })


@app.delete("/api/sessions/{session_id}", status_code=204)
def clear_session(session_id: str):
    with agent_lock:
        sessions.pop(session_id, None)
    return Response(status_code=204)


@app.get("/api/stats")
def database_stats():
    return get_counts()


@app.get("/api/executions/{execution_id}")
def execution_steps(execution_id: UUID):
    with executions_lock:
        trace = executions.get(execution_id)
    if trace is None:
        raise HTTPException(404, "执行记录已结束或尚未开始")
    return {"steps": trace.snapshot()}


@app.post("/api/chat")
def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="问题不能为空"
        )

    api_key = os.getenv("DEEPSEEK_API_KEY")

    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="服务端尚未配置 API Key"
        )

    with agent_lock:

        session_id = request.session_id or str(uuid4())

        if request.session_id and session_id not in sessions:
            raise HTTPException(
                status_code=404,
                detail="会话不存在，请开启新对话"
            )

        history = sessions.get(session_id, [])
        trace = ExecutionTrace()
        with executions_lock:
            if request.execution_id:
                executions[request.execution_id] = trace

        try:

            answer, references, goal = run_turn(
                question,
                api_key,
                history,
                trace
            )

            cited_refs, invalid_ids = check_citations(
                answer,
                references
            )

            history.append({
                "question": question,
                "goal": goal,
                "answer": answer
            })

            sessions[session_id] = history[-MAX_HISTORY:]

            return {
                "session_id": session_id,
                "answer": answer,
                "references": cited_refs,
                "steps": trace.snapshot(),
                "invalid_citations": sorted(invalid_ids),
                "history_count": len(sessions[session_id])
            }

        except Exception as error:

            print(f"Agent 执行失败：{type(error).__name__}")

            return JSONResponse(status_code=500, content={
                "detail": "Agent 执行失败，请检查后端日志", "steps": trace.snapshot()
            })
        finally:
            with executions_lock:
                executions.pop(request.execution_id, None)
