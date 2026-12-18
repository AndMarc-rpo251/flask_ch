"""Хранение задач в JSON и операции с ними."""
import json
import os
import tempfile
from pathlib import Path

from task import STATUS_DONE, STATUS_NEW, Task


class StorageManager:
    def __init__(self, filename):
        self.filename = Path(filename)
        self.tasks = []

    # ----- чтение / запись файла -----
    def load(self):
        if not self.filename.exists():
            self.tasks = []
            return self.tasks

        with self.filename.open('r', encoding='utf-8-sig') as source:
            data = json.load(source)
        if not isinstance(data, list):
            raise ValueError('Файл задач должен содержать JSON-массив')

        # Сначала преобразуем всё, чтобы при ошибке не потерять старое состояние.
        loaded = [Task.from_dict(item) for item in data]
        ids = [task.id for task in loaded]
        if len(ids) != len(set(ids)):
            raise ValueError('В файле повторяются идентификаторы задач')
        self.tasks = loaded
        return self.tasks

    def save(self):
        """Атомарная запись: временный файл, затем замена оригинала."""
        self.filename.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode='w', encoding='utf-8', dir=self.filename.parent,
                prefix='.task_', suffix='.tmp', delete=False,
            ) as target:
                temporary = Path(target.name)
                json.dump([t.to_dict() for t in self.tasks], target,
                          ensure_ascii=False, indent=4)
                target.flush()
                os.fsync(target.fileno())
            os.replace(temporary, self.filename)
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()

    def _save_or_rollback(self, rollback):
        try:
            self.save()
        except OSError:
            rollback()
            raise

    def _index_of(self, task_id):
        for index, task in enumerate(self.tasks):
            if task.id == task_id:
                return index
        raise ValueError('Задача не найдена')

    # ----- операции -----
    def add(self, task):
        self.tasks.append(task)
        self._save_or_rollback(self.tasks.pop)
        return task

    def update(self, task_id, title, description, author):
        task = self.tasks[self._index_of(task_id)]
        before = (task.title, task.description, task.author)
        task.title, task.description, task.author = title, description, author

        def rollback():
            task.title, task.description, task.author = before

        self._save_or_rollback(rollback)
        return task

    def delete(self, task_id):
        index = self._index_of(task_id)
        removed = self.tasks.pop(index)
        self._save_or_rollback(lambda: self.tasks.insert(index, removed))

    def toggle_status(self, task_id):
        task = self.tasks[self._index_of(task_id)]
        before = task.status
        task.status = STATUS_NEW if before == STATUS_DONE else STATUS_DONE

        def rollback():
            task.status = before

        self._save_or_rollback(rollback)
        return task
