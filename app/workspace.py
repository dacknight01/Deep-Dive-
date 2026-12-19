from pathlib import Path
from app.config import WORKSPACE

class WorkspaceError(ValueError):
    pass

def resolve_workspace_file(relative_path: str) -> Path:
    """Resolve a relative path and reject traversal outside the agent workspace."""
    if not relative_path or Path(relative_path).is_absolute():
        raise WorkspaceError("Provide a non-empty relative path.")
    root = WORKSPACE.resolve()
    candidate = (root / relative_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise WorkspaceError("Path is outside the configured workspace.") from exc
    return candidate

def read_workspace_file(relative_path: str, max_bytes: int = 200_000) -> str:
    path = resolve_workspace_file(relative_path)
    if not path.is_file():
        raise WorkspaceError("File does not exist.")
    if path.stat().st_size > max_bytes:
        raise WorkspaceError(f"File exceeds the {max_bytes}-byte read limit.")
    return path.read_text(encoding="utf-8")
