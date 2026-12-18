"""Создание элементов окна и отображение задач."""
import tkinter as tk

from task import DEFAULT_AUTHOR, STATUS_DONE
from ui.Interface import Interface

BG = '#202020'
FIELD_BG = '#303030'


class TaskView(Interface):
    def __init__(self):
        super().__init__()
        self.build()

    def _caption(self, text):
        tk.Label(self.root, text=text, bg=BG, fg='white').pack(anchor='w', padx=20)

    def build(self):
        self.label(self.root, 'TASK MANAGER').pack(pady=10)

        self.task_list = self.listbox(self.root)
        self.task_list.pack(fill='both', expand=True, padx=20, pady=(4, 8))

        self._caption('Название задачи')
        self.title_entry = self.entry(self.root)
        self.title_entry.pack(fill='x', padx=20, pady=(2, 8))

        self._caption('Автор')
        self.author_entry = self.entry(self.root)
        self.author_entry.pack(fill='x', padx=20, pady=(2, 8))
        self.author_entry.insert(0, DEFAULT_AUTHOR)

        self._caption('Содержимое задачи')
        self.description = tk.Text(
            self.root, font=('Arial', 11), height=7, wrap='word',
            bg=FIELD_BG, fg='white', insertbackground='white',
        )
        self.description.pack(fill='both', expand=True, padx=20, pady=(2, 8))

        self.buttons = tk.Frame(self.root, bg=BG)
        self.buttons.pack(pady=(0, 12))

    def set_actions(self, manager):
        self.task_list.bind('<<ListboxSelect>>', manager.select_task)
        actions = [
            ('Добавить', manager.create_task),
            ('Сохранить', manager.edit_task),
            ('Статус', manager.toggle_status),
            ('Удалить', manager.delete_task),
            ('Очистить', manager.clear_fields),
        ]
        for text, command in actions:
            self.button(self.buttons, text, command).pack(side='left', padx=3)

    def get_input(self):
        return (
            self.title_entry.get().strip(),
            self.description.get('1.0', 'end-1c'),
            self.author_entry.get().strip(),
        )

    def show_tasks(self, tasks, selected_id=None):
        labels = [f"{'✓' if t.status == STATUS_DONE else '○'}  {t.title}" for t in tasks]
        self.task_list.show_tasks(labels)
        for index, task in enumerate(tasks):
            if selected_id is not None and task.id == selected_id:
                self.task_list.selection_set(index)
                self.task_list.activate(index)
                break

    def show_task(self, task):
        self._set_entry(self.title_entry, task.title)
        self._set_entry(self.author_entry, task.author)
        self.description.delete('1.0', tk.END)
        self.description.insert('1.0', task.description)

    @staticmethod
    def _set_entry(entry, value):
        entry.delete(0, tk.END)
        entry.insert(0, value)

    def clear_fields(self):
        self.task_list.selection_clear(0, tk.END)
        self.title_entry.delete(0, tk.END)
        self.description.delete('1.0', tk.END)
        self._set_entry(self.author_entry, DEFAULT_AUTHOR)

    def ask_confirm(self, title, text):
        return self.confirm(title, text)
