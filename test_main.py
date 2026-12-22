"""Run: python -m unittest"""

import contextlib
import datetime
import io
import json
import os
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from http.server import HTTPServer
from unittest import mock

import main
import web
from main import Priority, SmartTodoList


class TempFolderTest(unittest.TestCase):
    def setUp(self):
        # Work in a temp folder so tests never touch your real tasks.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)


class TodoTests(TempFolderTest):
    def run_app(self, *answers):
        """Run the menu with these typed answers and return what it printed."""
        out = io.StringIO()
        with mock.patch("builtins.input", side_effect=answers), contextlib.redirect_stdout(out):
            main.main()
        return out.getvalue()

    def test_displayed_number_completes_that_task(self):
        # The urgent task is shown first but was added second, so its number is 2.
        out = self.run_app("3", "Laundry", "1", "n", "", "3", "Pay rent", "4", "n", "", "2", "4", "2", "7")
        self.assertIn("2. [ ] Pay rent", out)
        self.assertLess(out.index("[ ] Pay rent"), out.index("[ ] Laundry"))
        self.assertEqual([i.completed for i in SmartTodoList().items], [False, True])

    def test_bad_number_is_rejected(self):
        for number in ("0", "9", "abc"):
            out = self.run_app("3", "Only task", "2", "n", "", "5", number, "7")
            self.assertIn("Invalid task number!", out)
            self.assertNotIn("Task removed", out)
        self.assertEqual(len(SmartTodoList().items), 3)

    def test_daily_task_comes_back_the_next_day(self):
        todo = SmartTodoList()
        todo.add_item("Stretch", Priority.MEDIUM, daily=True)
        todo.complete_item(0)
        self.assertEqual(todo.get_today_tasks(), [])
        todo.items[0].completed_date -= datetime.timedelta(days=1)
        self.assertEqual([i.title for i in todo.get_today_tasks()], ["Stretch"])

    def test_cleanup_keeps_recent_and_open_tasks(self):
        todo = SmartTodoList()
        for title in ("open", "recent", "old"):
            todo.add_item(title, Priority.LOW)
        todo.complete_item(1)
        todo.complete_item(2)
        todo.items[2].completed_date -= datetime.timedelta(days=8)
        todo.cleanup_old_items()
        self.assertEqual([i.title for i in todo.items], ["open", "recent"])

    def test_broken_file_is_kept(self):
        with open("todo_data.json", "w") as f:
            f.write("{broken")
        with contextlib.redirect_stdout(io.StringIO()):
            SmartTodoList().add_item("new", Priority.LOW)
        with open("todo_data.json.broken") as f:
            self.assertEqual(f.read(), "{broken")

    def test_due_tasks_come_first_and_are_never_hidden(self):
        todo = SmartTodoList()
        today = datetime.date.today()
        for n in range(4):
            todo.add_item(f"urgent {n}", Priority.URGENT)
        todo.add_item("future", Priority.LOW, due_date=today + datetime.timedelta(days=1))
        for n in range(6):
            todo.add_item(f"due {n}", Priority.LOW, due_date=today - datetime.timedelta(days=n))
        titles = [i.title for i in todo.get_today_tasks()]
        self.assertEqual(titles, ["due 5", "due 4", "due 3", "due 2", "due 1", "due 0"])

    def test_due_date_prompt_retries_and_is_saved(self):
        out = self.run_app("3", "Taxes", "3", "n", "tomorrow", "2026-02-30", "2099-04-15", "2", "7")
        self.assertEqual(out.count("Please use a real date"), 2)
        self.assertIn("Taxes (due 2099-04-15)", out)
        self.assertEqual(SmartTodoList().items[0].due_date, datetime.date(2099, 4, 15))

    def test_files_from_before_due_dates_still_load(self):
        SmartTodoList().add_item("old", Priority.LOW)
        with open("todo_data.json") as f:
            data = json.load(f)
        del data["items"][0]["due_date"]
        with open("todo_data.json", "w") as f:
            json.dump(data, f)
        self.assertIsNone(SmartTodoList().items[0].due_date)


class WebTests(TempFolderTest):
    """Talks to a real server. Port 0 picks any free port."""

    def setUp(self):
        super().setUp()
        server = HTTPServer(("127.0.0.1", 0), web.Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.port = server.server_port

    def call(self, path, body=None, **headers):
        connection = HTTPConnection("localhost", self.port)
        headers = {"Content-Type": "application/json", **headers}
        connection.request("GET" if body is None else "POST", path,
                           None if body is None else json.dumps(body), headers)
        response = connection.getresponse()
        data = response.read()
        connection.close()
        return response.status, data

    def test_add_complete_remove(self):
        self.assertEqual(self.call("/")[0], 200)
        status, data = self.call("/api/add", {"title": "A", "priority": 2, "due_date": "2099-01-01"})
        self.assertEqual((status, json.loads(data)["today"]), (200, [0]))
        self.assertEqual(self.call("/api/complete", {"index": 0, "title": "A"})[0], 200)
        self.assertTrue(SmartTodoList().items[0].completed)
        self.assertEqual(self.call("/api/remove", {"index": 0, "title": "A"})[0], 200)
        self.assertEqual(SmartTodoList().items, [])

    def test_stale_page_cannot_remove_the_wrong_task(self):
        SmartTodoList().add_item("B", Priority.LOW)
        self.assertEqual(self.call("/api/remove", {"index": 0, "title": "A"})[0], 409)
        self.assertEqual(self.call("/api/remove", {"index": -1, "title": "B"})[0], 409)
        self.assertEqual(len(SmartTodoList().items), 1)

    def test_bad_input_and_other_websites_are_refused(self):
        for body in ({"title": " ", "priority": 1}, {"title": "A", "priority": 9},
                     {"title": "A", "priority": 1, "due_date": "soon"}, {}, []):
            self.assertEqual(self.call("/api/add", body)[0], 400)
        good = {"title": "A", "priority": 1}
        self.assertEqual(self.call("/api/add", good, **{"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.call("/api/add", good, Host="evil.example")[0], 403)
        self.assertEqual(self.call("/api/tasks", Host="evil.example")[0], 403)
        self.assertEqual(SmartTodoList().items, [])


if __name__ == "__main__":
    unittest.main()
