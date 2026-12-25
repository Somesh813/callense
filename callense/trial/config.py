"""Trial settings: folders, models and limits, all in one place."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRIAL = ROOT / "trial"
INBOX = TRIAL / "inbox"                 # copy recordings here (a sub-folder = employee name)
EXCEL = TRIAL / "Callense calls - TRIAL.xlsx"
TRANSCRIPTS = TRIAL / "transcripts"
DB = TRIAL / "callense_trial.db"
ERRORS = TRIAL / "errors.log"

RUNTIME = ROOT / "runtime"
MODELS = RUNTIME / "models"
TOOLS = RUNTIME / "tools"
WHISPER = MODELS / "whisper-large-v3-turbo"
INDIC = MODELS / "indic-conformer-600m"
LLM_GGUF = MODELS / "qwen3-4b-instruct-q4km" / "Qwen3-4B-Instruct-2507-Q4_K_M.gguf"
LLAMA_GPU = TOOLS / "llama.cpp-cuda" / "llama-server.exe"
LLAMA_CPU = TOOLS / "llama.cpp" / "llama-server.exe"
DIAR = MODELS / "diarization"

AUDIO_EXT = {".m4a", ".mp3", ".amr", ".wav", ".aac", ".3gp", ".ogg", ".opus"}
SHORT_CALL_S = 20          # shorter calls: transcript only
SETTLE_S = 4               # a file must stay unchanged this long before it is read
SCAN_EVERY_S = 2
EXCEL_RETRY_S = 20
LLM_CTX = 16384
MAX_ANALYSIS_TOKENS = 12000  # longer transcripts: only the first part is analysed (marked)

TRIAL_NOTE = "Trial, check before use"
NOT_MENTIONED = "not mentioned"
NOT_KNOWN = "not known"
