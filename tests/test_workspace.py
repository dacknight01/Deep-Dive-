import pytest
from app.workspace import resolve_workspace_file, WorkspaceError

def test_rejects_absolute_path():
    with pytest.raises(WorkspaceError):
        resolve_workspace_file("/etc/passwd")

def test_rejects_parent_traversal():
    with pytest.raises(WorkspaceError):
        resolve_workspace_file("../../etc/passwd")
