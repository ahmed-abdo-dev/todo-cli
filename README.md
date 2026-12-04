# todo-cli

A small to-do list that runs in your terminal. Tasks are saved to a JSON file, so
they are still there the next time you run it.

Written in Python with only the standard library: nothing to install.

## What it does

- add a task
- list open tasks (or all tasks)
- mark a task as done
- delete a task

## Run it

```bash
cd todo-cli

python3 todo.py add "Buy milk"
python3 todo.py add "Finish the Python chapter"
python3 todo.py list
python3 todo.py done 1
python3 todo.py list --all
python3 todo.py remove 2
```

Example output:

```
$ python3 todo.py list
[ ]   1  Buy milk
[ ]   2  Finish the Python chapter

2 open, 0 done
```

Tasks are stored in `tasks.json` in the folder you run the command from. The file
keeps the tasks plus a `next_id` counter, so an id is never reused after you
delete a task:

```json
{
  "next_id": 3,
  "tasks": [
    {"id": 1, "text": "Buy milk", "done": true, "created": "2026-12-05T09:14:02+00:00"},
    {"id": 2, "text": "Finish the Python chapter", "done": false, "created": "2026-12-05T09:14:09+00:00"}
  ]
}
```

To use a different file:

```bash
python3 todo.py --file ~/my-tasks.json list
# or
TODO_FILE=~/my-tasks.json python3 todo.py list
```

## Run the tests

```bash
cd todo-cli
python3 -m unittest discover -s tests -v
```

21 tests cover adding, finishing, deleting, saving and loading, the list
formatting, and the command-line behaviour (including the error messages).

## How it is built

| File | What is in it |
| --- | --- |
| `todo.py` | the whole program: storage functions, task functions, and the command-line parser |
| `tests/test_todo.py` | the tests |

Three ideas worth reading in the code:

1. `load()` and `save()` keep all the file handling in one place, and `save()`
   writes a temporary file first so a crash cannot leave a half-written
   `tasks.json`.
2. `add()`, `complete()` and `remove()` change the store in memory, so they are
   easy to test without touching the disk.
3. `main()` returns an exit code: `0` for success, `1` for a mistake the user can
   fix. That is how command-line programs talk to scripts that call them.

## Ideas for next steps

- a `--due` date on each task, and a `today` command that shows what is due
- sorting tasks by creation date
- a `search` command that filters tasks by a word

---

## بالعربي

قائمة مهام صغيرة تشتغل من الترمنال، وبتتحفظ في ملف JSON فمش بتضيع.

```bash
cd todo-cli
python3 todo.py add "أشتري لبن"
python3 todo.py list
python3 todo.py done 1
```

الاختبارات: `python3 -m unittest discover -s tests -v`
