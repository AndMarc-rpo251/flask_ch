"""Проверка модели и хранилища без графического окна."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))

from storage import StorageManager  # noqa: E402
from task import Task  # noqa: E402


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / 'task.json'
        self.storage = StorageManager(self.path)

    def tearDown(self):
        self.dir.cleanup()

    def test_crud_and_reload(self):
        task = self.storage.add(Task(title='A', description='B'))
        self.storage.update(task.id, 'A2', 'B2', 'Я')
        self.storage.toggle_status(task.id)

        reloaded = StorageManager(self.path)
        reloaded.load()
        self.assertEqual(reloaded.tasks[0].title, 'A2')
        self.assertEqual(reloaded.tasks[0].status, 'Выполнена')
        self.assertEqual(reloaded.tasks[0].author, 'Я')

        self.storage.toggle_status(task.id)
        self.assertEqual(self.storage.tasks[0].status, 'Новая')

        self.storage.delete(task.id)
        self.assertEqual(self.storage.tasks, [])
        with self.assertRaises(ValueError):
            self.storage.delete(task.id)

    def test_old_formats_are_migrated(self):
        self.path.write_text(json.dumps(['просто строка', {'title': 'T', 'content': 'C'}]),
                             encoding='utf-8')
        tasks = self.storage.load()
        self.assertEqual(tasks[0].title, 'просто строка')
        self.assertEqual(tasks[1].description, 'C')

    def test_duplicate_ids_rejected(self):
        self.path.write_text(json.dumps([{'title': 'a', 'id': '1'}, {'title': 'b', 'id': '1'}]),
                             encoding='utf-8')
        with self.assertRaises(ValueError):
            self.storage.load()


if __name__ == '__main__':
    unittest.main()
