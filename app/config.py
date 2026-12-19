import os
from pathlib import Path

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai").strip().lower()
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()

# Optional local development provider. Cloud deployments should use an API provider.
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b").strip()

DATA_DIR = Path(os.getenv("AGENT_DATA_DIR", str(Path.home() / ".local" / "share" / "personal-ai-agent"))).expanduser().resolve()
DB_PATH = Path(os.getenv("AGENT_DB_PATH", str(DATA_DIR / "agent.sqlite3"))).expanduser().resolve()
WORKSPACE = Path(os.getenv("AGENT_WORKSPACE", str(DATA_DIR / "workspace"))).expanduser().resolve()
CACHE_TTL_SECONDS = max(0, int(os.getenv("AGENT_CACHE_TTL_SECONDS", "604800")))

AGENT_ACCESS_TOKEN = os.getenv("AGENT_ACCESS_TOKEN", "").strip()
