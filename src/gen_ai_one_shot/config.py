from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(BASE_DIR / "data" / "task_manager.db")))
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
CHAT_HISTORY_EXCHANGES = 5
