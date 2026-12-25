import pytest

from app.tools import execute_tool, ToolError
from app import tools, workspace


def test_write_and_read_workspace_file(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "WORKSPACE", tmp_path)
    monkeypatch.setattr(workspace, "WORKSPACE", tmp_path)
    path = tmp_path / "notes" / "hello.txt"
    result = execute_tool("write_file", {"path": "notes/hello.txt", "content": "hello"})
    assert "Wrote 5 bytes" in result
    assert execute_tool("read_file", {"path": "notes/hello.txt"}) == "hello"


def test_command_allowlist_rejects_shell(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "WORKSPACE", tmp_path)
    with pytest.raises(ToolError):
        execute_tool("run_command", {"command": ["python", "-c", "print('bad')"]})
    with pytest.raises(ToolError):
        execute_tool("run_command", {"command": ["git", "status", "&&", "whoami"]})
