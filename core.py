"""Логика приложения: связывает хранилище и окно."""
from pathlib import Path

from storage import StorageManager
from task import DEFAULT_AUTHOR, Task
from view import TaskView


class TaskManager:
    def __init__(self, filename=None, view=None):
        if filename is None:
            filename = Path(__file__).resolve().parent / 'task.json'
        self.storage = StorageManager(filename)
        self.view = view if view is not None else TaskView()
        self.selected_id = None
        self.view.set_actions(self)
        try:
            self.storage.load()
        except (OSError, ValueError) as error:
            self.view.error('Ошибка загрузки', f'Не удалось прочитать задачи:\n{error}')
        self.show_tasks()

    # ----- отображение -----
    def show_tasks(self):
        self.view.show_tasks(self.storage.tasks, self.selected_id)

    def _selected(self):
        return next((t for t in self.storage.tasks if t.id == self.selected_id), None)

    def select_task(self, event=None):
        selection = self.view.task_list.curselection()
        if not selection or selection[0] >= len(self.storage.tasks):
            return
        task = self.storage.tasks[selection[0]]
        self.selected_id = task.id
        self.view.show_task(task)

    # ----- общие помощники -----
    def _require_selected(self, message):
        task = self._selected()
        if task is None:
            self.view.warning('Выбор задачи', message)
        return task

    def _read_form(self):
        title, description, author = self.view.get_input()
        if not title:
            self.view.warning('Название задачи', 'Введите название задачи.')
            return None
        return title, description, author or DEFAULT_AUTHOR

    def _run(self, error_title, action, *args):
        """Выполняет операцию хранилища; при ошибке показывает окно и возвращает False."""
        try:
            action(*args)
        except (OSError, ValueError) as error:
            self.view.error(error_title, str(error))
            return False
        return True

    # ----- действия -----
    def create_task(self):
        form = self._read_form()
        if form is None:
            return
        title, description, author = form
        task = Task(title=title, description=description, author=author)
        if not self._run('Ошибка сохранения', self.storage.add, task):
            return
        self.clear_fields()
        self.show_tasks()

    def edit_task(self):
        task = self._require_selected('Выберите задачу для редактирования.')
        if task is None:
            return
        form = self._read_form()
        if form is None:
            return
        if self._run('Ошибка сохранения', self.storage.update, task.id, *form):
            self.show_tasks()

    def delete_task(self):
        task = self._require_selected('Выберите задачу для удаления.')
        if task is None:
            return
        if not self.view.ask_confirm('Удаление', f'Удалить задачу «{task.title}»?'):
            return
        if self._run('Ошибка удаления', self.storage.delete, task.id):
            self.clear_fields()
            self.show_tasks()

    def toggle_status(self):
        task = self._require_selected('Выберите задачу для смены статуса.')
        if task is None:
            return
        if self._run('Ошибка сохранения', self.storage.toggle_status, task.id):
            self.show_tasks()

    def clear_fields(self):
        self.selected_id = None
        self.view.clear_fields()

    def run(self):
        self.view.root.mainloop()
