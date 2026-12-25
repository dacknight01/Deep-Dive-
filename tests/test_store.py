from app import store


def test_memory_and_cache_persist(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "agent.sqlite3")
    store.initialize_database()

    saved = store.add_memory("Prefers concise answers", "preference")
    assert store.get_memories()[0]["id"] == saved["id"]
    assert store.get_memories("concise")[0]["content"] == "Prefers concise answers"

    store.save_cached_response("key", "cached answer", 60)
    assert store.get_cached_response("key") == "cached answer"
    assert store.cache_stats() == {"entries": 1, "hits": 1}


def test_action_can_only_be_claimed_once(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "agent.sqlite3")
    store.initialize_database()
    plan = store.create_plan("test goal", "test", [{"tool": "read_file", "arguments": {"path": "x.txt"}}])
    action_id = plan["actions"][0]["id"]

    assert store.claim_action(action_id) is True
    assert store.claim_action(action_id) is False
    store.set_action_status(action_id, "completed", "done")
    action = store.get_action(action_id)
    assert action["status"] == "completed"
    assert action["approved_at"] is not None
