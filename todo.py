#!/usr/bin/env python3
"""A small to-do list that lives in your terminal.

Tasks are stored in a JSON file so they survive between runs.

    python3 todo.py add "Buy milk"
    python3 todo.py list
    python3 todo.py list --all
    python3 todo.py done 1
    python3 todo.py remove 1
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_FILE = "tasks.json"

Store = dict[str, Any]  # {"next_id": int, "tasks": [...]}


def storage_path(cli_value: str | None = None) -> Path:
    """Where the task file lives: --file, then $TODO_FILE, then tasks.json."""
    if cli_value:
        return Path(cli_value)
    return Path(os.environ.get("TODO_FILE", DEFAULT_FILE))


def empty_store() -> Store:
    return {"next_id": 1, "tasks": []}


def load(path: Path) -> Store:
    """Read the task file. A missing or empty file means "nothing yet"."""
    if not path.exists():
        return empty_store()
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return empty_store()

    data = json.loads(text)
    if isinstance(data, list):  # an older file that was just a list of tasks
        return {"next_id": max((task["id"] for task in data), default=0) + 1, "tasks": data}
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        raise ValueError(f"{path} does not look like a task file")
    data.setdefault("next_id", max((task["id"] for task in data["tasks"]), default=0) + 1)
    return data


def save(path: Path, store: Store) -> None:
    """Write the file safely: write a temporary file, then swap it in."""
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def add(store: Store, text: str) -> dict[str, Any]:
    text = text.strip()
    if not text:
        raise ValueError("task text cannot be empty")
    task = {
        "id": store["next_id"],
        "text": text,
        "done": False,
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    store["tasks"].append(task)
    store["next_id"] += 1  # ids are never reused, even after a task is deleted
    return task


def find(store: Store, task_id: int) -> dict[str, Any] | None:
    for task in store["tasks"]:
        if task["id"] == task_id:
            return task
    return None


def complete(store: Store, task_id: int) -> dict[str, Any]:
    task = find(store, task_id)
    if task is None:
        raise KeyError(task_id)
    task["done"] = True
    return task


def remove(store: Store, task_id: int) -> dict[str, Any]:
    task = find(store, task_id)
    if task is None:
        raise KeyError(task_id)
    store["tasks"].remove(task)
    return task


def format_list(tasks: list[dict[str, Any]], show_all: bool = False) -> str:
    shown = tasks if show_all else [task for task in tasks if not task["done"]]
    if not shown:
        return 'No tasks yet. Add one with: python3 todo.py add "Buy milk"'
    lines = []
    for task in shown:
        mark = "x" if task["done"] else " "
        lines.append(f"[{mark}] {task['id']:>3}  {task['text']}")
    open_count = sum(1 for task in tasks if not task["done"])
    done_count = len(tasks) - open_count
    lines.append(f"\n{open_count} open, {done_count} done")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A tiny to-do list in your terminal.")
    parser.add_argument(
        "--file",
        help="path to the JSON task file (default: tasks.json, or $TODO_FILE)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="add a task")
    p_add.add_argument("text", nargs="+", help="what you need to do")

    p_list = sub.add_parser("list", help="list tasks")
    p_list.add_argument("--all", action="store_true", help="include finished tasks")

    p_done = sub.add_parser("done", help="mark a task as done")
    p_done.add_argument("id", type=int)

    p_remove = sub.add_parser("remove", help="delete a task")
    p_remove.add_argument("id", type=int)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = storage_path(args.file)

    try:
        store = load(path)
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"error: cannot read {path}: {exc}", file=sys.stderr)
        return 1

    if args.command == "add":
        try:
            task = add(store, " ".join(args.text))
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        save(path, store)
        print(f"added #{task['id']}: {task['text']}")

    elif args.command == "list":
        print(format_list(store["tasks"], show_all=args.all))

    elif args.command == "done":
        try:
            task = complete(store, args.id)
        except KeyError:
            print(f"error: no task with id {args.id}", file=sys.stderr)
            return 1
        save(path, store)
        print(f"done #{task['id']}: {task['text']}")

    elif args.command == "remove":
        try:
            task = remove(store, args.id)
        except KeyError:
            print(f"error: no task with id {args.id}", file=sys.stderr)
            return 1
        save(path, store)
        print(f"removed #{task['id']}: {task['text']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
