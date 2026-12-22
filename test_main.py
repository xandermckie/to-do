"""Run: python -m unittest"""

import contextlib
import datetime
import io
import os
import tempfile
import unittest
from unittest import mock

import main
from main import Priority, SmartTodoList


class TodoTests(unittest.TestCase):
    def setUp(self):
        # Work in a temp folder so tests never touch your real tasks.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)

    def run_app(self, *answers):
        """Run the menu with these typed answers and return what it printed."""
        out = io.StringIO()
        with mock.patch("builtins.input", side_effect=answers), contextlib.redirect_stdout(out):
            main.main()
        return out.getvalue()

    def test_displayed_number_completes_that_task(self):
        # The urgent task is shown first but was added second, so its number is 2.
        out = self.run_app("3", "Laundry", "1", "n", "3", "Pay rent", "4", "n", "2", "4", "2", "7")
        self.assertIn("2. [ ] Pay rent", out)
        self.assertLess(out.index("[ ] Pay rent"), out.index("[ ] Laundry"))
        self.assertEqual([i.completed for i in SmartTodoList().items], [False, True])

    def test_bad_number_is_rejected(self):
        for number in ("0", "9", "abc"):
            out = self.run_app("3", "Only task", "2", "n", "5", number, "7")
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


if __name__ == "__main__":
    unittest.main()
