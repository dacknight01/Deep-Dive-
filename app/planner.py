import json
from app.ollama_client import chat, OllamaError
from app.store import get_memories

ALLOWED_TOOLS = {"read_file", "write_file", "run_command"}

def make_plan(goal):
    memories = get_memories()
    context = "\n".join(f"- [{m['category']}] {m['content']}" for m in memories[:30]) or "(none)"
    prompt = f"""Make a cautious executable plan for this goal: {goal}
Saved memories:
{context}
Return ONLY JSON: {{"summary":"...","actions":[{{"tool":"read_file|write_file|run_command","arguments":{{}}}}]}}
Tool args: read_file={{"path":"relative/path"}}; write_file={{"path":"relative/path","content":"text"}}; run_command={{"command":["git","status"]}}.
Only these tools. No shell operators, pipes, redirection, sudo, network commands, installs, or destructive commands. Prefer reading before editing. Max 8 actions. If no tool is needed use an empty actions array. Never claim actions ran."""
    raw = chat([{"role":"system","content":"Return valid JSON only."},{"role":"user","content":prompt}])
    try: data = json.loads(raw)
    except json.JSONDecodeError as exc: raise OllamaError("Planner returned invalid JSON; try a more specific goal.") from exc
    if not isinstance(data, dict) or not isinstance(data.get("summary"), str) or not isinstance(data.get("actions"), list):
        raise OllamaError("Planner response has an invalid structure.")
    if len(data["actions"]) > 8: raise OllamaError("Planner returned more than 8 actions.")
    actions=[]
    for item in data["actions"]:
        if not isinstance(item, dict) or item.get("tool") not in ALLOWED_TOOLS or not isinstance(item.get("arguments"), dict):
            raise OllamaError("Planner proposed an unsupported tool.")
        actions.append({"tool":item["tool"],"arguments":item["arguments"]})
    return {"summary":data["summary"],"actions":actions}
