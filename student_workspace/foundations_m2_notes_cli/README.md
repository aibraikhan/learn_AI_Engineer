# Мини-Boss M2: CLI-менеджер заметок и задач (JSON)

Практический проект по итогам модуля **M2 (Python с нуля II: Словари, файлы, ошибки и классы)**.

## Что нужно реализовать

Откройте файл `notes_manager.py` и реализуйте:

1. **`NoteItem`** (`@dataclass`):
   - Поля: `id: int`, `title: str`, `tags: list[str] = field(default_factory=list)`, `done: bool = False`.
   - `to_dict()` — преобразование в словарь (не делясь ссылкой на внутренний список `tags`).
   - `from_dict(raw)` — безопасная сборка `NoteItem` из словаря с валидацией и нормализацией тегов.

2. **`NotesStore(storage_path: Path)`**:
   - `add_note(title, tags=None)` — проверка непустого `title` (`ValueError`), нормализация тегов (`strip`, `lower`, удаление дубликатов), последовательный `id`.
   - `list_by_tag(tag)` — поиск заметок по тегу без учёта регистра и лишних пробелов.
   - `mark_done(note_id)` — перевод `done=True` или `KeyError`, если ID не найден.
   - `save()` — создание недостающих папок (`mkdir(parents=True, exist_ok=True)`) и сохранение в UTF-8 JSON (`ensure_ascii=False, indent=2`).
   - `load()` — загрузка списка заметок с защитой от отсутствующего файла и битого JSON (возвращает `[]` и не падает).

## Как проверить решение

Нажмите **«Проверить Босс-проект»** на карточке босса M2 в интерфейсе **AI Engineer Forge 2027**.
