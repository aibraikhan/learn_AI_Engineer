"""Module 2: Python Foundations II — Dicts, Sets, Tuples, Errors, Pathlib/JSON, OOP & Clean Tests."""

MODULE: dict = {
    "id": "m2-python-dicts-files-oop",
    "order": 2,
    "code": "M2",
    "tier": "junior",
    "title": "Python с нуля II: Словари, файлы, ошибки и классы",
    "subtitle": "Переход от скриптов к инженерному коду: dict и JSON, множества set, try/except, чтение файлов через pathlib и основы ООП (class).",
    "grade_unlocked": "L2: Python Foundations II",
    "skills": [
        "Словари dict и .get()",
        "Подсчёт и группировка",
        "Set и Tuple Unpacking",
        "try / except",
        "JSON и Pathlib",
        "Классы, __init__ и Dataclass",
        "Базовые unit-тесты",
    ],
    "ai_setup_required": "none",
    "boss": {
        "id": "boss-m2",
        "title": "Мини-Boss M2: CLI-менеджер заметок и задач (JSON)",
        "workspace_dir": "student_workspace/foundations_m2_notes_cli",
        "xp_reward": 280,
        "deliverables": ["notes_manager.py"],
        "description_markdown": (
            "### Миссия Мини-Boss M2 — Менеджер заметок с сохранением в JSON\n\n"
            "В этом проекте ты объединишь все ключевые инструменты модуля M2: "
            "`@dataclass`, словари, множества/списки для тегов, `try/except`, `pathlib.Path` и `json`.\n\n"
            "#### Что нужно реализовать в `student_workspace/foundations_m2_notes_cli/notes_manager.py`:\n"
            "1. **`@dataclass class NoteItem`**:\n"
            "   - Поля: `id: int`, `title: str`, `tags: list[str] = field(default_factory=list)`, `done: bool = False`.\n"
            "   - `to_dict(self) -> dict[str, Any]` — возвращает словарь `{\"id\", \"title\", \"tags\", \"done\"}` "
            "с копией списка `tags` (чтобы изменение словаря не меняло сам объект `NoteItem`).\n"
            "   - `@classmethod from_dict(cls, raw: dict[str, Any]) -> NoteItem` — создаёт `NoteItem` из словаря, "
            "очищая `title` (если пустой — `ValueError`) и нормализуя `tags` (`strip`, `lower`, без пустых и дубликатов).\n\n"
            "2. **`class NotesStore`**:\n"
            "   - `__init__(self, storage_path: str | Path)` — сохраняет `self.storage_path = Path(storage_path)` и `self.notes: list[NoteItem] = []`.\n"
            "   - `add_note(self, title: str, tags: list[str] | None = None) -> NoteItem` — "
            "проверяет непустой `title` (иначе `ValueError`), нормализует `tags` без мутации входного списка, "
            "назначает `id = max((n.id for n in self.notes), default=0) + 1`, добавляет заметку в `self.notes` и возвращает её.\n"
            "   - `list_by_tag(self, tag: str) -> list[NoteItem]` — ищет заметки по нормализованному тегу (`strip().lower()`), сохраняя порядок.\n"
            "   - `mark_done(self, note_id: int) -> NoteItem` — ставит `done = True` и возвращает заметку, либо выбрасывает `KeyError`, если `note_id` не найден.\n"
            "   - `save(self) -> Path` — создаёт родительские директории (`mkdir(parents=True, exist_ok=True)`), "
            "сохраняет список заметок в UTF-8 JSON (`ensure_ascii=False, indent=2`) и возвращает `self.storage_path`.\n"
            "   - `load(self) -> list[NoteItem]` — если файла нет или JSON повреждён / не является списком, "
            "безопасно сбрасывает `self.notes = []` без падения программы; иначе загружает `NoteItem` через `from_dict` и возвращает `self.notes`."
        ),
        "notebook_blueprint": (
            "Нарисуй схему потока данных NotesStore:\n"
            "[add_note / mark_done] -> [self.notes: list[NoteItem]] --(to_dict + json.dumps)--> [storage_path (.json)]\n"
            "[storage_path (.json)] --(exists? + try json.loads + NoteItem.from_dict)--> [self.notes] (или [] при ошибке)"
        ),
        "test_code": r'''from pathlib import Path
import json
import pytest

from notes_manager import NoteItem, NotesStore


def test_note_item_dataclass_and_dict_roundtrip():
    n1 = NoteItem(id=1, title="Изучить dict")
    n2 = NoteItem(id=2, title="Изучить set")
    n1.tags.append("python")
    assert n2.tags == [], "Поле tags должно использовать default_factory=list"

    as_dict = n1.to_dict()
    assert as_dict == {"id": 1, "title": "Изучить dict", "tags": ["python"], "done": False}
    as_dict["tags"].append("mutated")
    assert n1.tags == ["python"], "to_dict() не должен отдавать ссылку на внутренний список tags"

    restored = NoteItem.from_dict({"id": 5, "title": "  Купить молоко ", "tags": ["Home", " home ", ""], "done": True})
    assert restored.id == 5
    assert restored.title == "Купить молоко"
    assert restored.tags == ["home"]
    assert restored.done is True

    with pytest.raises(ValueError):
        NoteItem.from_dict({"id": 6, "title": "   "})


def test_add_note_normalization_and_validation(tmp_path: Path):
    store = NotesStore(tmp_path / "notes.json")
    caller_tags = [" Python ", "python", "", "AI"]

    first = store.add_note("  Разобрать pathlib  ", tags=caller_tags)
    second = store.add_note("Написать тесты")

    assert caller_tags == [" Python ", "python", "", "AI"], "Входной список тегов нельзя мутировать"
    assert first.id == 1
    assert first.title == "Разобрать pathlib"
    assert first.tags == ["python", "ai"]
    assert first.done is False
    assert second.id == 2
    assert second.tags == []

    with pytest.raises(ValueError):
        store.add_note("   ")


def test_list_by_tag_and_mark_done(tmp_path: Path):
    store = NotesStore(tmp_path / "notes.json")
    n1 = store.add_note("Задача 1", tags=["Backend", "SQL"])
    store.add_note("Задача 2", tags=["frontend"])
    n3 = store.add_note("Задача 3", tags=["sql", "tests"])

    sql_notes = store.list_by_tag("  SQL ")
    assert [n.id for n in sql_notes] == [n1.id, n3.id]
    assert store.list_by_tag("   ") == []
    assert store.list_by_tag("missing") == []

    updated = store.mark_done(n1.id)
    assert updated.done is True
    assert store.notes[0].done is True

    with pytest.raises(KeyError):
        store.mark_done(999)


def test_save_and_load_roundtrip_with_cyrillic(tmp_path: Path):
    target = tmp_path / "nested" / "dir" / "notes.json"
    store = NotesStore(target)
    n1 = store.add_note("Заметка на русском", tags=["Обучение", "Python"])
    store.add_note("Вторая заметка", tags=["json"])
    store.mark_done(n1.id)

    saved_path = store.save()
    assert saved_path == target
    assert target.exists()

    raw_text = target.read_text(encoding="utf-8")
    assert "Заметка на русском" in raw_text, "JSON должен сохранять кириллицу без \\uXXXX (ensure_ascii=False)"
    parsed = json.loads(raw_text)
    assert isinstance(parsed, list) and len(parsed) == 2

    reloaded = NotesStore(target)
    loaded_notes = reloaded.load()
    assert len(loaded_notes) == 2
    assert loaded_notes[0].title == "Заметка на русском"
    assert loaded_notes[0].done is True
    assert loaded_notes[0].tags == ["обучение", "python"]
    assert reloaded.add_note("Третья").id == 3


def test_load_missing_and_corrupted_json_safely(tmp_path: Path):
    missing_store = NotesStore(tmp_path / "does_not_exist.json")
    assert missing_store.load() == []
    assert missing_store.notes == []

    broken_path = tmp_path / "broken.json"
    broken_path.write_text("{not valid json", encoding="utf-8")
    broken_store = NotesStore(broken_path)
    broken_store.add_note("Старая заметка")
    assert broken_store.load() == []
    assert broken_store.notes == []

    wrong_root = tmp_path / "wrong_root.json"
    wrong_root.write_text('{"id": 1, "title": "not a list"}', encoding="utf-8")
    wrong_store = NotesStore(wrong_root)
    assert wrong_store.load() == []
''',
    },
    "lessons": [
        {
            "id": "m2-l1-dicts-basics-get",
            "order": 1,
            "title": "Словари dict, безопасный .get() и обход пар",
            "lesson_type": "python",
            "xp": 85,
            "estimated_minutes": 12,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Словарь (`dict`) — телефонная книга в Python\n\n"
                "В списке `list` мы ищем элементы по номеру-индексу (`items[0]`). "
                "В словаре `dict` каждый элемент хранится под понятным именем — **ключом** (`key: value`), "
                "поэтому нужные данные находятся мгновенно (как слово по алфавитному указателю).\n\n"
                "#### 1. `d[key]` против `d.get(key, default)`\n"
                "- `config[\"timeout\"]` вернёт значение, если ключ есть, но уронит программу с ошибкой **`KeyError`**, если ключа нет.\n"
                "- `config.get(\"timeout\", 30)` **никогда не падает**: если ключа нет, метод аккуратно вернёт значение по умолчанию (`30`, или `None`, если не указывать второй аргумент).\n\n"
                "#### 2. Добавление, обновление и копирование\n"
                "- `d[\"retries\"] = 3` — добавит новый ключ или перезапишет старый.\n"
                "- Всегда делай копию перед изменением чужого словаря (`result = base.copy()` или `dict(base)`), "
                "чтобы не испортить исходные данные вызывающего кода.\n\n"
                "#### 3. Три главных способа обойти словарь\n"
                "- `for k in d.keys():` — перебор только ключей (то же самое, что `for k in d:`).\n"
                "- `for v in d.values():` — перебор только значений.\n"
                "- `for k, v in d.items():` — перебор сразу пары `(ключ, значение)`."
            ),
            "worked_example_markdown": (
                "### Пример: чтение цены и настройка лимитов без падения\n\n"
                "**Входные данные:**\n"
                "```python\n"
                "prices = {\"tea\": 120, \"coffee\": 250}\n"
                "extra = {\"coffee\": 280, \"cake\": 350}\n"
                "```\n\n"
                "**Разбор по шагам:**\n"
                "1. Ищем ключ `\"juice\"`, которого нет в `prices`:\n"
                "   - `prices[\"juice\"]` вызвал бы `KeyError`.\n"
                "   - `prices.get(\"juice\", 0)` безопасно возвращает `0`.\n"
                "2. Объединяем словари без изменения `prices`:\n"
                "   - Шаг 1: `menu = prices.copy()` -> `{\"tea\": 120, \"coffee\": 250}`.\n"
                "   - Шаг 2: `for item, cost in extra.items(): menu[item] = cost`\n"
                "     - Итерация 1: `item=\"coffee\", cost=280` -> ключ уже был, цена обновилась до `280`.\n"
                "     - Итерация 2: `item=\"cake\", cost=350` -> добавился новый ключ.\n"
                "3. Итог: `menu == {\"tea\": 120, \"coffee\": 280, \"cake\": 350}`, а исходный `prices` не изменился.\n\n"
                "> **Частая ошибка:** писать `result = base` вместо `result = base.copy()`. "
                "Без `.copy()` обе переменные смотрят на один и тот же словарь, и изменения в `result` испортят `base`."
            ),
            "official_docs": {
                "title": "Python Docs — Mapping Types: dict & dict.get()",
                "url": "https://docs.python.org/3/library/stdtypes.html#mapping-types-dict",
                "signature": "d.get(key, default=None) | d.keys() | d.values() | d.items()",
                "ru_explanation": (
                    "Метод `.get(key, default)` возвращает значение по ключу `key`, если оно есть в словаре, "
                    "иначе возвращает `default` без выброса исключения `KeyError`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M2-01",
                "title": "dict vs list и безопасный .get()",
                "what_to_draw": (
                    "Нарисуй словарь как ящички с ярлыками (ключ -> значение) и стрелки-развилки для `d[k]` (ошибка KeyError, если пусто) "
                    "против `d.get(k, default)` (запасное значение)."
                ),
                "why_it_matters": (
                    "Почти все настройки, JSON-ответы API и профили пользователей в Python приходят в виде словарей. "
                    "Умение читать их безопасно спасает сервис от падений на первом же пропущенном поле."
                ),
            },
            "interview_trap": {
                "question": "В чём разница между `d[key]` и `d.get(key)`? Когда нужно использовать первый вариант, а когда второй?",
                "ideal_answer": (
                    "`d[key]` при отсутствии ключа выбрасывает `KeyError`, а `d.get(key, default)` возвращает `default` (по умолчанию `None`). "
                    "`d[key]` стоит использовать, когда отсутствие ключа — это реальная ошибка в данных, о которой нужно узнать сразу; "
                    "`.get()` — когда поле необязательное и у нас есть разумное значение по умолчанию."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` три небольшие функции для работы со словарями:\n\n"
                "1. **`get_config_value(config: dict[str, int], key: str, default: int = 0) -> int`**\n"
                "   - Безопасно возвращает значение по ключу `key` или `default`, если ключа нет.\n\n"
                "2. **`apply_updates(base: dict[str, int], updates: dict[str, int]) -> dict[str, int]`**\n"
                "   - Создаёт **новый** словарь на основе `base` (не изменяя исходный `base`!), "
                "переносит/обновляет в нём все пары из `updates` и возвращает результат.\n\n"
                "3. **`sum_positive_values(metrics: dict[str, int]) -> int`**\n"
                "   - Проходит по значениям словаря `metrics` и возвращает сумму только строго положительных чисел (`> 0`).\n\n"
                "#### Примеры:\n"
                "- `get_config_value({\"timeout\": 30}, \"timeout\")` -> `30`\n"
                "- `get_config_value({\"timeout\": 30}, \"retries\", default=3)` -> `3`\n"
                "- `apply_updates({\"a\": 1, \"b\": 2}, {\"b\": 20, \"c\": 30})` -> `{\"a\": 1, \"b\": 20, \"c\": 30}`\n"
                "- `sum_positive_values({\"ok\": 5, \"err\": -2, \"skip\": 0, \"warn\": 3})` -> `8`"
            ),
            "starter_code": '''def get_config_value(config: dict[str, int], key: str, default: int = 0) -> int:
    # Шаг 1: верни значение по ключу key с помощью .get(..., default)
    raise NotImplementedError


def apply_updates(base: dict[str, int], updates: dict[str, int]) -> dict[str, int]:
    # Шаг 1: сделай копию словаря base, чтобы не менять оригинал
    # Шаг 2: перебери пары (k, v) из updates.items() и запиши в копию
    # Шаг 3: верни обновлённую копию
    raise NotImplementedError


def sum_positive_values(metrics: dict[str, int]) -> int:
    # Шаг 1: заведи счётчик total = 0
    # Шаг 2: пройди циклом по metrics.values() и прибавляй только значения > 0
    # Шаг 3: верни total
    raise NotImplementedError
''',
            "reference_solution": '''def get_config_value(config: dict[str, int], key: str, default: int = 0) -> int:
    return config.get(key, default)


def apply_updates(base: dict[str, int], updates: dict[str, int]) -> dict[str, int]:
    result = base.copy()
    for key, value in updates.items():
        result[key] = value
    return result


def sum_positive_values(metrics: dict[str, int]) -> int:
    total = 0
    for value in metrics.values():
        if value > 0:
            total += value
    return total
''',
            "test_code": '''from solution import apply_updates, get_config_value, sum_positive_values


def test_get_config_value():
    cfg = {"timeout": 30, "retries": 0}
    assert get_config_value(cfg, "timeout") == 30
    assert get_config_value(cfg, "retries", default=5) == 0
    assert get_config_value(cfg, "workers") == 0
    assert get_config_value(cfg, "workers", default=4) == 4


def test_apply_updates_does_not_mutate_inputs():
    base = {"a": 1, "b": 2}
    updates = {"b": 20, "c": 30}
    merged = apply_updates(base, updates)

    assert merged == {"a": 1, "b": 20, "c": 30}
    assert base == {"a": 1, "b": 2}
    assert updates == {"b": 20, "c": 30}
    assert merged is not base


def test_sum_positive_values():
    assert sum_positive_values({"ok": 5, "err": -2, "skip": 0, "warn": 3}) == 8
    assert sum_positive_values({"a": -1, "b": 0}) == 0
    assert sum_positive_values({}) == 0
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Как безопасно читать ключ",
                    "content": "В первой функции достаточно одной строки: `return config.get(key, default)` — этот метод сам вернёт `default`, если ключа нет (даже если в словаре лежит `0`).",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Копирование перед обновлением",
                    "content": "В `apply_updates` начни с `result = base.copy()`, затем в цикле `for key, value in updates.items(): result[key] = value`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Подсчёт положительных значений",
                    "content": "В `sum_positive_values` перебирай `for value in metrics.values():` и внутри проверяй `if value > 0: total += value`.",
                },
            ],
        },
        {
            "id": "m2-l2-dicts-counting-grouping",
            "order": 2,
            "title": "Инженерный паттерн №1: подсчёт, группировка и инверсия dict",
            "lesson_type": "python",
            "xp": 90,
            "estimated_minutes": 14,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Три самых частых алгоритма на словарях\n\n"
                "Почти в каждом бэкенде или скрипте анализа данных встречаются три базовые задачи:\n\n"
                "1. **Подсчёт частот (`dict[str, int]`)**\n"
                "   Классический приём с `.get()`:\n"
                "   ```python\n"
                "   counts[tag] = counts.get(tag, 0) + 1\n"
                "   ```\n"
                "   Если тега ещё нет в словаре, `.get(tag, 0)` даст `0`, прибавится `1`, и запишется `1`.\n\n"
                "2. **Группировка в списки (`dict[str, list[str]]`)**\n"
                "   Чтобы собрать все значения под общим ключом, сначала убеждаемся, что список уже создан:\n"
                "   ```python\n"
                "   if group not in grouped:\n"
                "       grouped[group] = []\n"
                "   grouped[group].append(item)\n"
                "   ```\n"
                "   Либо в одну строку через `grouped.setdefault(group, []).append(item)`.\n\n"
                "3. **Инверсия словаря** — поменять ключи и значения местами: `{v: k for k, v in mapping.items()}`."
            ),
            "worked_example_markdown": (
                "### Пример: подсчёт оценок и группировка задач\n\n"
                "**Входные данные:**\n"
                "```python\n"
                "words = [\"bug\", \"fix\", \"bug\"]\n"
                "```\n\n"
                "**Пошаговое состояние словаря `counts = {}`:**\n"
                "1. Слово `\"bug\"`: `counts.get(\"bug\", 0)` равно `0` -> `counts[\"bug\"] = 0 + 1` -> `{\"bug\": 1}`.\n"
                "2. Слово `\"fix\"`: `counts.get(\"fix\", 0)` равно `0` -> `counts[\"fix\"] = 0 + 1` -> `{\"bug\": 1, \"fix\": 1}`.\n"
                "3. Слово `\"bug\"`: `counts.get(\"bug\", 0)` равно `1` -> `counts[\"bug\"] = 1 + 1` -> `{\"bug\": 2, \"fix\": 1}`.\n\n"
                "**А если группируем по типу:**\n"
                "`items = [{\"type\": \"A\", \"name\": \"x\"}, {\"type\": \"A\", \"name\": \"y\"}]`\n"
                "- Шаг 1 (`x`): ключа `\"A\"` нет -> создаём `groups[\"A\"] = []`, добавляем `\"x\"` -> `{\"A\": [\"x\"]}`.\n"
                "- Шаг 2 (`y`): ключ `\"A\"` уже есть -> просто делаем `.append(\"y\")` -> `{\"A\": [\"x\", \"y\"]}`.\n\n"
                "> **Частая ошибка:** забыть создать пустой список и сразу написать `groups[key].append(val)` — это приведёт к `KeyError` на первом элементе."
            ),
            "official_docs": {
                "title": "Python Docs — dict.setdefault() & Dictionary Views",
                "url": "https://docs.python.org/3/library/stdtypes.html#dict.setdefault",
                "signature": "d.setdefault(key, default=None)",
                "ru_explanation": (
                    "Если `key` уже есть в словаре, `setdefault` возвращает его значение. "
                    "Если ключа нет — записывает `key: default` и возвращает `default`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M2-02",
                "title": "Паттерны dict: Counting, Grouping, Inverting",
                "what_to_draw": (
                    "Нарисуй 3 мини-шаблона рядом:\n"
                    "(1) Счётчик: `counts[k] = counts.get(k, 0) + 1`\n"
                    "(2) Группировка: `groups.setdefault(k, []).append(v)`\n"
                    "(3) Инверсия: `{v: k for k, v in d.items()}`"
                ),
                "why_it_matters": (
                    "90% задач на обработку логов, аналитику событий и подготовку данных для ML/RAG сводятся к подсчёту и группировке по ключу."
                ),
            },
            "interview_trap": {
                "question": "Что произойдёт при инверсии словаря `{v: k for k, v in d.items()}`, если у разных ключей были одинаковые значения?",
                "ideal_answer": (
                    "Ключи в словаре уникальны, поэтому при совпадении значений более поздний ключ перезапишет предыдущий и часть данных потеряется. "
                    "Если значения не уникальны, вместо простого `{v: k}` нужно делать группировку `dict[val, list[key]]`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` три функции:\n\n"
                "1. **`count_tags(tags: list[str]) -> dict[str, int]`**\n"
                "   - Нормализует каждый тег: убирает крайние пробелы (`.strip()`) и приводит к нижнему регистру (`.lower()`).\n"
                "   - Пустые строки после очистки пропускает.\n"
                "   - Возвращает словарь `{тег: количество}`.\n\n"
                "2. **`group_users_by_role(records: list[dict[str, str]]) -> dict[str, list[str]]`**\n"
                "   - Принимает список словарей вида `{\"name\": \"Alice\", \"role\": \"admin\"}`.\n"
                "   - Группирует имена (`\"name\"`) по ключу `\"role\"`, сохраняя исходный порядок имён.\n\n"
                "3. **`invert_unique_mapping(mapping: dict[str, str]) -> dict[str, str]`**\n"
                "   - Возвращает новый словарь, где ключи и значения поменяны местами.\n\n"
                "#### Примеры:\n"
                "- `count_tags([\"Python\", \" python \", \"\", \"AI\"])` -> `{\"python\": 2, \"ai\": 1}`\n"
                "- `group_users_by_role([{\"name\": \"Alice\", \"role\": \"admin\"}, {\"name\": \"Bob\", \"role\": \"user\"}, {\"name\": \"Eva\", \"role\": \"admin\"}])` -> `{\"admin\": [\"Alice\", \"Eva\"], \"user\": [\"Bob\"]}`\n"
                "- `invert_unique_mapping({\"ru\": \"Russian\", \"en\": \"English\"})` -> `{\"Russian\": \"ru\", \"English\": \"en\"}`"
            ),
            "starter_code": '''def count_tags(tags: list[str]) -> dict[str, int]:
    # Шаг 1: создай пустой словарь counts: dict[str, int] = {}
    # Шаг 2: перебери tags, очисти каждый тег (.strip().lower()) и пропусти пустой
    # Шаг 3: увеличь счётчик через counts[clean] = counts.get(clean, 0) + 1
    raise NotImplementedError


def group_users_by_role(records: list[dict[str, str]]) -> dict[str, list[str]]:
    # Шаг 1: создай пустой словарь groups: dict[str, list[str]] = {}
    # Шаг 2: для каждой записи достань role и name, и добавь name в список groups[role]
    raise NotImplementedError


def invert_unique_mapping(mapping: dict[str, str]) -> dict[str, str]:
    # Шаг 1: создай новый словарь, поменяв ключи и значения местами
    raise NotImplementedError
''',
            "reference_solution": '''def count_tags(tags: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for raw_tag in tags:
        clean = raw_tag.strip().lower()
        if not clean:
            continue
        counts[clean] = counts.get(clean, 0) + 1
    return counts


def group_users_by_role(records: list[dict[str, str]]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for record in records:
        role = record["role"]
        name = record["name"]
        groups.setdefault(role, []).append(name)
    return groups


def invert_unique_mapping(mapping: dict[str, str]) -> dict[str, str]:
    return {value: key for key, value in mapping.items()}
''',
            "test_code": '''from solution import count_tags, group_users_by_role, invert_unique_mapping


def test_count_tags():
    assert count_tags(["Python", " python ", "", "  ", "AI", "ai"]) == {"python": 2, "ai": 2}
    assert count_tags([]) == {}


def test_group_users_by_role():
    records = [
        {"name": "Alice", "role": "admin"},
        {"name": "Bob", "role": "user"},
        {"name": "Eva", "role": "admin"},
    ]
    assert group_users_by_role(records) == {"admin": ["Alice", "Eva"], "user": ["Bob"]}
    assert group_users_by_role([]) == {}


def test_invert_unique_mapping():
    original = {"ru": "Russian", "en": "English"}
    inverted = invert_unique_mapping(original)
    assert inverted == {"Russian": "ru", "English": "en"}
    assert original == {"ru": "Russian", "en": "English"}
    assert invert_unique_mapping({}) == {}
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Очистка тегов и подсчёт",
                    "content": "В `count_tags` сделай `clean = raw_tag.strip().lower()`. Если `not clean`, пропусти через `continue`. Затем обнови счётчик: `counts[clean] = counts.get(clean, 0) + 1`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Группировка через setdefault или if",
                    "content": "В `group_users_by_role` можно написать `groups.setdefault(record['role'], []).append(record['name'])` — это создаст пустой список только при первом появлении роли.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Инверсия словаря",
                    "content": "В `invert_unique_mapping` верни `{value: key for key, value in mapping.items()}`.",
                },
            ],
        },
        {
            "id": "m2-l3-sets-tuples-unpacking",
            "order": 3,
            "title": "Кортежи tuple, распаковка и множества set",
            "lesson_type": "python",
            "xp": 90,
            "estimated_minutes": 14,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Кортеж (`tuple`) — защищённая пара или запись\n\n"
                "Кортеж `(a, b)` похож на список, но его **нельзя изменить** после создания (нельзя сделать `.append()`). "
                "Именно через кортежи функции в Python обычно возвращают сразу несколько значений.\n\n"
                "- **Распаковка (unpacking)**: `host, port = (\"localhost\", 8000)`.\n"
                "- **Обмен значений (swap)** без временной переменной: `a, b = b, a`.\n\n"
                "### Множество (`set`) — мешок только уникальных элементов\n\n"
                "Множество `{\"py\", \"ai\"}` автоматически удаляет дубликаты и проверяет `\"py\" in tags` мгновенно за **`O(1)`** "
                "(за одно вычисление адреса, даже если внутри миллион элементов, тогда как список проверяется перебором за `O(N)`).\n\n"
                "#### Операции над множествами:\n"
                "- `a & b` — **пересечение** (есть и в `a`, и в `b`).\n"
                "- `a | b` — **объединение** (все уникальные элементы из обоих множеств).\n"
                "- `a - b` — **разность** (есть в `a`, но нет в `b`).\n\n"
                "> Важно: множество **не хранит порядок** элементов. Если нужен предсказуемый порядок для вывода или тестов, оберни результат в `sorted(...)`!"
            ),
            "worked_example_markdown": (
                "### Пример: сравнение навыков кандидата и вакансии\n\n"
                "**Входные данные:**\n"
                "```python\n"
                "candidate = [\"python\", \"git\", \"python\"]\n"
                "vacancy = [\"python\", \"sql\", \"docker\"]\n"
                "```\n\n"
                "**Разбор по шагам:**\n"
                "1. Переводим списки в множества:\n"
                "   - `c_set = set(candidate)` -> `{\"python\", \"git\"}` (дубль `\"python\"` исчез).\n"
                "   - `v_set = set(vacancy)` -> `{\"python\", \"sql\", \"docker\"}`.\n"
                "2. Ищем совпадения (пересечение): `c_set & v_set` -> `{\"python\"}`.\n"
                "3. Ищем, чего не хватает кандидату (разность): `v_set - c_set` -> `{\"sql\", \"docker\"}`.\n"
                "4. Сортируем для аккуратного возврата кортежем:\n"
                "   `return (sorted(c_set & v_set), sorted(v_set - c_set))` -> `([\"python\"], [\"docker\", \"sql\"])`.\n\n"
                "> **Частая ошибка:** писать `{}` для создания пустого множества. В Python `{}` — это **пустой словарь**! "
                "Пустое множество создаётся только через `set()`."
            ),
            "official_docs": {
                "title": "Python Docs — Tuples & Set Types",
                "url": "https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset",
                "signature": "a, b = pair | set(items) | s1 & s2 | s1 - s2 | s1 | s2",
                "ru_explanation": (
                    "`set` хранит только уникальные хэшируемые элементы и поддерживает математические операции "
                    "пересечения (`&`), объединения (`|`) и разности (`-`)."
                ),
            },
            "notebook_prompt": {
                "note_number": "M2-03",
                "title": "Tuple Unpacking и диаграммы Венна для Set",
                "what_to_draw": (
                    "Нарисуй два пересекающихся круга A и B: заштрихуй центр (`A & B`), левый полумесяц (`A - B`), "
                    "оба круга (`A | B`). Рядом запиши памятку: `{}` = dict, `set()` = пустое множество."
                ),
                "why_it_matters": (
                    "Сравнение прав доступа, поиск общих тегов документов и быстрая фильтрация стоп-слов за O(1) "
                    "делаются через `set` за пару строк кода."
                ),
            },
            "interview_trap": {
                "question": "Почему проверка `x in my_set` работает намного быстрее `x in my_list` на больших данных? И как создать пустое множество?",
                "ideal_answer": (
                    "`set` устроен как хэш-таблица, поэтому поиск элемента занимает в среднем `O(1)` вне зависимости от размера множества, "
                    "а в `list` приходится проверять элементы по очереди за `O(N)`. Пустое множество создаётся только через `set()`, потому что `{}` создаёт пустой `dict`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` три функции:\n\n"
                "1. **`swap_pair(pair: tuple[str, str]) -> tuple[str, str]`**\n"
                "   - Распаковывает кортеж из двух строк и возвращает новый кортеж в обратном порядке.\n\n"
                "2. **`split_min_max(numbers: list[int]) -> tuple[int, int]`**\n"
                "   - Если список `numbers` пустой, выбрасывает `ValueError(\"numbers must not be empty\")`.\n"
                "   - Иначе возвращает кортеж `(минимум, максимум)`.\n\n"
                "3. **`compare_tags(current_tags: list[str], target_tags: list[str]) -> tuple[list[str], list[str]]`**\n"
                "   - С помощью `set` находит:\n"
                "     - `common`: отсортированный список тегов, которые есть в **обоих** списках;\n"
                "     - `missing`: отсортированный список тегов из `target_tags`, которых **нет** в `current_tags`.\n"
                "   - Возвращает кортеж `(common, missing)`.\n\n"
                "#### Примеры:\n"
                "- `swap_pair((\"alice\", \"bob\"))` -> `(\"bob\", \"alice\")`\n"
                "- `split_min_max([7, 2, 9, 4])` -> `(2, 9)`\n"
                "- `compare_tags([\"py\", \"git\", \"py\"], [\"py\", \"sql\", \"docker\"])` -> `([\"py\"], [\"docker\", \"sql\"])`"
            ),
            "starter_code": '''def swap_pair(pair: tuple[str, str]) -> tuple[str, str]:
    # Шаг 1: распакуй pair в две переменные first, second = pair
    # Шаг 2: верни кортеж (second, first)
    raise NotImplementedError


def split_min_max(numbers: list[int]) -> tuple[int, int]:
    # Шаг 1: проверь, что numbers не пустой (иначе raise ValueError("numbers must not be empty"))
    # Шаг 2: верни (min(numbers), max(numbers))
    raise NotImplementedError


def compare_tags(current_tags: list[str], target_tags: list[str]) -> tuple[list[str], list[str]]:
    # Шаг 1: преврати оба списка в множества set(...)
    # Шаг 2: найди пересечение (&) и разность (target_set - current_set)
    # Шаг 3: отсортируй оба результата через sorted(...) и верни кортеж (common, missing)
    raise NotImplementedError
''',
            "reference_solution": '''def swap_pair(pair: tuple[str, str]) -> tuple[str, str]:
    first, second = pair
    return (second, first)


def split_min_max(numbers: list[int]) -> tuple[int, int]:
    if not numbers:
        raise ValueError("numbers must not be empty")
    return (min(numbers), max(numbers))


def compare_tags(current_tags: list[str], target_tags: list[str]) -> tuple[list[str], list[str]]:
    current_set = set(current_tags)
    target_set = set(target_tags)
    common = sorted(current_set & target_set)
    missing = sorted(target_set - current_set)
    return (common, missing)
''',
            "test_code": '''import pytest
from solution import compare_tags, split_min_max, swap_pair


def test_swap_pair():
    assert swap_pair(("alice", "bob")) == ("bob", "alice")
    assert swap_pair(("x", "x")) == ("x", "x")


def test_split_min_max():
    lo, hi = split_min_max([7, 2, 9, 4])
    assert (lo, hi) == (2, 9)
    assert split_min_max([5]) == (5, 5)

    with pytest.raises(ValueError):
        split_min_max([])


def test_compare_tags():
    common, missing = compare_tags(["py", "git", "py"], ["py", "sql", "docker"])
    assert common == ["py"]
    assert missing == ["docker", "sql"]
    assert compare_tags([], ["a", "b"]) == ([], ["a", "b"])
    assert compare_tags(["a"], []) == ([], [])
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Распаковка кортежа и проверка пустого списка",
                    "content": "В `swap_pair` сделай `first, second = pair` и верни `(second, first)`. В `split_min_max` проверь `if not numbers: raise ValueError(...)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Операции & и - над множествами",
                    "content": "Создай `current_set = set(current_tags)` и `target_set = set(target_tags)`. Общие теги — `current_set & target_set`, недостающие — `target_set - current_set`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Сортировка результата",
                    "content": "Оберни оба множества в `sorted(...)`, чтобы получить детерминированные списки: `return (sorted(current_set & target_set), sorted(target_set - current_set))`.",
                },
            ],
        },
        {
            "id": "m2-l4-try-except-validation",
            "order": 4,
            "title": "Обработка ошибок: try / except / else и raise ValueError",
            "lesson_type": "python",
            "xp": 95,
            "estimated_minutes": 15,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Почему программа не должна падать от одной плохой строки\n\n"
                "Представь, что ты загружаешь 1000 строк от пользователя. Если в 15-й строке вместо числа написано `\"abc\"`, "
                "`int(\"abc\")` выбросит исключение `ValueError`, и весь скрипт остановится.\n\n"
                "Конструкция **`try / except`** позволяет поймать ожидаемую ошибку и спокойно обработать её:\n"
                "```python\n"
                "try:\n"
                "    num = int(raw)\n"
                "except (ValueError, TypeError) as exc:\n"
                "    errors.append(str(raw))\n"
                "else:\n"
                "    valid.append(num)\n"
                "finally:\n"
                "    # выполнится ВСЕГДА: была ошибка или нет\n"
                "    pass\n"
                "```\n\n"
                "#### 3 главных правила хорошей обработки ошибок:\n"
                "1. **Лови только конкретные ошибки** (`ValueError`, `TypeError`, `KeyError`), а не голый `except:` — иначе спрячешь опечатки в коде.\n"
                "2. **Блок `else:`** выполняется только тогда, когда в `try` не было исключений.\n"
                "3. **Явный `raise ValueError(\"...\")`**: если функция получила бессмысленные данные (например, порт `-5` или `99999`), лучше сразу честно сообщить об этом через `raise`."
            ),
            "worked_example_markdown": (
                "### Пример: разбор списка цен и трассировка веток try/except/else\n\n"
                "**Код:**\n"
                "```python\n"
                "for item in [\"100\", \"free\", None]:\n"
                "    try:\n"
                "        price = int(item)\n"
                "    except (ValueError, TypeError):\n"
                "        bad.append(str(item))\n"
                "    else:\n"
                "        good.append(price)\n"
                "```\n\n"
                "**Что происходит на каждом шаге:**\n"
                "1. `item = \"100\"`: `int(\"100\")` -> `100` (успех!) -> `except` пропускается, срабатывает `else` -> `good = [100]`.\n"
                "2. `item = \"free\"`: `int(\"free\")` выбрасывает **`ValueError`** -> попадаем в `except` -> `bad = [\"free\"]` (`else` не запускается).\n"
                "3. `item = None`: `int(None)` выбрасывает **`TypeError`** -> попадаем в `except` -> `bad = [\"free\", \"None\"]`.\n\n"
                "> **Частая ошибка:** писать `except Exception:` на весь большой блок кода, из-за чего не видно, какая именно строка упала и почему."
            ),
            "official_docs": {
                "title": "Python Tutorial — Errors and Exceptions (try/except/else/raise)",
                "url": "https://docs.python.org/3/tutorial/errors.html#handling-exceptions",
                "signature": "try: ... except (ValueError, TypeError) as exc: ... else: ... finally: ...",
                "ru_explanation": (
                    "Блок `except` перехватывает указанные типы исключений; блок `else` выполняется только при отсутствии исключений в `try`; "
                    "оператор `raise` принудительно генерирует исключение."
                ),
            },
            "notebook_prompt": {
                "note_number": "M2-04",
                "title": "Поток управления try / except / else / finally",
                "what_to_draw": (
                    "Нарисуй блок-схему с двумя путями из `try`: если ошибка совпала с `except` -> ветка обработки -> `finally`; "
                    "если ошибок не было -> ветка `else` -> `finally`."
                ),
                "why_it_matters": (
                    "Валидация входных данных и перехват конкретных исключений отличают надёжный сервис от учебного скрипта, который падает при первом неверном вводе."
                ),
            },
            "interview_trap": {
                "question": "Почему в Python плохо писать голый `except:` (или `except Exception: pass`), и зачем вообще нужен блок `else` после `try/except`?",
                "ideal_answer": (
                    "Голый `except:` перехватывает даже `KeyboardInterrupt` и скрывает реальные баги (например, `NameError` из-за опечатки). "
                    "Блок `else:` отделяет код, который должен выполниться только при успехе `try`, и не даёт случайно поймать исключения из последующего кода."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` две функции безопасного разбора и валидации:\n\n"
                "1. **`safe_parse_ints(raw_items: list[object]) -> tuple[list[int], list[str]]`**\n"
                "   - Пробует преобразовать каждый элемент в целое число `int`.\n"
                "   - Если элемент — строка, предварительно убирает пробелы (`.strip()`).\n"
                "   - Логические значения (`bool`, например `True`/`False`) числами **не считаются** и должны попадать в ошибки!\n"
                "   - Возвращает кортеж `(valid_ints, bad_items)`, где `bad_items` — строковые представления `str(item)` тех элементов, которые не удалось преобразовать.\n\n"
                "2. **`require_positive_port(raw_port: str | int) -> int`**\n"
                "   - Преобразует `raw_port` в `int` (игнорируя `bool`). Если преобразование невозможно — выбрасывает `ValueError(\"Port must be an integer\")`.\n"
                "   - Проверяет диапазон `1 <= port <= 65535`; если порт вне диапазона — выбрасывает `ValueError(\"Port must be between 1 and 65535\")`.\n"
                "   - Возвращает корректный порт типа `int`.\n\n"
                "#### Примеры:\n"
                "- `safe_parse_ints([\" 10 \", \"oops\", \"25\", None, \"-3\"])` -> `([10, 25, -3], [\"oops\", \"None\"])`\n"
                "- `require_positive_port(\"8000\")` -> `8000`\n"
                "- `require_positive_port(0)` -> `ValueError`"
            ),
            "starter_code": '''def safe_parse_ints(raw_items: list[object]) -> tuple[list[int], list[str]]:
    # Шаг 1: создай два списка valid: list[int] = [] и errors: list[str] = []
    # Шаг 2: в цикле проверь, что item не bool (isinstance(item, bool)),
    #        очисти строку через .strip() если isinstance(item, str)
    # Шаг 3: в блоке try: ... except (ValueError, TypeError): ... else: ... разложи числа и ошибки
    raise NotImplementedError


def require_positive_port(raw_port: str | int) -> int:
    # Шаг 1: проверь, что raw_port не bool, и преобразуй в int внутри try/except (ValueError, TypeError)
    # Шаг 2: проверь диапазон 1 <= port <= 65535; если вне диапазона — raise ValueError(...)
    # Шаг 3: верни port
    raise NotImplementedError
''',
            "reference_solution": '''def safe_parse_ints(raw_items: list[object]) -> tuple[list[int], list[str]]:
    valid: list[int] = []
    errors: list[str] = []
    for item in raw_items:
        try:
            if isinstance(item, bool):
                raise ValueError("bool is not a valid integer input")
            prepared = item.strip() if isinstance(item, str) else item
            parsed = int(prepared)
        except (ValueError, TypeError):
            errors.append(str(item))
        else:
            valid.append(parsed)
    return (valid, errors)


def require_positive_port(raw_port: str | int) -> int:
    if isinstance(raw_port, bool):
        raise ValueError("Port must be an integer")
    try:
        prepared = raw_port.strip() if isinstance(raw_port, str) else raw_port
        port = int(prepared)
    except (ValueError, TypeError) as exc:
        raise ValueError("Port must be an integer") from exc

    if not (1 <= port <= 65535):
        raise ValueError("Port must be between 1 and 65535")
    return port
''',
            "test_code": '''import pytest
from solution import require_positive_port, safe_parse_ints


def test_safe_parse_ints():
    valid, errors = safe_parse_ints([" 10 ", "oops", "25", None, "-3", True, "4.5"])
    assert valid == [10, 25, -3]
    assert errors == ["oops", "None", "True", "4.5"]
    assert safe_parse_ints([]) == ([], [])


def test_require_positive_port_valid():
    assert require_positive_port("8000") == 8000
    assert require_positive_port("  443 ") == 443
    assert require_positive_port(1) == 1
    assert require_positive_port(65535) == 65535


def test_require_positive_port_invalid():
    for bad in [0, -1, 65536, "abc", "", None, True]:
        with pytest.raises(ValueError):
            require_positive_port(bad)  # type: ignore[arg-type]
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Как не принять True за число 1",
                    "content": "В Python `bool` — подкласс `int`, поэтому `int(True)` даёт `1`. Добавь проверку `if isinstance(item, bool): raise ValueError(...)` перед вызовом `int(...)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Использование try / except / else",
                    "content": "Если `isinstance(item, str)`, сделай `item.strip()`, затем `parsed = int(prepared)`. В `except (ValueError, TypeError):` добавь `str(item)` в `errors`, а в `else:` добавь `parsed` в `valid`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Валидация порта",
                    "content": "После успешного преобразования в `int` проверь `if not (1 <= port <= 65535): raise ValueError(\"Port must be between 1 and 65535\")`.",
                },
            ],
        },
        {
            "id": "m2-l5-fstrings-and-parsing",
            "order": 5,
            "title": "f-строки для вывода и парсинг структурированных записей",
            "lesson_type": "python",
            "xp": 95,
            "estimated_minutes": 15,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Красивое форматирование через f-строки\n\n"
                "Внутри f-строки после двоеточия `:` можно задавать точный формат вывода:\n"
                "- `{price:.2f}` — ровно 2 знака после запятой (`7.5` -> `7.50`).\n"
                "- `{name:<12}` — выравнивание по левому краю в поле шириной 12 символов (добавит пробелы справа).\n"
                "- `{qty:>2}` — выравнивание по правому краю в поле шириной 2 символа (`2` -> `\" 2\"`).\n\n"
                "### Парсинг строк вида `\"key:val|key2:val2\"`\n\n"
                "Логи и конфигурации часто приходят одной строкой с разделителями (`|` и `:`). "
                "Чтобы превратить такую строку в удобный словарь `dict`, действуем по шагам:\n"
                "1. Разбиваем по внешнему разделителю: `line.split(\"|\")`.\n"
                "2. Пропускаем пустые фрагменты после `.strip()`.\n"
                "3. Проверяем, что есть `\":\"`, и делаем **`part.split(\":\", 1)`** (`maxsplit=1` гарантирует, что двоеточие внутри самого значения не сломает разбор!).\n"
                "4. Пытаемся превратить значение в `int` через `try / except ValueError`, иначе оставляем `str`."
            ),
            "worked_example_markdown": (
                "### Пример: разбор записи `\"host:localhost|port:8000|\"`\n\n"
                "**Разбор по шагам:**\n"
                "1. `\"host:localhost|port:8000|\".split(\"|\")` даёт список из 3 кусков: `[\"host:localhost\", \"port:8000\", \"\"]`.\n"
                "2. Кусок 1: `\"host:localhost\".split(\":\", 1)` -> `key = \"host\"`, `val = \"localhost\"`. "
                "`int(\"localhost\")` падает с `ValueError` -> оставляем строкой `\"localhost\"`.\n"
                "3. Кусок 2: `\"port:8000\".split(\":\", 1)` -> `key = \"port\"`, `val = \"8000\"`. "
                "`int(\"8000\")` успешно даёт число `8000`.\n"
                "4. Кусок 3: `\"\"` после `.strip()` пустой -> пропускаем.\n"
                "5. Результат: `{\"host\": \"localhost\", \"port\": 8000}`.\n\n"
                "> **Частая ошибка:** написать `part.split(\":\")` без `, 1`. Если значение будет `"
                "`\"url:https://site.com\"`, обычный `split(\":\")` вернёт 3 элемента вместо 2 и упадёт при распаковке!"
            ),
            "official_docs": {
                "title": "Python Docs — Format Specification Mini-Language & str.split()",
                "url": "https://docs.python.org/3/library/string.html#format-specification-mini-language",
                "signature": "f\"{name:<12} x{qty:>2} = {total:.2f}\" | part.split(\":\", 1)",
                "ru_explanation": (
                    "Мини-язык форматирования внутри `{...:spec}` задаёт ширину поля (`<`, `>`), "
                    "а `str.split(sep, maxsplit=1)` гарантирует разбиение строки максимум на две части."
                ),
            },
            "notebook_prompt": {
                "note_number": "M2-05",
                "title": "f-string спецификаторы и split(':', 1)",
                "what_to_draw": (
                    "Выпиши мини-шпаргалку по f-строкам (`{x:.2f}`, `{s:<10}`, `{n:>3}`) и схему разбора "
                    "`\"a:1|b:two\" -> split('|') -> split(':', 1) -> try int()`."
                ),
                "why_it_matters": (
                    "Чёткие отчёты в консоли/логах и аккуратный парсинг текстовых протоколов без регулярных выражений "
                    "экономят часы отладки."
                ),
            },
            "interview_trap": {
                "question": "Зачем при парсинге пары `key:value` указывать `part.split(':', 1)` с единицей, а не просто `part.split(':')`?",
                "ideal_answer": (
                    "Значение само может содержать двоеточие — например время `12:30` или URL `https://example.com`. "
                    "Аргумент `maxsplit=1` разбивает строку только по первому двоеточию и не вызывает `ValueError: too many values to unpack`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` две функции:\n\n"
                "1. **`format_receipt_line(name: str, qty: int, unit_price: float) -> str`**\n"
                "   - Убирает лишние пробелы у `name` (`.strip()`), вычисляет `total = qty * unit_price`.\n"
                "   - Возвращает строку строго в формате: `f\"{clean_name:<12} x{qty:>2} = {total:.2f} USD\"`.\n\n"
                "2. **`parse_kv_record(line: str) -> dict[str, str | int]`**\n"
                "   - Разбирает строку с разделителем `|` на пары `ключ:значение`.\n"
                "   - Пустые сегменты (например, из-за висящего `|`) пропускаются.\n"
                "   - Если в непустом сегменте нет `:` или после `.strip()` ключ пустой -> выбрасывает `ValueError`.\n"
                "   - Значение преобразуется в `int`, если `int(val)` срабатывает без `ValueError`, иначе сохраняется как очищенная строка `str`.\n\n"
                "#### Примеры:\n"
                "- `format_receipt_line(\"Coffee\", 2, 3.5)` -> `\"Coffee       x 2 = 7.00 USD\"`\n"
                "- `format_receipt_line(\" Tea \", 10, 1.25)` -> `\"Tea          x10 = 12.50 USD\"`\n"
                "- `parse_kv_record(\"user:alice|role:admin|score:42\")` -> `{\"user\": \"alice\", \"role\": \"admin\", \"score\": 42}`\n"
                "- `parse_kv_record(\" user: bob | delta: -3 | url:https://a.io \")` -> `{\"user\": \"bob\", \"delta\": -3, \"url\": \"https://a.io\"}`"
            ),
            "starter_code": '''def format_receipt_line(name: str, qty: int, unit_price: float) -> str:
    # Шаг 1: очисти name через .strip() и посчитай total = qty * unit_price
    # Шаг 2: верни f-строку формата f"{clean_name:<12} x{qty:>2} = {total:.2f} USD"
    raise NotImplementedError


def parse_kv_record(line: str) -> dict[str, str | int]:
    # Шаг 1: создай пустой словарь result: dict[str, str | int] = {}
    # Шаг 2: разбей line по "|" и пропусти пустые после .strip() куски
    # Шаг 3: проверь наличие ":", разбей по первому ":" через split(":", 1) и очисти key, val
    # Шаг 4: если key пустой — raise ValueError; попробуй int(val), иначе оставь строку
    raise NotImplementedError
''',
            "reference_solution": '''def format_receipt_line(name: str, qty: int, unit_price: float) -> str:
    clean_name = name.strip()
    total = qty * unit_price
    return f"{clean_name:<12} x{qty:>2} = {total:.2f} USD"


def parse_kv_record(line: str) -> dict[str, str | int]:
    result: dict[str, str | int] = {}
    for raw_part in line.split("|"):
        part = raw_part.strip()
        if not part:
            continue
        if ":" not in part:
            raise ValueError(f"Invalid segment without ':': {part}")
        raw_key, raw_val = part.split(":", 1)
        key = raw_key.strip()
        val = raw_val.strip()
        if not key:
            raise ValueError("Key must not be empty")
        try:
            result[key] = int(val)
        except ValueError:
            result[key] = val
    return result
''',
            "test_code": '''import pytest
from solution import format_receipt_line, parse_kv_record


def test_format_receipt_line():
    assert format_receipt_line("Coffee", 2, 3.5) == "Coffee       x 2 = 7.00 USD"
    assert format_receipt_line(" Tea ", 10, 1.25) == "Tea          x10 = 12.50 USD"


def test_parse_kv_record_valid():
    assert parse_kv_record("user:alice|role:admin|score:42") == {
        "user": "alice",
        "role": "admin",
        "score": 42,
    }
    assert parse_kv_record(" user: bob | delta: -3 | url:https://a.io | ") == {
        "user": "bob",
        "delta": -3,
        "url": "https://a.io",
    }
    assert parse_kv_record("   ") == {}


def test_parse_kv_record_invalid():
    with pytest.raises(ValueError):
        parse_kv_record("user:alice|broken_segment")
    with pytest.raises(ValueError):
        parse_kv_record(":no_key")
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Выравнивание и точность в f-строке",
                    "content": "Используй спецификаторы `<12` (слева в 12 символах), `>2` (справа в 2 символах) и `.2f` (2 знака после точки): `f\"{clean_name:<12} x{qty:>2} = {total:.2f} USD\"`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Разбор сегментов через split(':', 1)",
                    "content": "После `line.split(\"|\")` очисти каждый фрагмент `part = raw_part.strip()`. Если `not part`, пропусти; если `\":\" not in part`, выброси `ValueError`; иначе сделай `raw_key, raw_val = part.split(\":\", 1)`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Преобразование числа с try/except",
                    "content": "Попробуй `result[key] = int(val)` в `try:`, а в `except ValueError:` запиши `result[key] = val`.",
                },
            ],
        },
        {
            "id": "m2-l6-pathlib-files-json",
            "order": 6,
            "title": "Файлы без боли: pathlib.Path и формат JSON",
            "lesson_type": "python",
            "xp": 100,
            "estimated_minutes": 16,
            "difficulty": "beginner",
            "theory_markdown": (
                "### `pathlib.Path` вместо склейки строк через `+ \"/\"`\n\n"
                "Раньше пути к файлам собирали строками (`folder + \"/\" + name`), что ломалось на Windows (`\\`) или лишних слэшах. "
                "Современный стандарт в Python — **`pathlib.Path`**:\n"
                "- `path = base_dir / \"reports\" / \"daily.json\"` — оператор `/` сам собирает путь под любую ОС.\n"
                "- `path.parent.mkdir(parents=True, exist_ok=True)` — создаёт все недостающие папки до записи файла.\n"
                "- `path.exists()` — проверяет, существует ли файл.\n"
                "- `path.write_text(text, encoding=\"utf-8\")` и `path.read_text(encoding=\"utf-8\")` — читают и пишут текст целиком, не забывая закрыть файл и указать кодировку UTF-8.\n\n"
                "### JSON — общий язык между Python, диском и API\n\n"
                "**JSON** (текстовый формат обмена данными) выглядит почти как словари и списки Python:\n"
                "- `json.dumps(data, ensure_ascii=False, indent=2)` — превращает `dict`/`list` в красивую JSON-строку. "
                "Параметр **`ensure_ascii=False`** нужен, чтобы русские буквы сохранялись нормально, а не превращались в `\\u041f...`!\n"
                "- `json.loads(text)` — превращает JSON-строку обратно в Python-объект (при ошибке формата выбрасывает `json.JSONDecodeError`)."
            ),
            "worked_example_markdown": (
                "### Пример: безопасное сохранение и чтение настроек\n\n"
                "**Сценарий:** сохраняем `{\"lang\": \"ru\", \"theme\": \"paper\"}` в `tmp / \"cfg\" / \"app.json\"`:\n"
                "1. `cfg_path = tmp / \"cfg\" / \"app.json\"` — папка `cfg` ещё не создана.\n"
                "2. `cfg_path.parent.mkdir(parents=True, exist_ok=True)` создаёт папку `cfg` (и не падает, если она уже есть).\n"
                "3. `payload = json.dumps(data, ensure_ascii=False, indent=2)` делает читаемую строку.\n"
                "4. `cfg_path.write_text(payload, encoding=\"utf-8\")` записывает файл.\n"
                "5. При чтении проверяем `if not cfg_path.exists(): return {}`, а `json.loads(...)` оборачиваем в `try / except json.JSONDecodeError` на случай, если файл случайно повредили.\n\n"
                "> **Частая ошибка:** забыть `encoding=\"utf-8\"` или `ensure_ascii=False`. Тогда на некоторых системах кириллица ломается при чтении или превращается в нечитаемые коды `\\uXXXX`."
            ),
            "official_docs": {
                "title": "Python Docs — pathlib.Path & json",
                "url": "https://docs.python.org/3/library/pathlib.html",
                "signature": "Path.mkdir(parents=True, exist_ok=True) | json.dumps(..., ensure_ascii=False) | json.loads(s)",
                "ru_explanation": (
                    "`pathlib.Path` представляет пути как объекты с удобными методами чтения/записи текста, "
                    "а модуль `json` преобразует словари и списки в текст формата JSON и обратно."
                ),
            },
            "notebook_prompt": {
                "note_number": "M2-06",
                "title": "Pathlib + JSON цикл записи и безопасного чтения",
                "what_to_draw": (
                    "Нарисуй две стрелки между `Python dict` и `file.json`: "
                    "вниз через `parent.mkdir()` + `json.dumps(ensure_ascii=False)` + `write_text(utf-8)`; "
                    "вверх через `exists()?` -> `read_text(utf-8)` -> `try json.loads() except JSONDecodeError`."
                ),
                "why_it_matters": (
                    "Любой CLI-инструмент, кэш или локальное хранилище данных (в том числе в Boss M2) строится на связке `Path` + `json`."
                ),
            },
            "interview_trap": {
                "question": "Что случится, если вызвать `path.write_text(...)`, когда родительская директория ещё не существует? И зачем указывать `ensure_ascii=False`?",
                "ideal_answer": (
                    "Без предварительного `path.parent.mkdir(parents=True, exist_ok=True)` вызов `write_text` упадёт с `FileNotFoundError`. "
                    "`ensure_ascii=False` отключает экранирование не-ASCII символов вроде кириллицы в коды `\\uXXXX`, делая JSON-файл читаемым для человека (при условии кодировки `utf-8`)."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` две функции с использованием `pathlib.Path` и `json`:\n\n"
                "1. **`save_json_report(target_path: Path | str, data: dict[str, Any]) -> Path`**\n"
                "   - Приводит `target_path` к `Path(target_path)`.\n"
                "   - Создаёт все недостающие родительские папки (`mkdir(parents=True, exist_ok=True)`).\n"
                "   - Записывает `data` в UTF-8 JSON с `ensure_ascii=False` и `indent=2`, затем возвращает `Path`.\n\n"
                "2. **`load_json_or_default(target_path: Path | str, default: dict[str, Any] | None = None) -> dict[str, Any]`**\n"
                "   - Возвращает копию `default` (или `{}` если `default is None`), если:\n"
                "     - файл не существует (`not path.exists()`);\n"
                "     - содержимое файла — некорректный JSON (`json.JSONDecodeError`);\n"
                "     - распарсенный JSON не является словарём (`not isinstance(parsed, dict)`).\n"
                "   - Иначе возвращает прочитанный словарь.\n\n"
                "#### Примеры:\n"
                "- `save_json_report(tmp / \"sub\" / \"r.json\", {\"статус\": \"ок\"})` -> создаёт папку `sub` и пишет читаемую кириллицу.\n"
                "- `load_json_or_default(tmp / \"missing.json\", {\"count\": 0})` -> `{\"count\": 0}` (не мутируя переданный `default`)."
            ),
            "starter_code": '''import json
from pathlib import Path
from typing import Any


def save_json_report(target_path: Path | str, data: dict[str, Any]) -> Path:
    # Шаг 1: преобразуй target_path в объект Path(target_path)
    # Шаг 2: создай родительские папки (path.parent.mkdir(parents=True, exist_ok=True))
    # Шаг 3: сериализуй data через json.dumps(..., ensure_ascii=False, indent=2) и запиши в UTF-8
    # Шаг 4: верни path
    raise NotImplementedError


def load_json_or_default(
    target_path: Path | str,
    default: dict[str, Any] | None = None,
) -> dict[str, Any]:
    # Шаг 1: подготовь запасной словарь fallback = dict(default) if default is not None else {}
    # Шаг 2: проверь, что path = Path(target_path) существует (иначе верни fallback)
    # Шаг 3: прочитай UTF-8 текст и распарси json.loads(...) внутри try / except json.JSONDecodeError
    # Шаг 4: проверь isinstance(parsed, dict); если всё ок — верни parsed, иначе fallback
    raise NotImplementedError
''',
            "reference_solution": '''import json
from pathlib import Path
from typing import Any


def save_json_report(target_path: Path | str, data: dict[str, Any]) -> Path:
    path = Path(target_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    path.write_text(payload, encoding="utf-8")
    return path


def load_json_or_default(
    target_path: Path | str,
    default: dict[str, Any] | None = None,
) -> dict[str, Any]:
    fallback = dict(default) if default is not None else {}
    path = Path(target_path)
    if not path.exists():
        return fallback

    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return fallback

    if not isinstance(parsed, dict):
        return fallback
    return parsed
''',
            "test_code": '''from pathlib import Path
from solution import load_json_or_default, save_json_report


def test_save_and_load_json_with_nested_dirs_and_cyrillic(tmp_path: Path):
    report_path = tmp_path / "nested" / "logs" / "report.json"
    data = {"статус": "успех", "count": 3, "tags": ["py", "json"]}

    returned = save_json_report(report_path, data)
    assert isinstance(returned, Path)
    assert returned == report_path
    assert report_path.exists()

    raw = report_path.read_text(encoding="utf-8")
    assert "успех" in raw, "Кириллица должна сохраняться читаемо (ensure_ascii=False)"

    loaded = load_json_or_default(str(report_path))
    assert loaded == data


def test_load_json_missing_file_returns_copy_of_default(tmp_path: Path):
    default_cfg = {"retries": 3}
    loaded = load_json_or_default(tmp_path / "absent.json", default=default_cfg)
    assert loaded == {"retries": 3}
    assert loaded is not default_cfg
    assert load_json_or_default(tmp_path / "absent2.json") == {}


def test_load_json_handles_broken_and_non_dict_json(tmp_path: Path):
    broken = tmp_path / "broken.json"
    broken.write_text("{broken json", encoding="utf-8")
    assert load_json_or_default(broken, {"ok": False}) == {"ok": False}

    wrong_type = tmp_path / "list.json"
    wrong_type.write_text("[1, 2, 3]", encoding="utf-8")
    assert load_json_or_default(wrong_type, {"ok": False}) == {"ok": False}
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Создание папок и запись с кириллицей",
                    "content": "В `save_json_report` вызови `path.parent.mkdir(parents=True, exist_ok=True)`, затем `path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding=\"utf-8\")`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Не мутируй default и проверяй существование",
                    "content": "Заранее сделай `fallback = dict(default) if default is not None else {}`. Если `not path.exists()`, сразу верни `fallback`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Защита от битого JSON и не-словаря",
                    "content": "Оберни `json.loads(path.read_text(encoding=\"utf-8\"))` в `try ... except (OSError, json.JSONDecodeError): return fallback`, а после проверь `if not isinstance(parsed, dict): return fallback`.",
                },
            ],
        },
        {
            "id": "m2-l7-class-init-methods",
            "order": 7,
            "title": "Введение в ООП: class, __init__, self и методы",
            "lesson_type": "python",
            "xp": 105,
            "estimated_minutes": 16,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Зачем нужен `class`, если есть словари?\n\n"
                "Когда у нас есть банковский счёт, токен-бюджет или заметка, нужно хранить **данные** (баланс, владелец, история) "
                "рядом с **правилами их изменения** (нельзя уйти в минус, нельзя внести отрицательную сумму). "
                "Если разбросать всё по словарям и отдельным функциям, легко забыть проверку и сломать данные.\n\n"
                "#### Как устроен `class` в Python:\n"
                "- **Класс** (`class BankAccount:`) — это чертёж (шаблон). Вызов `acc = BankAccount(\"Алиса\", 100.0)` создаёт конкретный **экземпляр** по этому чертежу.\n"
                "- **`__init__(self, ...)`** — конструктор: запускается автоматически при создании нового объекта и записывает его стартовые поля (`self.owner = ...`).\n"
                "- **`self`** — ссылка на *конкретный* объект, у которого вызвали метод. Когда пишем `acc1.deposit(50)`, Python сам подставляет `acc1` первым аргументом в `self`!\n"
                "- **Методы** — функции внутри класса (`deposit`, `withdraw`), которые всегда принимают `self` первым параметром и работают именно с полями этого экземпляра."
            ),
            "worked_example_markdown": (
                "### Пример: простой счётчик шагов `StepCounter`\n\n"
                "```python\n"
                "class StepCounter:\n"
                "    def __init__(self, user: str) -> None:\n"
                "        self.user = user\n"
                "        self.steps = 0\n\n"
                "    def add(self, count: int) -> int:\n"
                "        if count <= 0:\n"
                "            raise ValueError(\"count must be positive\")\n"
                "        self.steps += count\n"
                "        return self.steps\n"
                "```\n\n"
                "**Разбор по шагам:**\n"
                "1. `c1 = StepCounter(\"Олег\")` -> `__init__` создаёт отдельный объект `c1` с `c1.user = \"Олег\"` и `c1.steps = 0`.\n"
                "2. `c2 = StepCounter(\"Лена\")` -> это *другой* объект со своим `c2.steps = 0`.\n"
                "3. `c1.add(500)` -> Python вызывает `StepCounter.add(c1, 500)`: увеличивается только `c1.steps` (`500`), а `c2.steps` остаётся `0`.\n\n"
                "> **Частая ошибка:** забыть `self` в списке параметров метода `def deposit(amount):` или забыть `self.` перед именем поля (`balance += amount` вместо `self.balance += amount`)."
            ),
            "official_docs": {
                "title": "Python Tutorial — Classes, __init__ and self",
                "url": "https://docs.python.org/3/tutorial/classes.html#class-objects",
                "signature": "class Name: def __init__(self, ...): self.attr = ...",
                "ru_explanation": (
                    "Метод `__init__` инициализирует состояние нового экземпляра класса, "
                    "а первый параметр `self` связывает метод с конкретным экземпляром, для которого он вызван."
                ),
            },
            "notebook_prompt": {
                "note_number": "M2-07",
                "title": "Чертёж (class) vs Экземпляры (self)",
                "what_to_draw": (
                    "Нарисуй сверху чертёж `class BankAccount` (__init__, deposit, withdraw), а снизу два независимых "
                    "прямоугольника-объекта `acc1` (owner='Alice', balance=150) и `acc2` (owner='Bob', balance=20), показав, что `self` указывает на свой объект."
                ),
                "why_it_matters": (
                    "На классах строятся все модели данных, клиенты к БД/API, агенты и инструменты — и понимание `self` полностью убирает «магию» ООП."
                ),
            },
            "interview_trap": {
                "question": "Что такое `self` в методе класса и что произойдёт, если объявить список `history = []` прямо в теле класса, а не внутри `__init__`?",
                "ideal_answer": (
                    "`self` — это ссылка на конкретный экземпляр класса, для которого вызван метод. "
                    "Если написать `history = []` на уровне класса (до `__init__`), этот список станет **общим для всех экземпляров** — "
                    "операции одного пользователя попадут в историю другого! Все изменяемые поля объекта нужно создавать внутри `__init__` как `self.history = []`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` класс **`BankAccount`** для безопасного управления балансом:\n\n"
                "1. **`__init__(self, owner: str, initial_balance: float = 0.0) -> None`**\n"
                "   - Очищает `owner` через `.strip()`; если имя пустое -> `raise ValueError(\"Owner must not be empty\")`.\n"
                "   - Если `initial_balance < 0` -> `raise ValueError(\"Initial balance cannot be negative\")`.\n"
                "   - Сохраняет `self.owner: str`, `self.balance: float = float(initial_balance)` и пустой список `self.history: list[str] = []`.\n\n"
                "2. **`deposit(self, amount: float) -> float`**\n"
                "   - Если `amount <= 0` -> `raise ValueError(\"Deposit amount must be positive\")`.\n"
                "   - Увеличивает `self.balance`, добавляет в `self.history` строку `f\"deposit:+{amount:.2f}\"` и возвращает новый `self.balance`.\n\n"
                "3. **`withdraw(self, amount: float) -> float`**\n"
                "   - Если `amount <= 0` -> `raise ValueError(\"Withdraw amount must be positive\")`.\n"
                "   - Если `amount > self.balance` -> `raise ValueError(\"Insufficient funds\")`.\n"
                "   - Уменьшает `self.balance`, добавляет в `self.history` строку `f\"withdraw:-{amount:.2f}\"` и возвращает новый `self.balance`.\n\n"
                "4. **`summary(self) -> str`**\n"
                "   - Возвращает строку `f\"{self.owner}: {self.balance:.2f} ({len(self.history)} ops)\"`.\n\n"
                "#### Пример:\n"
                "- `acc = BankAccount(\"Alice\", 100)` -> `acc.deposit(25)` вернёт `125.0`, `acc.withdraw(40)` вернёт `85.0`, "
                "`acc.summary()` -> `\"Alice: 85.00 (2 ops)\"`."
            ),
            "starter_code": '''class BankAccount:
    def __init__(self, owner: str, initial_balance: float = 0.0) -> None:
        # Шаг 1: очисти owner (.strip()) и проверь, что он не пустой (иначе ValueError)
        # Шаг 2: проверь initial_balance >= 0 (иначе ValueError)
        # Шаг 3: сохрани self.owner, self.balance = float(initial_balance), self.history: list[str] = []
        raise NotImplementedError

    def deposit(self, amount: float) -> float:
        # Шаг 1: проверь amount > 0 (иначе ValueError)
        # Шаг 2: увеличь self.balance, добавь запись f"deposit:+{amount:.2f}" в self.history и верни self.balance
        raise NotImplementedError

    def withdraw(self, amount: float) -> float:
        # Шаг 1: проверь amount > 0 и amount <= self.balance (иначе ValueError)
        # Шаг 2: уменьши self.balance, добавь запись f"withdraw:-{amount:.2f}" в self.history и верни self.balance
        raise NotImplementedError

    def summary(self) -> str:
        # Шаг 1: верни строку вида f"{self.owner}: {self.balance:.2f} ({len(self.history)} ops)"
        raise NotImplementedError
''',
            "reference_solution": '''class BankAccount:
    def __init__(self, owner: str, initial_balance: float = 0.0) -> None:
        clean_owner = owner.strip()
        if not clean_owner:
            raise ValueError("Owner must not be empty")
        if initial_balance < 0:
            raise ValueError("Initial balance cannot be negative")
        self.owner = clean_owner
        self.balance = float(initial_balance)
        self.history: list[str] = []

    def deposit(self, amount: float) -> float:
        if amount <= 0:
            raise ValueError("Deposit amount must be positive")
        self.balance += amount
        self.history.append(f"deposit:+{amount:.2f}")
        return self.balance

    def withdraw(self, amount: float) -> float:
        if amount <= 0:
            raise ValueError("Withdraw amount must be positive")
        if amount > self.balance:
            raise ValueError("Insufficient funds")
        self.balance -= amount
        self.history.append(f"withdraw:-{amount:.2f}")
        return self.balance

    def summary(self) -> str:
        return f"{self.owner}: {self.balance:.2f} ({len(self.history)} ops)"
''',
            "test_code": '''import pytest
from solution import BankAccount


def test_account_operations_and_summary():
    acc = BankAccount("  Alice ", 100)
    assert acc.owner == "Alice"
    assert acc.balance == pytest.approx(100.0)
    assert acc.history == []

    assert acc.deposit(25.5) == pytest.approx(125.5)
    assert acc.withdraw(40) == pytest.approx(85.5)
    assert acc.history == ["deposit:+25.50", "withdraw:-40.00"]
    assert acc.summary() == "Alice: 85.50 (2 ops)"


def test_separate_instances_have_independent_history():
    a = BankAccount("Alice", 50)
    b = BankAccount("Bob")
    a.deposit(10)
    assert len(a.history) == 1
    assert b.history == []
    assert b.balance == pytest.approx(0.0)


def test_account_validation_errors():
    with pytest.raises(ValueError):
        BankAccount("   ", 10)
    with pytest.raises(ValueError):
        BankAccount("Alice", -5)

    acc = BankAccount("Alice", 20)
    with pytest.raises(ValueError):
        acc.deposit(0)
    with pytest.raises(ValueError):
        acc.deposit(-10)
    with pytest.raises(ValueError):
        acc.withdraw(0)
    with pytest.raises(ValueError):
        acc.withdraw(50)
    assert acc.balance == pytest.approx(20.0)
    assert acc.history == []
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Инициализация в __init__",
                    "content": "Очисти `clean_owner = owner.strip()`, проверь `if not clean_owner:` и `if initial_balance < 0:`. Обязательно создай `self.history = []` внутри `__init__`, а не в теле класса.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Проверки в deposit и withdraw",
                    "content": "В обоих методах сначала проверь `if amount <= 0: raise ValueError(...)`. В `withdraw` дополнительно проверь `if amount > self.balance: raise ValueError(\"Insufficient funds\")`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Форматирование истории и summary",
                    "content": "Записывай в `self.history` строки `f\"deposit:+{amount:.2f}\"` и `f\"withdraw:-{amount:.2f}\"`, а в `summary()` верни `f\"{self.owner}: {self.balance:.2f} ({len(self.history)} ops)\"`.",
                },
            ],
        },
        {
            "id": "m2-l8-dataclasses-vs-dict",
            "order": 8,
            "title": "@dataclass против dict: типизированные модели и JSON",
            "lesson_type": "python",
            "xp": 105,
            "estimated_minutes": 16,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Почему `@dataclass` удобнее обычного `dict`?\n\n"
                "Когда ты передаёшь по программе словарь `{\"id\": 1, \"titel\": \"Опечатка\"}`, Python промолчит — "
                "и ошибка всплывёт только позже в виде `KeyError`. А писать вручную длинный `__init__` и `__repr__` для каждого класса скучно.\n\n"
                "Декоратор **`@dataclass`** из стандартного модуля `dataclasses` автоматически создаёт `__init__`, `__repr__` и `__eq__` по аннотациям полей:\n"
                "```python\n"
                "from dataclasses import dataclass, field, asdict\n\n"
                "@dataclass\n"
                "class TaskItem:\n"
                "    id: int\n"
                "    title: str\n"
                "    done: bool = False\n"
                "    tags: list[str] = field(default_factory=list)\n"
                "```\n\n"
                "#### Почему нельзя писать `tags: list[str] = []`?\n"
                "Если два объекта поделят один общий список по умолчанию, тег из первой задачи попадёт во вторую! "
                "`@dataclass` специально защищает тебя от этого бага: он выдаст ошибку при запуске и попросит написать **`field(default_factory=list)`**, "
                "чтобы для каждого экземпляра создавался **новый** пустой список (для словарей по умолчанию — `field(default_factory=dict)`).\n\n"
                "#### Конвертация в `dict` / JSON\n"
                "Функция `asdict(item)` превращает `dataclass` обратно в обычный словарь (и даже копирует вложенные списки!), "
                "готовый для `json.dumps(...)`."
            ),
            "worked_example_markdown": (
                "### Пример: модель `TagNote` и преобразование в словарь\n\n"
                "```python\n"
                "@dataclass\n"
                "class TagNote:\n"
                "    title: str\n"
                "    labels: list[str] = field(default_factory=list)\n\n"
                "n1 = TagNote(\"Купить хлеб\")\n"
                "n2 = TagNote(\"Позвонить\")\n"
                "n1.labels.append(\"дом\")\n"
                "```\n\n"
                "**Что происходит в памяти:**\n"
                "1. У `n1` вызывается `default_factory=list` -> создаётся список №1 (`[\"дом\"]`).\n"
                "2. У `n2` вызывается `default_factory=list` -> создаётся *другой* список №2 (`[]`).\n"
                "3. `data = asdict(n1)` -> возвращает новый словарь `{\"title\": \"Купить хлеб\", \"labels\": [\"дом\"]}` "
                "с независимой копией списка `labels`.\n\n"
                "> **Частая ошибка:** написать `labels: list[str] = []` внутри `@dataclass` — Python сразу остановит код с `ValueError: mutable default <class 'list'> for field labels is not allowed`."
            ),
            "official_docs": {
                "title": "Python Docs — dataclasses (field & asdict)",
                "url": "https://docs.python.org/3/library/dataclasses.html#dataclasses.field",
                "signature": "@dataclass | field(default_factory=list) | asdict(instance)",
                "ru_explanation": (
                    "Декоратор `@dataclass` генерирует `__init__`, `__repr__` и `__eq__`. "
                    "`field(default_factory=...)` гарантирует создание нового изменяемого контейнера для каждого экземпляра."
                ),
            },
            "notebook_prompt": {
                "note_number": "M2-08",
                "title": "@dataclass, default_factory и asdict",
                "what_to_draw": (
                    "Нарисуй таблицу сравнения `dict` vs `@dataclass`: у `dict` нет защиты от опечатки в ключе и нет методов; "
                    "у `@dataclass` есть строгие поля, `field(default_factory=list)` и мост в JSON через `asdict()`."
                ),
                "why_it_matters": (
                    "В следующем модуле (M3) ты перейдёшь к Pydantic v2 — он построен ровно на той же идее типизированных классов, только добавляет строгую runtime-валидацию."
                ),
            },
            "interview_trap": {
                "question": "Почему в `@dataclass` запрещено писать `tags: list[str] = []` и как исправить это правильно?",
                "ideal_answer": (
                    "Значение по умолчанию в определении класса вычисляется один раз и стало бы общим списком для всех создаваемых экземпляров. "
                    "`@dataclass` перехватывает эту ошибку и требует `tags: list[str] = field(default_factory=list)`, "
                    "чтобы при создании каждого объекта вызывалась фабрика `list()` и создавался свежий список."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` модель задачи **`TaskItem`** и две функции конвертации:\n\n"
                "1. **`@dataclass class TaskItem`**:\n"
                "   - Поля: `id: int`, `title: str`, `done: bool = False`, `tags: list[str] = field(default_factory=list)`.\n"
                "   - Метод `add_tag(self, tag: str) -> None`: очищает `tag` (`.strip().lower()`); "
                "если получилась непустая строка и её ещё нет в `self.tags`, добавляет в конец `self.tags`.\n\n"
                "2. **`task_to_dict(task: TaskItem) -> dict[str, Any]`**\n"
                "   - Преобразует `TaskItem` в словарь (с помощью `asdict(task)`), причём изменение списка `\"tags\"` в возвращённом словаре не должно менять `task.tags`.\n\n"
                "3. **`task_from_dict(raw: dict[str, Any]) -> TaskItem`**\n"
                "   - Проверяет наличие ключей `\"id\"` и `\"title\"`, а также что очищенный `title` не пустой (иначе `raise ValueError`).\n"
                "   - Нормализует `tags` (если ключ есть) через метод `add_tag` или очистку, собирает и возвращает `TaskItem`.\n\n"
                "#### Примеры:\n"
                "- `t = TaskItem(1, \"Изучить dataclass\"); t.add_tag(\" Python \"); t.add_tag(\"python\")` -> `t.tags == [\"python\"]`\n"
                "- `task_from_dict({\"id\": 2, \"title\": \" Тест \", \"tags\": [\"AI\", \"ai\"]})` -> `TaskItem(id=2, title=\"Тест\", done=False, tags=[\"ai\"])`"
            ),
            "starter_code": '''from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class TaskItem:
    id: int
    title: str
    done: bool = False
    # Шаг 1: добавь поле tags с безопасным значением по умолчанию через field(default_factory=list)
    tags: list[str] = field(default_factory=list)

    def add_tag(self, tag: str) -> None:
        # Шаг 2: очисти tag (.strip().lower()); если не пустой и ещё не в self.tags — добавь
        raise NotImplementedError


def task_to_dict(task: TaskItem) -> dict[str, Any]:
    # Шаг 1: преобразуй task в словарь через asdict(task)
    raise NotImplementedError


def task_from_dict(raw: dict[str, Any]) -> TaskItem:
    # Шаг 1: проверь, что "id" и "title" есть в raw, а очищенный title не пустой (иначе ValueError)
    # Шаг 2: создай TaskItem(id=int(raw["id"]), title=clean_title, done=bool(raw.get("done", False)))
    # Шаг 3: добавь каждый тег из raw.get("tags", []) через task.add_tag(...) и верни task
    raise NotImplementedError
''',
            "reference_solution": '''from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class TaskItem:
    id: int
    title: str
    done: bool = False
    tags: list[str] = field(default_factory=list)

    def add_tag(self, tag: str) -> None:
        clean = tag.strip().lower()
        if clean and clean not in self.tags:
            self.tags.append(clean)


def task_to_dict(task: TaskItem) -> dict[str, Any]:
    return asdict(task)


def task_from_dict(raw: dict[str, Any]) -> TaskItem:
    if "id" not in raw or "title" not in raw:
        raise ValueError("Missing required fields: id and title")
    clean_title = str(raw["title"]).strip()
    if not clean_title:
        raise ValueError("Task title must not be empty")

    task = TaskItem(
        id=int(raw["id"]),
        title=clean_title,
        done=bool(raw.get("done", False)),
    )
    for tag in raw.get("tags", []):
        task.add_tag(str(tag))
    return task
''',
            "test_code": '''import pytest
from solution import TaskItem, task_from_dict, task_to_dict


def test_task_item_defaults_and_add_tag():
    t1 = TaskItem(id=1, title="Написать код")
    t2 = TaskItem(id=2, title="Проверить тесты")
    t1.add_tag("  Python ")
    t1.add_tag("python")
    t1.add_tag("   ")

    assert t1.tags == ["python"]
    assert t2.tags == []
    assert t1.done is False


def test_task_to_dict_returns_independent_copy():
    t = TaskItem(id=3, title="JSON", done=True, tags=["api"])
    d = task_to_dict(t)
    assert d == {"id": 3, "title": "JSON", "done": True, "tags": ["api"]}

    d["tags"].append("extra")
    assert t.tags == ["api"]


def test_task_from_dict_validation_and_normalization():
    task = task_from_dict({"id": "7", "title": "  Деплой ", "done": True, "tags": ["Docker", " docker ", ""]})
    assert task == TaskItem(id=7, title="Деплой", done=True, tags=["docker"])

    with pytest.raises(ValueError):
        task_from_dict({"id": 8, "title": "   "})
    with pytest.raises(ValueError):
        task_from_dict({"title": "No id"})
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Метод add_tag",
                    "content": "В `add_tag` сделай `clean = tag.strip().lower()`, затем `if clean and clean not in self.tags: self.tags.append(clean)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "task_to_dict через asdict",
                    "content": "Функция `dataclasses.asdict(task)` сама преобразует поля датакласса в словарь и копирует список `tags`, поэтому `return asdict(task)` сразу решает задачу.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Сборка в task_from_dict",
                    "content": "Проверь `'id' not in raw or 'title' not in raw`, очисти `title`, создай `TaskItem(...)` и в цикле `for tag in raw.get('tags', []): task.add_tag(str(tag))`.",
                },
            ],
        },
        {
            "id": "m2-l9-writing-clean-functions-tests",
            "order": 9,
            "title": "Чистые функции, декомпозиция и первые assert-тесты",
            "lesson_type": "python",
            "xp": 110,
            "estimated_minutes": 18,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Как писать код, который легко читать и проверять\n\n"
                "Перед переходом к продвинутому модулю M3 (генераторы, декораторы, Pydantic v2) закрепим три привычки сильного Python-инженера:\n\n"
                "1. **Чистая функция (Pure Function)**\n"
                "   - Зависит **только** от своих аргументов (не читает скрытые глобальные переменные).\n"
                "   - **Не создаёт побочных эффектов**: не мутирует переданные списки/словари и не лезет в файл, если её задача — посчитать статистику.\n"
                "   - На одинаковый вход всегда даёт одинаковый `return`.\n\n"
                "2. **Декомпозиция (разделяй на маленькие кирпичики)**\n"
                "   Вместо одной функции на 60 строк сделай маленькие помощники: одна функция нормализует один тег, "
                "вторая очищает список тегов без дублей, а третья строит итоговую сводку, опираясь на первые две.\n\n"
                "3. **Самопроверка через `assert`**\n"
                "   `assert выражение, \"сообщение\"` проверяет твои предположения. "
                "Именно из таких `assert` состоят профессиональные тесты в `pytest`!"
            ),
            "worked_example_markdown": (
                "### Пример: декомпозиция очистки заголовка и проверка через assert\n\n"
                "```python\n"
                "def slugify_word(raw: str) -> str:\n"
                "    return \"-\".join(raw.strip().lower().split())\n\n"
                "def check_slugify() -> None:\n"
                "    assert slugify_word(\"  AI   Engineer \") == \"ai-engineer\"\n"
                "    assert slugify_word(\"   \") == \"\"\n"
                "```\n\n"
                "**Почему `\"-\".join(raw.strip().lower().split())` работает так аккуратно?**\n"
                "- `\"  AI   Engineer \".strip().lower()` -> `\"ai   engineer\"`.\n"
                "- `.split()` без аргументов режет строку по *любому* числу пробелов -> `[\"ai\", \"engineer\"]`.\n"
                "- `\"-\".join(...)` склеивает их через дефис -> `\"ai-engineer\"`.\n"
                "- А `assert` мгновенно подтверждает оба случая (обычный и пустой вход).\n\n"
                "> **Частая ошибка:** делать `raw.replace(\" \", \"-\")` вместо `\"-\".join(raw.split())` — при двойных пробелах получится `\"ai---engineer\"`!"
            ),
            "official_docs": {
                "title": "Python Docs — The assert statement & Pure str.split()",
                "url": "https://docs.python.org/3/reference/simple_stmts.html#the-assert-statement",
                "signature": "assert condition, message | \"-\".join(raw.strip().lower().split())",
                "ru_explanation": (
                    "Оператор `assert` проверяет условие и выбрасывает `AssertionError`, если оно ложно. "
                    "Комбинация маленьких чистых функций и простых `assert`-проверок делает код предсказуемым и легко тестируемым."
                ),
            },
            "notebook_prompt": {
                "note_number": "M2-09",
                "title": "Чистые функции + Декомпозиция + assert",
                "what_to_draw": (
                    "Нарисуй пирамиду из 3 уровней:\n"
                    "`normalize_tag(str)` -> `extract_clean_tags(list[str])` -> `summarize_notes(list[dict])`, "
                    "а сбоку — щит `assert` с галочками (обычный случай, пустой вход, отсутствие мутации)."
                ),
                "why_it_matters": (
                    "Когда каждая функция маленькая и чистая, её легко тестировать, переиспользовать и переносить в FastAPI, RAG-пайплайн или CLI-утилиты."
                ),
            },
            "interview_trap": {
                "question": "Что такое «чистая функция» (pure function) и почему их гораздо проще покрывать unit-тестами?",
                "ideal_answer": (
                    "Чистая функция при одинаковых аргументах всегда возвращает одинаковый результат и не имеет побочных эффектов "
                    "(не изменяет внешние переменные, не мутирует аргументы и не зависит от случайного состояния). "
                    "Её тест — это просто вызов `assert f(x) == expected` без сложной настройки окружения."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Построй чистый мини-пайплайн анализа заметок в `solution.py`:\n\n"
                "1. **`normalize_tag(raw: str) -> str`**\n"
                "   - Переводит строку в нижний регистр и заменяет любые пробелы внутри на один дефис (`\"-\".join(raw.strip().lower().split())`).\n\n"
                "2. **`extract_clean_tags(raw_tags: list[str]) -> list[str]`**\n"
                "   - Использует `normalize_tag`, отбрасывает пустые теги и убирает дубликаты с сохранением порядка (не мутируя `raw_tags`!).\n\n"
                "3. **`summarize_notes(notes: list[dict[str, Any]]) -> dict[str, Any]`**\n"
                "   - Возвращает словарь `{\"total\": int, \"done\": int, \"pending\": int, \"tags\": dict[str, int]}`:\n"
                "     - `total` — общее число заметок;\n"
                "     - `done` — число заметок, у которых `bool(note.get(\"done\", False))` истинно;\n"
                "     - `pending` — `total - done`;\n"
                "     - `tags` — частотный словарь нормализованных тегов по всем заметкам (внутри одной заметки дублирующиеся теги считаются один раз за счёт `extract_clean_tags`).\n\n"
                "4. **`run_self_checks() -> int`**\n"
                "   - Выполняет **не менее 4 реальных `assert`-проверок** для функций выше (включая пустые входы и проверку на отсутствие мутации) и возвращает число выполненных проверок (`>= 4`).\n\n"
                "#### Примеры:\n"
                "- `normalize_tag(\"  Machine   Learning \")` -> `\"machine-learning\"`\n"
                "- `extract_clean_tags([\"AI\", \" ai \", \"  \", \"Data Science\"])` -> `[\"ai\", \"data-science\"]`\n"
                "- `summarize_notes([{\"done\": True, \"tags\": [\"AI\", \"ai\"]}, {\"done\": False, \"tags\": [\"ai\", \"sql\"]}])` -> `{\"total\": 2, \"done\": 1, \"pending\": 1, \"tags\": {\"ai\": 2, \"sql\": 1}}`"
            ),
            "starter_code": '''from typing import Any


def normalize_tag(raw: str) -> str:
    # Шаг 1: очисти пробелы, приведи к lower() и склей слова через "-"
    raise NotImplementedError


def extract_clean_tags(raw_tags: list[str]) -> list[str]:
    # Шаг 1: создай новый список result и множество seen для отслеживания повторов
    # Шаг 2: нормализуй каждый элемент через normalize_tag; непустые уникальные добавляй в result
    raise NotImplementedError


def summarize_notes(notes: list[dict[str, Any]]) -> dict[str, Any]:
    # Шаг 1: посчитай total, done и pending = total - done
    # Шаг 2: для каждой заметки получи чистые теги через extract_clean_tags(note.get("tags", []))
    # Шаг 3: обнови словарь частот tag_counts и верни {"total": ..., "done": ..., "pending": ..., "tags": tag_counts}
    raise NotImplementedError


def run_self_checks() -> int:
    # Шаг 1: напиши минимум 4 проверки assert для normalize_tag, extract_clean_tags и summarize_notes
    # Шаг 2: верни количество выполненных проверок (например, 4)
    raise NotImplementedError
''',
            "reference_solution": '''from typing import Any


def normalize_tag(raw: str) -> str:
    return "-".join(raw.strip().lower().split())


def extract_clean_tags(raw_tags: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for raw_tag in raw_tags:
        clean = normalize_tag(raw_tag)
        if clean and clean not in seen:
            seen.add(clean)
            result.append(clean)
    return result


def summarize_notes(notes: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(notes)
    done = sum(1 for note in notes if bool(note.get("done", False)))
    pending = total - done
    tag_counts: dict[str, int] = {}

    for note in notes:
        for tag in extract_clean_tags(list(note.get("tags", []))):
            tag_counts[tag] = tag_counts.get(tag, 0) + 1

    return {
        "total": total,
        "done": done,
        "pending": pending,
        "tags": tag_counts,
    }


def run_self_checks() -> int:
    assert normalize_tag("  Machine   Learning ") == "machine-learning"
    assert normalize_tag("   ") == ""

    raw = ["AI", " ai ", ""]
    cleaned = extract_clean_tags(raw)
    assert cleaned == ["ai"]
    assert raw == ["AI", " ai ", ""]

    summary = summarize_notes([
        {"done": True, "tags": ["AI", "ai"]},
        {"done": False, "tags": ["ai", "sql"]},
    ])
    assert summary == {"total": 2, "done": 1, "pending": 1, "tags": {"ai": 2, "sql": 1}}
    assert summarize_notes([]) == {"total": 0, "done": 0, "pending": 0, "tags": {}}
    return 6
''',
            "test_code": '''import inspect
from solution import extract_clean_tags, normalize_tag, run_self_checks, summarize_notes


def test_normalize_and_extract_clean_tags():
    assert normalize_tag("  Machine   Learning ") == "machine-learning"
    assert normalize_tag("   ") == ""

    raw = ["AI", " ai ", "  ", "Data Science", "data   science"]
    cleaned = extract_clean_tags(raw)
    assert cleaned == ["ai", "data-science"]
    assert raw == ["AI", " ai ", "  ", "Data Science", "data   science"]


def test_summarize_notes_pure():
    notes = [
        {"title": "N1", "done": True, "tags": ["AI", "ai"]},
        {"title": "N2", "done": False, "tags": ["ai", "SQL"]},
        {"title": "N3"},
    ]
    summary = summarize_notes(notes)
    assert summary == {
        "total": 3,
        "done": 1,
        "pending": 2,
        "tags": {"ai": 2, "sql": 1},
    }
    assert summarize_notes([]) == {"total": 0, "done": 0, "pending": 0, "tags": {}}


def test_run_self_checks_contains_real_asserts():
    source = inspect.getsource(run_self_checks)
    assert source.count("assert ") >= 4
    checks_passed = run_self_checks()
    assert isinstance(checks_passed, int)
    assert checks_passed >= 4
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Нормализация пробелов в normalize_tag",
                    "content": "Используй `\"-\".join(raw.strip().lower().split())` — вызов `.split()` без аргументов автоматически схлопывает повторяющиеся пробелы.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Дедупликация с сохранением порядка",
                    "content": "В `extract_clean_tags` заведём `seen = set()` для быстрой проверки `O(1)` и `result = []` для сохранения исходного порядка.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Сводка и self-checks",
                    "content": "В `summarize_notes` используй `extract_clean_tags(list(note.get(\"tags\", [])))`, чтобы одинаковые теги внутри одной заметки не считались дважды. В `run_self_checks()` напиши минимум 4 `assert` и верни их количество.",
                },
            ],
        },
    ],
}
