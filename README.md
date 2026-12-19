# Deep Dive — Personal AI Agent

A Linux-first, fully local personal AI agent with a browser-based web app.

## v0.3 capabilities
- **Persistent memory:** save, search, and delete memories in SQLite; relevant memories are supplied to chat and planning.
- **Planning:** ask the local Ollama model to produce a structured plan with up to eight tool actions.
- **Tool use:** workspace-scoped file read/write and a deliberately restricted command tool.
- **Approval gate:** every proposed tool action remains pending until you click **Approve & run** in the web UI. Rejected actions are not executed.
- **Web app:** responsive browser UI served by FastAPI at the root URL.

## Use it from your phone (same Wi-Fi)

Deep Dive is a Progressive Web App (PWA). It can be installed on Android and iPhone and opens in an app-like, full-screen window. The AI model and data still run on your Linux computer; your phone is a remote control/interface.

1. On the Linux host, set a long random access token and start the server on your local network:
   ```bash
   export AGENT_ACCESS_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
   echo "Phone login token: $AGENT_ACCESS_TOKEN"
   uvicorn app.main:app --host 0.0.0.0 --port 8765
   ```
   Keep the token somewhere safe; it is held in the browser session on your phone.
2. Find the Linux computer's LAN IP address with `hostname -I`.
3. On your phone, connected to the same trusted Wi-Fi, open `http://YOUR-LINUX-IP:8765` and enter the token.
4. Install it:
   - **Android / Chrome:** browser menu → **Install app** or **Add to Home screen**.
   - **iPhone / Safari:** Share → **Add to Home Screen**.

If your Linux firewall is enabled, allow TCP port 8765 only on your trusted private network. Do not port-forward this port to the internet. The app uses an access token for API requests, but the connection is plain HTTP on a local network; use a trusted Wi-Fi network or a private VPN such as Tailscale for remote use. HTTPS is required for full PWA service-worker support on non-localhost origins; if the browser does not offer installation over your LAN HTTP address, use a local HTTPS reverse proxy.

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
