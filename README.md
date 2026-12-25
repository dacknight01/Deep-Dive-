# Deep Dive — Cloud-ready Personal AI Agent

Deep Dive is a phone-friendly personal AI web app with long-term memory, planning, response caching and approval-controlled tools. It can run on a cloud server; your phone only needs a browser.

## Recommended deployment: Render

The FastAPI backend serves the web app and API together. Render is the simplest first deployment because the backend needs a persistent disk for SQLite memory, plans, approvals and cache.

1. Push this repository to GitHub.
2. In Render, choose **New → Blueprint** and connect this repository. Render reads render.yaml.
3. In the service environment settings, set LLM_API_KEY to your model-provider API key and set AGENT_ACCESS_TOKEN to a long random secret. Never commit either secret to GitHub.
4. Set LLM_MODEL to a model supported by your provider if you want to change the default.
5. Deploy, then open the Render URL on your Android phone and enter your access token.

The included Render configuration requests a small paid web service and a persistent disk. Render's free web services do not provide the persistent disk required for durable SQLite data. Check current Render pricing before deploying.

## Verify before deployment

GitHub Actions runs the automated test suite on every push to `main` and on pull requests. To run the same checks locally, install the development extras and run `pytest -q`:

```bash
pip install -e ".[dev]"
pytest -q
```

Before opening the public service, configure both `LLM_API_KEY` and a unique, high-entropy `AGENT_ACCESS_TOKEN` as Render secrets. Confirm `/health` reports `{"status":"ok"}` and test authenticated chat, memory, planning and approval flows after the first deploy. Back up the persistent disk before upgrades; the current prototype does not yet provide automated backups or multi-user accounts.

## Environment variables

- LLM_PROVIDER: openai (default), openai-compatible, or ollama for local development.
- LLM_API_KEY: secret API key for the hosted model provider; required for cloud model calls.
- LLM_BASE_URL: OpenAI-compatible API base URL; defaults to https://api.openai.com/v1.
- LLM_MODEL: model name; defaults to gpt-4o-mini.
- AGENT_ACCESS_TOKEN: required bearer token for remote API access. Use a long random value.
- AGENT_DATA_DIR: persistent data directory; Render disk is mounted at /var/data.
- AGENT_DB_PATH: optional explicit SQLite database path.
- AGENT_WORKSPACE: server-side workspace for approved file actions.
- AGENT_CACHE_TTL_SECONDS: response-cache lifetime; defaults to 604800 (7 days). Set to 0 to disable caching.

## Persistent memory and cache

Memories, tasks, plans, approvals and response-cache entries are stored in SQLite. The database is placed under AGENT_DATA_DIR, which must point to persistent storage in production. The cache stores successful model responses keyed by the exact model, provider and message context. Matching requests can be served without another model API call until the cache entry expires. Cache contents are stored on the same persistent disk and are automatically expired when accessed or new responses are saved.

Long-term memories are injected into chat and planning context. Do not save passwords, API keys, financial account credentials or other secrets as memories. Cached responses may contain personal conversation content; protect the service token and disk accordingly.

## Vercel

Vercel can host a static frontend, but this repository's FastAPI backend, SQLite database and approval-controlled tools need a persistent backend service. For the first deployment, host the whole app on Render. A separate Vercel frontend can be added later with an explicit API base URL and cross-origin configuration.

## Security and tool execution

All data and action API routes require AGENT_ACCESS_TOKEN for remote use. The static app shell and minimal `/health` endpoint are public; data and actions are protected. Tool actions remain pending until explicitly approved. Approved file operations run only inside the server-side AGENT_WORKSPACE, not on your phone or personal computer. The command tool is deliberately allowlisted. Use a unique strong token and keep the model API key only in the hosting provider's secret environment settings.

This is a personal-agent prototype, not a hardened multi-user service. Do not expose it to untrusted users or store sensitive credentials in it.
