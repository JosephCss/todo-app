import json
import threading
import urllib.request
import urllib.error
from http.server import HTTPServer

import pytest

import app


@pytest.fixture
def data_file(tmp_path, monkeypatch):
    path = tmp_path / "tasks.json"
    monkeypatch.setattr(app, "DATA_FILE", str(path))
    return path


@pytest.fixture
def server(data_file):
    httpd = HTTPServer(("", 0), app.Handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://localhost:{port}"
    httpd.shutdown()
    thread.join()


def test_load_tasks_missing_file_returns_empty(data_file):
    assert app.load_tasks() == []


def test_save_and_load_tasks_roundtrip(data_file):
    tasks = [{"id": 1, "title": "comprar pan", "done": False}]
    app.save_tasks(tasks)
    assert app.load_tasks() == tasks
    # unicode preservado
    assert "comprar pan" in data_file.read_text(encoding="utf-8")


def test_save_tasks_writes_utf8_accented(data_file):
    app.save_tasks([{"id": 1, "title": "café", "done": False}])
    raw = data_file.read_bytes()
    assert b"caf" in raw
    assert json.loads(raw.decode("utf-8"))[0]["title"] == "café"


def _req(url, method="GET", data=None):
    req = urllib.request.Request(url, method=method)
    if data is not None:
        req.data = json.dumps(data).encode("utf-8")
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_get_tasks_empty(server):
    status, body = _req(f"{server}/api/tasks")
    assert status == 200
    assert body == []


def test_post_task_creates_with_incrementing_id(server):
    status, task = _req(f"{server}/api/tasks", "POST", {"title": "  tarea uno  "})
    assert status == 201
    assert task == {"id": 1, "title": "tarea uno", "done": False}

    _, task2 = _req(f"{server}/api/tasks", "POST", {"title": "tarea dos"})
    assert task2["id"] == 2


def test_post_task_requires_title(server):
    status, body = _req(f"{server}/api/tasks", "POST", {"title": "   "})
    assert status == 400
    assert body == {"error": "title requerido"}


def test_delete_task_removes_it(server):
    _, task = _req(f"{server}/api/tasks", "POST", {"title": "borrar"})
    status, body = _req(f"{server}/api/tasks/{task['id']}", "DELETE")
    assert status == 200
    assert body == {"ok": True}
    assert _req(f"{server}/api/tasks")[1] == []


def test_delete_task_invalid_id(server):
    status, body = _req(f"{server}/api/tasks/abc", "DELETE")
    assert status == 400
    assert body == {"error": "id invalido"}
