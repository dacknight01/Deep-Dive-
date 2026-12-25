import subprocess
from app.config import WORKSPACE
from app.workspace import resolve_workspace_file

class ToolError(ValueError): pass

def execute_tool(name, arguments):
    if name == "read_file":
        path = resolve_workspace_file(str(arguments.get("path", "")))
        if not path.is_file(): raise ToolError("File does not exist.")
        if path.stat().st_size > 200000: raise ToolError("File exceeds 200000-byte read limit.")
        return path.read_text(encoding="utf-8")
    if name == "write_file":
        path = resolve_workspace_file(str(arguments.get("path", "")))
        content = arguments.get("content")
        if not isinstance(content, str) or len(content.encode("utf-8")) > 200000:
            raise ToolError("Content must be text no larger than 200000 bytes.")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return f"Wrote {len(content.encode('utf-8'))} bytes to {path.relative_to(WORKSPACE)}"
    if name == "run_command":
        command = arguments.get("command")
        if not isinstance(command, list) or not command or not all(isinstance(x, str) for x in command):
            raise ToolError("Command must be a list of string arguments; shell syntax is not accepted.")
        allowed = {"python": {"--version", "-V"}, "pytest": {"--version"},
                   "git": {"status", "diff", "log"}}
        if command[0] not in allowed or len(command) != 2 or command[1] not in allowed[command[0]]:
            raise ToolError("Allowed commands: python --version, pytest --version, git status/diff/log.")
        p = subprocess.run(command, cwd=WORKSPACE, capture_output=True, text=True, timeout=30, shell=False)
        return f"exit_code={p.returncode}\n{(p.stdout + p.stderr)[:12000]}"
    raise ToolError(f"Unknown tool: {name}")
