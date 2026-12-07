"""Mini-Boss M2: Менеджер заметок и задач с сохранением в JSON."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class NoteItem:
    """Одна заметка/задача в менеджере."""

    id: int
    title: str
    tags: list[str] = field(default_factory=list)
    done: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Преобразовать заметку в словарь для записи в JSON."""
        # Шаг 1: верни словарь с ключами "id", "title", "tags" (копия списка!) и "done"
        raise NotImplementedError

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "NoteItem":
        """Создать NoteItem из словаря (например, прочитанного из JSON)."""
        # Шаг 1: достань обязательные поля id и title (проверь, что title не пустой)
        # Шаг 2: нормализуй tags (strip + lower, без пустых и дубликатов) и верни NoteItem
        raise NotImplementedError


class NotesStore:
    """Хранилище заметок с фильтрацией по тегам и безопасным JSON-сохранением."""

    def __init__(self, storage_path: str | Path) -> None:
        self.storage_path = Path(storage_path)
        self.notes: list[NoteItem] = []

    def add_note(self, title: str, tags: list[str] | None = None) -> NoteItem:
        """Добавить новую заметку и вернуть созданный NoteItem.

        Требования:
        - Если title после .strip() пустой -> raise ValueError.
        - Нормализуй tags (strip + lower, убери пустые и дубликаты, не мутируя входной список).
        - Присвой уникальный id = max(существующих id, default=0) + 1.
        - Сохрани заметку в self.notes и верни её.
        """
        # Шаг 1: очисти title и проверь, что он не пустой
        # Шаг 2: аккуратно нормализуй tags (если None -> [])
        # Шаг 3: вычисли следующий id, создай NoteItem, добавь в self.notes и верни
        raise NotImplementedError

    def list_by_tag(self, tag: str) -> list[NoteItem]:
        """Вернуть список заметок, у которых есть указанный тег (без учёта регистра)."""
        # Шаг 1: нормализуй tag (.strip().lower()); если пустой — верни []
        # Шаг 2: отфильтруй self.notes, сохраняя исходный порядок
        raise NotImplementedError

    def mark_done(self, note_id: int) -> NoteItem:
        """Отметить заметку с note_id как выполненную (done=True) и вернуть её.

        Если заметка не найдена -> raise KeyError.
        """
        # Шаг 1: найди заметку в self.notes по id
        # Шаг 2: выставь done = True и верни заметку; если не найдена — raise KeyError(...)
        raise NotImplementedError

    def save(self) -> Path:
        """Сохранить все заметки в UTF-8 JSON-файл и вернуть self.storage_path."""
        # Шаг 1: создай родительские папки через self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        # Шаг 2: сериализуй [note.to_dict() for note in self.notes] через json.dumps(..., ensure_ascii=False, indent=2)
        # Шаг 3: запиши текст через write_text(..., encoding="utf-8") и верни self.storage_path
        raise NotImplementedError

    def load(self) -> list[NoteItem]:
        """Загрузить заметки из JSON-файла, безопасно переживая отсутствие файла и битый JSON."""
        # Шаг 1: если файл не существует -> self.notes = [] и верни self.notes
        # Шаг 2: прочитай файл и распарси json.loads(...) внутри try/except (OSError, json.JSONDecodeError)
        # Шаг 3: если данные не list или JSON битый -> self.notes = [] и верни self.notes
        # Шаг 4: преобразуй валидные словари через NoteItem.from_dict(...), обнови self.notes и верни их
        raise NotImplementedError
