from __future__ import annotations

import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlite3 import IntegrityError

from . import repositories
from .chat_service import stream_reply
from .database import initialize_database
from .schemas import ChatMessageRead, ChatRequest, TaskCreate, TaskRead, TaskStatus, TaskUpdate, UserCreate, UserRead

@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield

app = FastAPI(title="Gen AI Task Manager", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Vite default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def ensure_user(user_id: int) -> None:
    if not repositories.get_user(user_id):
        raise HTTPException(404, "User not found")

@app.get("/health")
def health(): return {"status": "ok"}

@app.post("/api/v1/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate):
    try: return repositories.create_user(**payload.model_dump())
    except IntegrityError: raise HTTPException(409, "A user with this email already exists")

@app.get("/api/v1/users", response_model=list[UserRead])
def users(): return repositories.list_users()

@app.post("/api/v1/tasks", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate):
    ensure_user(payload.user_id)
    data = payload.model_dump(mode="json")
    return repositories.create_task(data)

@app.get("/api/v1/tasks", response_model=list[TaskRead])
def tasks(user_id: int, status: TaskStatus | None = None, scope: str | None = Query(None, pattern="^(this_week|upcoming)$")):
    ensure_user(user_id)
    return repositories.list_tasks(user_id, status, scope)

@app.get("/api/v1/tasks/{task_id}", response_model=TaskRead)
def task(task_id: int, user_id: int):
    result = repositories.get_task(task_id, user_id)
    if not result: raise HTTPException(404, "Task not found")
    return result

@app.patch("/api/v1/tasks/{task_id}", response_model=TaskRead)
def patch_task(task_id: int, user_id: int, payload: TaskUpdate):
    result = repositories.update_task(task_id, user_id, payload.model_dump(exclude_unset=True, mode="json"))
    if not result: raise HTTPException(404, "Task not found")
    return result

@app.delete("/api/v1/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_task(task_id: int, user_id: int):
    if not repositories.delete_task(task_id, user_id): raise HTTPException(404, "Task not found")

@app.get("/api/v1/chat/history", response_model=list[ChatMessageRead])
def chat_history(user_id: int, limit: int = Query(50, ge=1, le=200)):
    ensure_user(user_id)
    return repositories.recent_messages(user_id, limit)

@app.post("/api/v1/chat/stream")
def chat_stream(payload: ChatRequest):
    ensure_user(payload.user_id)
    def events():
        try:
            for token in stream_reply(payload.user_id, payload.message):
                yield f"event: token\ndata: {json.dumps({'token': token})}\n\n"
            yield "event: done\ndata: {}\n\n"
        except Exception as exc:
            yield f"event: error\ndata: {json.dumps({'detail': str(exc)})}\n\n"
    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

def run() -> None:
    import uvicorn
    uvicorn.run("gen_ai_one_shot.main:app", host="127.0.0.1", port=8000, reload=True)
