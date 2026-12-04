"""Tests for todo.py. Run with: python3 -m unittest discover -s tests -v"""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import todo


class StorageTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "tasks.json"

    def test_load_missing_file_returns_an_empty_store(self):
        self.assertEqual(todo.load(self.path), {"next_id": 1, "tasks": []})

    def test_load_empty_file_returns_an_empty_store(self):
        self.path.write_text("   \n", encoding="utf-8")
        self.assertEqual(todo.load(self.path)["tasks"], [])

    def test_save_then_load_roundtrip(self):
        store = todo.empty_store()
        todo.add(store, "Buy milk")
        todo.save(self.path, store)
        loaded = todo.load(self.path)
        self.assertEqual(loaded, store)

    def test_save_leaves_no_temp_file(self):
        todo.save(self.path, todo.empty_store())
        self.assertEqual([p.name for p in self.path.parent.iterdir()], ["tasks.json"])

    def test_old_list_format_still_loads(self):
        old = [{"id": 1, "text": "Buy milk", "done": False, "created": "2026-01-01T00:00:00+00:00"}]
        self.path.write_text(json.dumps(old), encoding="utf-8")
        store = todo.load(self.path)
        self.assertEqual(store["tasks"], old)
        self.assertEqual(store["next_id"], 2)

    def test_load_rejects_other_json(self):
        self.path.write_text(json.dumps({"hello": "world"}), encoding="utf-8")
        with self.assertRaises(ValueError):
            todo.load(self.path)


class TaskTests(unittest.TestCase):
    def setUp(self):
        self.store = todo.empty_store()

    def test_add_gives_increasing_ids(self):
        first = todo.add(self.store, "Buy milk")
        second = todo.add(self.store, "Call mum")
        self.assertEqual((first["id"], second["id"]), (1, 2))
        self.assertFalse(first["done"])
        self.assertIn("created", first)

    def test_add_strips_whitespace(self):
        self.assertEqual(todo.add(self.store, "  Buy milk  ")["text"], "Buy milk")

    def test_add_rejects_empty_text(self):
        with self.assertRaises(ValueError):
            todo.add(self.store, "   ")

    def test_complete_marks_task_done(self):
        todo.add(self.store, "Buy milk")
        todo.complete(self.store, 1)
        self.assertTrue(self.store["tasks"][0]["done"])

    def test_complete_unknown_id_raises(self):
        with self.assertRaises(KeyError):
            todo.complete(self.store, 99)

    def test_remove_deletes_task(self):
        todo.add(self.store, "Buy milk")
        todo.add(self.store, "Call mum")
        removed = todo.remove(self.store, 1)
        self.assertEqual(removed["text"], "Buy milk")
        self.assertEqual([task["id"] for task in self.store["tasks"]], [2])

    def test_remove_unknown_id_raises(self):
        with self.assertRaises(KeyError):
            todo.remove(self.store, 99)

    def test_ids_are_not_reused_after_remove(self):
        todo.add(self.store, "one")
        todo.add(self.store, "two")
        todo.remove(self.store, 2)
        self.assertEqual(todo.add(self.store, "three")["id"], 3)


class FormatTests(unittest.TestCase):
    def test_list_hides_done_tasks_by_default(self):
        store = todo.empty_store()
        todo.add(store, "open task")
        todo.add(store, "finished task")
        todo.complete(store, 2)
        text = todo.format_list(store["tasks"])
        self.assertIn("open task", text)
        self.assertNotIn("finished task", text)
        self.assertIn("1 open, 1 done", text)

    def test_list_all_shows_done_tasks(self):
        store = todo.empty_store()
        todo.add(store, "finished task")
        todo.complete(store, 1)
        text = todo.format_list(store["tasks"], show_all=True)
        self.assertIn("[x]   1  finished task", text)

    def test_empty_list_gives_a_hint(self):
        self.assertIn("No tasks yet", todo.format_list([]))


class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.file = str(Path(self._tmp.name) / "tasks.json")

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = todo.main(["--file", self.file, *args])
        return code, out.getvalue(), err.getvalue()

    def test_add_then_list_from_disk(self):
        code, out, _ = self.run_cli("add", "Buy", "milk")
        self.assertEqual(code, 0)
        self.assertIn("added #1: Buy milk", out)
        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("Buy milk", out)

    def test_done_and_remove_from_disk(self):
        self.run_cli("add", "Buy milk")
        code, out, _ = self.run_cli("done", "1")
        self.assertEqual(code, 0)
        self.assertIn("done #1", out)
        code, out, _ = self.run_cli("remove", "1")
        self.assertEqual(code, 0)
        self.assertIn("removed #1", out)
        self.assertEqual(todo.load(Path(self.file))["tasks"], [])

    def test_unknown_id_exits_with_error(self):
        code, out, err = self.run_cli("done", "42")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("no task with id 42", err)

    def test_broken_file_exits_with_error(self):
        Path(self.file).write_text("{not json", encoding="utf-8")
        code, _, err = self.run_cli("list")
        self.assertEqual(code, 1)
        self.assertIn("cannot read", err)


if __name__ == "__main__":
    unittest.main()
