import os
from pathlib import Path

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
WORKSPACE = Path(os.getenv("AGENT_WORKSPACE", str(Path.home() / "PersonalAgentWorkspace"))).expanduser().resolve()

# Required for access from another device on your local network.
AGENT_ACCESS_TOKEN = os.getenv("AGENT_ACCESS_TOKEN", "").strip()
