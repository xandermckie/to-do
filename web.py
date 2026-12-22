"""Web page for the to-do list. Run: python web.py, then open http://localhost:8000

Uses the same todo_data.json as main.py, and only Python's standard library.
"""

import datetime
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from main import Priority, SmartTodoList

PORT = 8000
PAGE = Path(__file__).with_name("index.html")


class Conflict(Exception):
    """The list changed since the page loaded it."""


def snapshot():
    """Everything the page needs to draw itself."""
    todo = SmartTodoList()
    # get_today_tasks also resets yesterday's daily tasks, so call it before to_dict.
    today = [todo.items.index(item) for item in todo.get_today_tasks()]
    return {
        "date": datetime.date.today().isoformat(),
        "today": today,
        "items": [item.to_dict() for item in todo.items],
    }


def change(action, data):
    """Apply one change. Raises ValueError or KeyError on bad input."""
    # Load fresh every time, so changes made in the terminal app show up here.
    # shortcut: a main.py left open keeps its own copy and will save over changes
    # made here. Lock the file or move to SQLite if both need to run at once.
    todo = SmartTodoList()
    if action == "add":
        title = str(data["title"]).strip()
        if not title:
            raise ValueError("A task needs a title.")
        daily = bool(data.get("daily"))
        due = data.get("due_date")
        todo.add_item(title, Priority(data["priority"]), daily,
                      datetime.date.fromisoformat(due) if due and not daily else None)
    elif action in ("complete", "remove"):
        index = data["index"]
        # Another tab may have removed a task and shifted the numbers. The title
        # makes sure we never complete or delete the wrong one.
        if not 0 <= index < len(todo.items) or todo.items[index].title != data["title"]:
            raise Conflict
        todo.complete_item(index) if action == "complete" else todo.remove_item(index)
    elif action == "cleanup":
        todo.cleanup_old_items()
    else:
        raise ValueError("Unknown action.")


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, content_type="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def reply_json(self, status, data):
        self.reply(status, json.dumps(data).encode())

    def from_this_computer(self):
        # Blocks DNS rebinding: a website that points its own domain at 127.0.0.1.
        host = self.headers.get("Host", "")
        if host in (f"localhost:{self.server.server_port}", f"127.0.0.1:{self.server.server_port}"):
            return True
        self.reply_json(403, {"error": "Open this page as localhost."})
        return False

    def do_GET(self):
        if not self.from_this_computer():
            return
        if self.path == "/":
            self.reply(200, PAGE.read_bytes(), "text/html")
        elif self.path == "/api/tasks":
            self.reply_json(200, snapshot())
        else:
            self.reply_json(404, {"error": "Not found."})

    def do_POST(self):
        if not self.from_this_computer():
            return
        # Other websites cannot send JSON here without permission from the browser,
        # so this stops them from changing your list behind your back.
        if self.headers.get("Content-Type") != "application/json":
            return self.reply_json(415, {"error": "Send JSON."})
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            change(self.path.rsplit("/", 1)[-1], data)
        except Conflict:
            return self.reply_json(409, {"error": "The list changed, so nothing was done. Please try again."})
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            return self.reply_json(400, {"error": str(e) or "Bad request."})
        self.reply_json(200, snapshot())

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    # 127.0.0.1 means only this computer can connect. There is no login.
    server = HTTPServer(("127.0.0.1", PORT), Handler)
    print(f"To-do list running at http://localhost:{PORT} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nGoodbye! 👋")
