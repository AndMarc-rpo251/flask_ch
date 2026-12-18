"""Модель одной задачи."""
from dataclasses import asdict, dataclass, field
from datetime import datetime
from uuid import uuid4

DEFAULT_AUTHOR = 'Пользователь'
STATUS_NEW = 'Новая'
STATUS_DONE = 'Выполнена'


def _now():
    return datetime.now().isoformat(timespec='seconds')


@dataclass
class Task:
    title: str
    description: str = ''
    status: str = STATUS_NEW
    author: str = DEFAULT_AUTHOR
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: str = field(default_factory=_now)

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        # Совсем старый формат: задача — просто строка с названием.
        if isinstance(data, str):
            return cls(title=data)
        if not isinstance(data, dict) or not isinstance(data.get('title'), str):
            raise ValueError('Некорректная запись задачи')

        # Старые записи хранили текст в поле content.
        description = data.get('description', data.get('content', ''))
        status = data.get('status', STATUS_NEW)
        author = data.get('author', DEFAULT_AUTHOR)
        if not isinstance(description, str):
            raise ValueError('Описание задачи должно быть строкой')
        if not isinstance(status, str) or not isinstance(author, str):
            raise ValueError('Некорректные поля задачи')

        return cls(
            title=data['title'],
            description=description,
            status=status,
            author=author,
            id=str(data.get('id') or uuid4()),
            created_at=str(data.get('created_at') or _now()),
        )
