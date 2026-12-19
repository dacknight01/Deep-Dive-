from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app.store import initialize_database, create_task, list_tasks
from app.ollama_client import chat, OllamaError
from app.workspace import read_workspace_file, WorkspaceError
from app.config import OLLAMA_MODEL, WORKSPACE

app = FastAPI(title="Personal AI Agent", version="0.2.0",
              description="Local-only agent foundation. No arbitrary shell execution is exposed.")

class TaskInput(BaseModel):
    description: str = Field(min_length=1, max_length=4000)

class ChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=12000)

class ReadFileInput(BaseModel):
    path: str = Field(min_length=1, max_length=1000)

@app.on_event("startup")
def startup() -> None:
    initialize_database()
    WORKSPACE.mkdir(parents=True, exist_ok=True)

@app.get("/health")
def health() -> dict:
    return {"status":"ok","mode":"local-only","model":OLLAMA_MODEL,
            "workspace":str(WORKSPACE),"shell_execution":"disabled"}

@app.post("/tasks")
def add_task(payload: TaskInput) -> dict:
    return create_task(payload.description.strip())

@app.get("/tasks")
def get_tasks() -> list[dict]:
    return list_tasks()

@app.post("/agent/chat")
def agent_chat(payload: ChatInput) -> dict:
    try:
        answer = chat([
            {"role":"system","content":(
                "You are a private, local-first personal assistant. "
                "Do not claim to have run commands or changed files. "
                "Ask for approval before proposing destructive actions."
            )},
            {"role":"user","content":payload.message.strip()},
        ])
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"model":OLLAMA_MODEL,"response":answer}

@app.post("/workspace/read")
def workspace_read(payload: ReadFileInput) -> dict:
    try:
        return {"path":payload.path,"content":read_workspace_file(payload.path)}
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
