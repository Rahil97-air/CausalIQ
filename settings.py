"""Shared defaults for the desktop application and evaluation client."""

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
PORT = int(os.getenv("CAUSAL_PORT", "8767"))
URL = f"http://127.0.0.1:{PORT}"
MODEL = os.getenv("GROQ_MODEL") or "openai/gpt-oss-20b"
MAX_CALLS = 5
MAX_HISTORY = 4
REACHES = (10, 20, 30, 50, 70, 100)
