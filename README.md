# Personal AI Agent

A Linux-first, fully local personal AI agent with a browser-based web app.

## v0.3 capabilities
- **Persistent memory:** save, search, and delete memories in SQLite; relevant memories are supplied to chat and planning.
- **Planning:** ask the local Ollama model to produce a structured plan with up to eight tool actions.
- **Tool use:** workspace-scoped file read/write and a deliberately restricted command tool.
- **Approval gate:** every proposed tool action remains pending until you click **Approve & run** in the web UI. Rejected actions are not executed.
- **Web app:** responsive browser UI served by FastAPI at the root URL.

## Install on Linux
Install Python 3.10+ and Ollama using their official installation instructions. Then:

```bash
git clone https://github.com/dacknight01/Deep-Dive-.git
cd Deep-Dive-
bash scripts/setup.sh
source .venv/bin/activate
ollama pull qwen2.5:3b
uvicorn app.main:app --host 127.0.0.1 --port 8765
```

Open **http://127.0.0.1:8765** in your browser. API docs are at **http://127.0.0.1:8765/docs**.

## Configuration
- `OLLAMA_BASE_URL`: defaults to `http://127.0.0.1:11434`
- `OLLAMA_MODEL`: defaults to `qwen2.5:3b`
- `AGENT_WORKSPACE`: defaults to `~/PersonalAgentWorkspace`

## Safety model
- The service binds to localhost in the documented command; do not expose it publicly without adding authentication and TLS.
- File tools are confined to `AGENT_WORKSPACE`, including symlink resolution checks.
- All tool calls require explicit per-action approval.
- Commands are not arbitrary shell: the current allowlist only permits `python --version`, `pytest --version`, and `git status`, `git diff`, or `git log`, invoked without a shell.
- The model cannot directly execute tools. It can only propose structured actions, which are validated and stored pending approval.
- File writes overwrite a file at the approved workspace-relative path. Review the proposed path and content carefully before approving.

## Current limitations
This is an early local-agent build, not a hardened multi-user deployment. It has no login system, remote access should remain disabled, and the command allowlist is intentionally narrow. Memory is user-managed through the web UI; do not store secrets or credentials in it.
