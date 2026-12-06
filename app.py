import json
import os
from http.server import HTTPServer, SimpleHTTPRequestHandler

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "tasks.json")
PORT = 8000


def load_tasks():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def save_tasks(tasks):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self):
        if self.path == "/api/tasks":
            self._send_json(load_tasks())
        else:
            super().do_GET()

    def do_POST(self):
        if self.path == "/api/tasks":
            tasks = load_tasks()
            body = self._read_body()
            title = body.get("title", "").strip()
            if not title:
                self._send_json({"error": "title requerido"}, 400)
                return
            task = {
                "id": max((t["id"] for t in tasks), default=0) + 1,
                "title": title,
                "done": False,
            }
            tasks.append(task)
            save_tasks(tasks)
            self._send_json(task, 201)
        else:
            self.send_error(404)

    def do_DELETE(self):
        if self.path.startswith("/api/tasks/"):
            try:
                task_id = int(self.path.rsplit("/", 1)[1])
            except ValueError:
                self._send_json({"error": "id invalido"}, 400)
                return
            tasks = load_tasks()
            tasks = [t for t in tasks if t["id"] != task_id]
            save_tasks(tasks)
            self._send_json({"ok": True})
        else:
            self.send_error(404)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    print(f"http://localhost:{PORT}")
    HTTPServer(("", PORT), Handler).serve_forever()
