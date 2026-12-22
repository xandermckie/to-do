# to-do

A smart to-do list for the terminal. It picks what you should do today, so you don't stare at the whole list.

<p align="center">
  <img src="docs/media/demo.gif" alt="Terminal session: adding three tasks, viewing today's list, and completing one" width="720">
</p>

## Run it

You need Python 3.7 or newer. There is nothing to install.

```bash
git clone https://github.com/xandermckie/to-do.git
cd to-do
python main.py
```

## What makes it smart

- **Today's list is short.** It shows your five most urgent one-off tasks, plus any daily tasks you have not done yet.
- **Daily tasks come back.** Finish one today and it returns tomorrow.
- **Four priorities.** Low 🟢, medium 🟡, high 🟠, and urgent 🔴. The most urgent is always on top.
- **Cleanup.** One menu option removes one-off tasks you finished more than seven days ago.

The number next to a task is the number you type to complete or remove it.

## Where your tasks are saved

Every change is saved right away to `todo_data.json` in the folder you run it from. Git ignores that file, so your tasks stay out of the repo.

If the file ever gets damaged, the app keeps it as `todo_data.json.broken` and starts a new list.

## Files

| File | What it is |
| --- | --- |
| `main.py` | The whole app |
| `test_main.py` | Tests. Run them with `python -m unittest` |
| `note` | What is planned next |
