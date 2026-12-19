from pathlib import Path
import hmac
import ipaddress
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from app.store import (
    initialize_database, create_task, list_tasks, add_memory, get_memories,
    delete_memory, create_plan, list_plans, get_plan, get_action,
    set_action_status, refresh_plan_status, cache_stats,
)
from app.ollama_client import chat, OllamaError
from app.workspace import read_workspace_file, WorkspaceError
from app.planner import make_plan
from app.tools import execute_tool, ToolError
from app.config import LLM_MODEL, LLM_PROVIDER, WORKSPACE, AGENT_ACCESS_TOKEN

WEB_INDEX = Path(__file__).resolve().parent.parent / "web" / "index.html"
app = FastAPI(title="Deep Dive", version="0.5.0",
              description="Cloud-ready personal AI agent with persistent memory, response caching and approval-gated tools.")

@app.middleware("http")
async def protect_network_access(request: Request, call_next):
    if request.url.path in {"/", "/manifest.webmanifest", "/sw.js", "/icon.svg"}:
        return await call_next(request)
    host = request.client.host if request.client else ""
    try:
        is_loopback = ipaddress.ip_address(host).is_loopback
    except ValueError:
        is_loopback = False
    supplied = request.headers.get("authorization", "")
    valid_token = bool(AGENT_ACCESS_TOKEN) and hmac.compare_digest(supplied, "Bearer " + AGENT_ACCESS_TOKEN)
    if AGENT_ACCESS_TOKEN and not valid_token:
        return JSONResponse({"detail": "Enter the agent access token to continue."}, status_code=401)
    if not AGENT_ACCESS_TOKEN and not is_loopback:
        return JSONResponse({"detail": "Remote access is disabled. Set AGENT_ACCESS_TOKEN in the hosting environment."}, status_code=403)
    return await call_next(request)

class TaskInput(BaseModel):
    description: str = Field(min_length=1, max_length=4000)
class ChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
class ReadFileInput(BaseModel):
    path: str = Field(min_length=1, max_length=1000)
class MemoryInput(BaseModel):
    content: str = Field(min_length=1, max_length=8000)
    category: str = Field(default="general", min_length=1, max_length=80)
class PlanInput(BaseModel):
    goal: str = Field(min_length=1, max_length=8000)

@app.on_event("startup")
def startup():
    initialize_database()
    WORKSPACE.mkdir(parents=True, exist_ok=True)

@app.get("/", include_in_schema=False)
def web_app():
    return FileResponse(WEB_INDEX)

@app.get("/manifest.webmanifest", include_in_schema=False)
def pwa_manifest():
    return FileResponse(WEB_INDEX.parent / "manifest.webmanifest", media_type="application/manifest+json")

@app.get("/sw.js", include_in_schema=False)
def service_worker():
    return FileResponse(WEB_INDEX.parent / "sw.js", media_type="application/javascript")

@app.get("/icon.svg", include_in_schema=False)
def app_icon():
    return FileResponse(WEB_INDEX.parent / "icon.svg", media_type="image/svg+xml")

@app.get("/health")
def health():
    return {"status":"ok","mode":"cloud-ready" if LLM_PROVIDER != "ollama" else "local-development",
            "provider":LLM_PROVIDER,"model":LLM_MODEL if LLM_PROVIDER != "ollama" else "ollama",
            "workspace":str(WORKSPACE),"approval_required":True,"cache":cache_stats()}

@app.post("/tasks")
def add_task(payload: TaskInput):
    return create_task(payload.description.strip())

@app.get("/tasks")
def get_tasks():
    return list_tasks()

@app.post("/agent/chat")
def agent_chat(payload: ChatInput):
    memories = get_memories()
    memory_context = "\n".join(f"- {m['content']}" for m in memories[:30])
    try:
        answer = chat([
            {"role":"system","content":(
                "You are Deep Dive, a private personal assistant. Use the supplied saved memories when relevant. "
                "Never claim to have run tools or changed files. Tool actions must be proposed as plans and approved by the user."
                + ("\nSaved memories:\n" + memory_context if memory_context else "")
            )},
            {"role":"user","content":payload.message.strip()},
        ])
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"model":LLM_MODEL if LLM_PROVIDER != "ollama" else "ollama","response":answer}

@app.post("/workspace/read")
def workspace_read(payload: ReadFileInput):
    try:
        return {"path":payload.path,"content":read_workspace_file(payload.path)}
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.post("/memory")
def memory_add(payload: MemoryInput):
    return add_memory(payload.content.strip(), payload.category.strip())

@app.get("/memory")
def memory_list(q: str = ""):
    return get_memories(q[:200])

@app.delete("/memory/{memory_id}")
def memory_remove(memory_id: int):
    if not delete_memory(memory_id):
        raise HTTPException(status_code=404, detail="Memory not found.")
    return {"deleted":True,"id":memory_id}

@app.post("/plans")
def plan_create(payload: PlanInput):
    try:
        proposal = make_plan(payload.goal.strip())
        plan = create_plan(payload.goal.strip(), proposal["summary"], proposal["actions"])
        if not proposal["actions"]:
            plan["status"] = "no_actions"
        return plan
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/plans")
def plans_list():
    return list_plans()

@app.get("/plans/{plan_id}")
def plan_detail(plan_id: int):
    plan = get_plan(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found.")
    return plan

@app.post("/actions/{action_id}/approve")
def action_approve(action_id: int):
    action = get_action(action_id)
    if not action:
        raise HTTPException(status_code=404, detail="Action not found.")
    if action["status"] != "pending":
        raise HTTPException(status_code=409, detail=f"Action is already {action['status']}.")
    set_action_status(action_id, "approved", "User approved execution.")
    try:
        result = execute_tool(action["tool"], action["arguments"])
        set_action_status(action_id, "completed", result)
    except Exception as exc:
        set_action_status(action_id, "failed", str(exc))
        refresh_plan_status(action["plan_id"])
        raise HTTPException(status_code=400, detail=f"Approved action failed: {exc}") from exc
    refresh_plan_status(action["plan_id"])
    return {"action_id":action_id,"status":"completed","result":result}

@app.post("/actions/{action_id}/reject")
def action_reject(action_id: int):
    action = get_action(action_id)
    if not action:
        raise HTTPException(status_code=404, detail="Action not found.")
    if action["status"] != "pending":
        raise HTTPException(status_code=409, detail=f"Action is already {action['status']}.")
    set_action_status(action_id, "rejected", "Rejected by user.")
    refresh_plan_status(action["plan_id"])
    return {"action_id":action_id,"status":"rejected"}
