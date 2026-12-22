# to-do

A smart to-do list, as a web page or in the terminal. It picks what you should do today, so you don't stare at the whole list.

<p align="center">
  <img src="docs/media/demo.gif" alt="Web page: adding tasks with due dates, watching them sort themselves, and checking two off" width="720">
</p>

## Run it

You need Python 3.7 or newer. There is nothing to install.

```bash
git clone https://github.com/xandermckie/to-do.git
cd to-do
python web.py     # web page at http://localhost:8000
python main.py    # terminal version
```

Both use the same list. Run one at a time, because an open terminal session saves over changes made on the web page.

| Terminal | Web page in dark mode |
| --- | --- |
| ![Terminal version](docs/media/terminal.gif) | ![Web page in dark mode](docs/media/dark.png) |

## What makes it smart

- **Due dates win.** Anything due today or overdue goes to the top, whatever its priority.
- **Today's list is short.** It shows five one-off tasks, plus any daily tasks you have not done yet. If more than five are due, you see them all.
- **Daily tasks come back.** Finish one today and it returns tomorrow.
- **Four priorities.** Low 🟢, medium 🟡, high 🟠, and urgent 🔴. After due tasks, the most urgent comes first.
- **Cleanup.** One menu option removes one-off tasks you finished more than seven days ago.

In the terminal, the number next to a task is the number you type to complete or remove it.

## Where your tasks are saved

Every change is saved right away to `todo_data.json` in the folder you run it from. Git ignores that file, so your tasks stay out of the repo.

If the file ever gets damaged, the app keeps it as `todo_data.json.broken` and starts a new list.

The web page only accepts connections from your own computer. It has no login, so don't put it on a public server.

## Files

| File | What it is |
| --- | --- |
| `main.py` | The list itself, and the terminal version |
| `web.py` | The web server, using only Python's standard library |
| `index.html` | The web page |
| `test_main.py` | Tests. Run them with `python -m unittest` |
