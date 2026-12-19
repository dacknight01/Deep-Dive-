# Personal AI Agent

Linux-first, local-only personal agent foundation.

## Implemented
- Local Ollama chat integration (no cloud fallback)
- FastAPI service bound to localhost in the quick-start command
- SQLite task queue foundation
- Workspace-scoped file reading with path traversal protection
- Hardware discovery script
- No arbitrary shell execution or file-writing tool exposed

## Setup
```bash
bash scripts/setup.sh
source .venv/bin/activate
python scripts/hardware_report.py
```

Install Ollama using its official Linux installation instructions, then pull a model suitable for your hardware. A small initial option is:
```bash
ollama pull qwen2.5:3b
```

Start the service:
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8765
```

Open the interactive API docs at http://127.0.0.1:8765/docs.

## Configuration
Optional environment variables:
- `OLLAMA_BASE_URL` (default `http://127.0.0.1:11434`)
- `OLLAMA_MODEL` (default `qwen2.5:3b`)
- `AGENT_WORKSPACE` (default `~/PersonalAgentWorkspace`)

## Safety boundary
The current version does not execute shell commands, does not write workspace files, and does not expose the local service to the network by default. File reads are restricted to the configured workspace. Approval-gated write and command tools will be implemented before autonomous coding tasks are enabled.
