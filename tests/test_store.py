from jarvis.store import Store


def test_restart_recovers_queue_with_running_task_marked_failed(monkeypatch, tmp_path):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("JARVIS_DATABASE", str(tmp_path / "db.sqlite"))
    store = Store()
    store.initialize()
    store.submit("first", "chat", "one", "2000")
    store.submit("second", "chat", "two", "2001")
    assert store.claim()[0] == "first"
    reopened = Store()
    reopened.initialize()
    reopened.fail_interrupted()
    assert {task["id"]: task["status"] for task in reopened.tasks()} == {
        "first": "failed", "second": "queued"
    }
    assert reopened.claim()[0] == "second"
