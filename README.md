# Gen AI One Shot — Task Manager API

A FastAPI task manager with SQLite persistence and a user-scoped, streaming AI assistant.

## Features

- User CRUD without authentication (send `user_id` with task/chat requests)
- Tasks with a shared structure and type: `todo`, `reminder`, or `event`
- Task CRUD, complete/reopen, and useful filters (`this_week`, `completed`, etc.)
- Persisted user chat history; the assistant receives the latest five exchanges only
- Groq + LangChain assistant with task-management tools and an optional live weather tool
- Server-Sent Event (SSE) chat streaming, easy for a future web frontend to consume

## Setup

1. Ensure `.env` contains `GROQ_API_KEY=...`. Optional: `GROQ_MODEL=openai/gpt-oss-20b`.
2. Install dependencies: `uv sync`
3. Start the API: `uv run uvicorn gen_ai_one_shot.main:app --reload`
4. Open `http://127.0.0.1:8000/docs`.

SQLite is created at `data/task_manager.db` by default. Set `DATABASE_PATH` to override it.

## Key endpoints

- `POST /api/v1/users`
- `GET /api/v1/tasks?user_id=...&scope=this_week`
- `POST /api/v1/tasks`, `PATCH /api/v1/tasks/{task_id}`, `DELETE /api/v1/tasks/{task_id}`
- `POST /api/v1/chat/stream` (SSE)
- `GET /api/v1/chat/history?user_id=...`
