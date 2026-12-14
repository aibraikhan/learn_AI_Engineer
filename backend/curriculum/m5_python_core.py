"""Module 5: Core Python, OOP (ABC/Protocol), Decorators, Pydantic v2 & Context Managers."""

MODULE: dict = {
    "id": "m5-python-core",
    "order": 5,
    "code": "M5",
    "tier": "strong_junior",
    "title": "Core Python, ООП (ABC/Protocol) и Pydantic v2",
    "subtitle": "Ссылки, иммутабельность, контракт хэширования, генераторы, замыкания, Pydantic v2, контекстные менеджеры и ООП (ABC / Protocol) — фундамент надёжного бэкенда.",
    "grade_unlocked": "L3: Strong Junior: Core & Async",
    "skills": [
        "Immutability, @property & __eq__",
        "Hashing Contract & Safe Defaults",
        "Generators & Lazy Streaming",
        "Closures & Retry Decorators",
        "Pydantic v2 Validation",
        "Context Managers",
        "OOP: super(), ABC & typing.Protocol",
    ],
    "ai_setup_required": "none",
    "boss": {
        "id": "boss-m5",
        "title": "NexusAI Stage 1: Chunk Parser, Pydantic Schemas & Retry Wrapper",
        "workspace_dir": "student_workspace/nexus_ai/stage_1_core",
        "xp_reward": 300,
        "deliverables": ["schemas.py", "parser.py", "retry.py"],
        "description_markdown": (
            "### Миссия Stage 1 — Ядро инжестии NexusAI\n\n"
            "Ты строишь первый этап реального пайплайна **NexusAI** (модуль M5): модуль надёжного разбиения документов "
            "на чанки, строгой валидации через **Pydantic v2** и отказоустойчивого выполнения операций.\n\n"
            "#### Что нужно реализовать в `student_workspace/nexus_ai/stage_1_core/`:\n"
            "1. **`schemas.py`**:\n"
            "   - `DocumentChunk(BaseModel)`: поля `doc_id: str` (non-empty, stripped), `chunk_index: int` (`>= 0`), "
            "`text: str` (non-empty, stripped), `source: str = \"unknown\"`, "
            "`tags: list[str] = Field(default_factory=list)` (нормализация: strip, lowercase, удаление пустых, дедупликация с сохранением порядка), "
            "`token_count: int` (`> 0`).\n"
            "   - `IngestionBatchResult(BaseModel)`: поля `valid_chunks: list[DocumentChunk]`, "
            "`errors: list[dict[str, Any]]`, `total_processed: int` (`>= 0`).\n"
            "2. **`parser.py`**:\n"
            "   - `stream_chunks(doc_id: str, text: str, max_chars: int = 200, *, source: str = \"unknown\", tags: list[str] | None = None) -> Iterator[DocumentChunk]`: "
            "валидирует `max_chars >= 1` (иначе `ValueError`), лениво разбивает текст по абзацам (`\\n\\n`), "
            "длинные абзацы режет на окна длиной до `max_chars`, пропускает пустые фрагменты, "
            "нумерует `chunk_index` с `0`, вычисляет `token_count = max(1, len(chunk_text.split()))` и отдаёт `DocumentChunk` (не мутируя переданный `tags`).\n"
            "   - `parse_raw_records(records: Iterable[dict[str, Any]]) -> IngestionBatchResult`: "
            "валидирует поток словарей через `DocumentChunk.model_validate`, собирая ошибки как `{\"index\": idx, \"error\": str(exc)}`.\n"
            "3. **`retry.py`**:\n"
            "   - `retry_with_backoff(max_attempts=3, base_delay=0.2, exceptions=(Exception,), sleep_fn=time.sleep)`: "
            "декоратор с `functools.wraps` и exponential backoff `base_delay * (2 ** attempt)`.\n"
            "   - `@contextmanager timed_ingestion(stage: str, metrics: dict[str, float], clock_fn=time.perf_counter)`: "
            "записывает время выполнения этапа в `metrics[stage]` даже при возникновении исключения.\n"
        ),
        "notebook_blueprint": (
            "Нарисуй схему Stage 1 пайплайна NexusAI:\n"
            "[Raw Text] --(stream_chunks: O(1) RAM)--> [DocumentChunk (Pydantic v2)] "
            "--(retry_with_backoff + timed_ingestion)--> [IngestionBatchResult(valid_chunks, errors)]"
        ),
        "test_code": """import inspect
import time
import pytest
from pydantic import ValidationError

from schemas import DocumentChunk, IngestionBatchResult
from parser import stream_chunks, parse_raw_records
from retry import retry_with_backoff, timed_ingestion


def test_schemas_validation_and_normalization():
    chunk = DocumentChunk(
        doc_id="  doc-42 ",
        chunk_index=0,
        text="  Hello NexusAI  ",
        tags=[" RAG ", "rag", "", "LLM"],
        token_count=2,
    )
    assert chunk.doc_id == "doc-42"
    assert chunk.text == "Hello NexusAI"
    assert chunk.tags == ["rag", "llm"]
    assert chunk.source == "unknown"

    with pytest.raises(ValidationError):
        DocumentChunk(doc_id="   ", chunk_index=0, text="valid", token_count=1)
    with pytest.raises(ValidationError):
        DocumentChunk(doc_id="d1", chunk_index=-1, text="valid", token_count=1)
    with pytest.raises(ValidationError):
        DocumentChunk(doc_id="d1", chunk_index=0, text="   ", token_count=1)


def test_stream_chunks_lazy_and_deterministic():
    caller_tags = ["Python", "Core"]
    gen = stream_chunks(
        "doc-1",
        "First paragraph.\\n\\n   \\n\\nSecond paragraph that is longer than twenty chars.",
        max_chars=20,
        source="manual.md",
        tags=caller_tags,
    )
    assert inspect.isgenerator(gen)
    chunks = list(gen)
    assert caller_tags == ["Python", "Core"]
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    assert chunks[0].text == "First paragraph."
    assert chunks[0].source == "manual.md"
    assert chunks[0].tags == ["python", "core"]
    assert all(len(c.text) <= 20 for c in chunks)
    assert all(c.token_count >= 1 for c in chunks)

    with pytest.raises(ValueError):
        list(stream_chunks("doc-1", "abc", max_chars=0))


def test_parse_raw_records_collects_errors():
    records = [
        {"doc_id": "d1", "chunk_index": 0, "text": "ok chunk", "token_count": 2},
        {"doc_id": "", "chunk_index": 1, "text": "bad doc_id", "token_count": 2},
        {"doc_id": "d2", "chunk_index": 0, "text": "another ok", "token_count": 2},
    ]
    res = parse_raw_records(records)
    assert isinstance(res, IngestionBatchResult)
    assert res.total_processed == 3
    assert len(res.valid_chunks) == 2
    assert len(res.errors) == 1
    assert res.errors[0]["index"] == 1
    assert "error" in res.errors[0]


def test_retry_with_backoff_behavior():
    sleeps: list[float] = []
    attempts = 0

    @retry_with_backoff(max_attempts=3, base_delay=0.25, exceptions=(RuntimeError,), sleep_fn=sleeps.append)
    def flaky_step(val: str) -> str:
        \"\"\"Flaky docstring.\"\"\"
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise RuntimeError("transient")
        return val.upper()

    assert flaky_step.__name__ == "flaky_step"
    assert flaky_step.__doc__ == "Flaky docstring."
    assert flaky_step("nexus") == "NEXUS"
    assert sleeps == [0.25, 0.5]


def test_retry_no_sleep_on_unmatched_and_validation():
    sleeps: list[float] = []

    @retry_with_backoff(max_attempts=3, base_delay=0.1, exceptions=(ValueError,), sleep_fn=sleeps.append)
    def wrong_exc():
        raise TypeError("fatal")

    with pytest.raises(TypeError):
        wrong_exc()
    assert sleeps == []

    with pytest.raises(ValueError):
        retry_with_backoff(max_attempts=0)


def test_timed_ingestion_records_on_success_and_error():
    ticks = iter([10.0, 12.5, 20.0, 21.25])
    metrics: dict[str, float] = {}

    with timed_ingestion("parse", metrics, clock_fn=lambda: next(ticks)):
        pass
    assert metrics["parse"] == pytest.approx(2.5)

    with pytest.raises(RuntimeError):
        with timed_ingestion("validate", metrics, clock_fn=lambda: next(ticks)):
            raise RuntimeError("boom")
    assert metrics["validate"] == pytest.approx(1.25)
""",
    },
    "lessons": [
        {
            "id": "m5-l1-immutability-property-eq",
            "order": 1,
            "title": "Ссылки vs Копии, @property и равенство объектов (__eq__)",
            "lesson_type": "python",
            "xp": 100,
            "estimated_minutes": 15,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Почему объекты в Python меняются «сами собой»\n\n"
                "Переменная в Python — это не коробка со значением, а **ярлык (ссылка)** на объект в памяти. "
                "Если написать `b = a` для списка, оба ярлыка смотрят на **один и тот же** список: изменение `b.append('x')` мгновенно меняет и `a`! "
                "Неизменяемые типы (`int`, `str`, `tuple`) так не умеют — любое «изменение» создаёт новый объект.\n\n"
                "#### Три инструмента защиты данных:\n"
                "1. **Немутирующие функции**: вместо изменения входного списка делай копию `result = list(items)` и работай с ней.\n"
                "2. **Read-only атрибуты через `@property`**: если хранить данные в `self._doc_id` и открыть только `@property def doc_id(self): return self._doc_id` (без сеттера), "
                "попытка перезаписать `obj.doc_id = 'new'` вызовет `AttributeError`.\n"
                "3. **`is` vs `==` и `__eq__`**: оператор `is` проверяет адрес в памяти (`id(a) == id(b)`), а `==` вызывает метод `__eq__`. "
                "По умолчанию у своих классов `a == b` работает как `a is b` (сравнивает адреса!). "
                "В `__eq__(self, other: object) -> bool` для несовместимого типа принято возвращать **`NotImplemented`** — тогда Python сам корректно вернёт `False`."
            ),
            "worked_example_markdown": (
                "### Шаг за шагом: защищённый класс `UserBadge` и безопасная копия\n\n"
                "**1. Ссылка vs новая копия списка:**\n"
                "- Вход: `roles = [\"reader\"]`\n"
                "- Если сделать `alias = roles; alias.append(\"admin\")` → изменится и `roles` (`roles is alias` → `True`).\n"
                "- Если сделать `copy_roles = list(roles); copy_roles.append(\"admin\")` → в памяти два разных списка: `roles == [\"reader\"]`, а `copy_roles == [\"reader\", \"admin\"]`.\n\n"
                "**2. Защита полей через `@property` и сравнение через `__eq__`:**\n"
                "```python\n"
                "class UserBadge:\n"
                "    def __init__(self, user_id: str, level: int) -> None:\n"
                "        self._user_id = user_id\n"
                "        self._level = level\n\n"
                "    @property\n"
                "    def user_id(self) -> str:\n"
                "        return self._user_id\n\n"
                "    def __eq__(self, other: object) -> bool:\n"
                "        if not isinstance(other, UserBadge):\n"
                "            return NotImplemented\n"
                "        return (self._user_id, self._level) == (other._user_id, other._level)\n"
                "```\n"
                "**Трассировка в памяти:**\n"
                "- `b1 = UserBadge(\"u1\", 2)`, `b2 = UserBadge(\"u1\", 2)`\n"
                "- `b1 is b2` → `False` (два разных объекта в памяти), но `b1 == b2` → `True` (поля совпадают).\n"
                "- `b1.user_id = \"u2\"` → `AttributeError: property 'user_id' of 'UserBadge' object has no setter`.\n"
                "- `b1 == (\"u1\", 2)` → `__eq__` возвращает `NotImplemented` → Python преобразует в `False`.\n\n"
                "> **Частая ошибка:** возвращать `False` вместо `NotImplemented`, когда `other` другого типа, или забыть `_` перед именем поля (`self.doc_id = doc_id` вместо `self._doc_id`), из-за чего атрибут остаётся перезаписываемым."
            ),
            "official_docs": {
                "title": "Python Data Model — __eq__, __repr__ & property",
                "url": "https://docs.python.org/3/reference/datamodel.html#object.__eq__",
                "signature": "object.__eq__(self, other: object) -> bool  |  @property def field(self) -> T",
                "ru_explanation": (
                    "Метод `__eq__` отвечает за оператор `==`. Возврат `NotImplemented` сигнализирует Python, что сравнение с данным типом не поддерживается."
                ),
            },
            "notebook_prompt": {
                "note_number": "M5-01",
                "title": "References vs Copies, @property & __eq__",
                "what_to_draw": (
                    "Нарисуй две схемы: (1) две переменные `a` и `b`, указывающие на один список в памяти vs `list(a)` на новый список; "
                    "(2) два разных объекта `ChunkKey('d1', 0)` в памяти (`is` = False, `==` через `__eq__` = True)."
                ),
                "why_it_matters": (
                    "Неконтролируемые мутации списков и сравнение объектов по адресу вместо значения — частая причина скрытых багов в сервисах."
                ),
            },
            "interview_trap": {
                "question": "Чем отличается оператор `is` от `==`, и почему в `__eq__` для чужого типа возвращают `NotImplemented`, а не `False`?",
                "ideal_answer": (
                    "`is` сравнивает идентичность объектов в памяти (`id(a) == id(b)`), а `==` сравнивает логическое равенство через `__eq__`. "
                    "Возврат `NotImplemented` позволяет Python дать шанс правому операнду выполнить `other.__eq__(self)`, и только если оба не умеют сравниваться — вернуть `False`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` два компонента:\n\n"
                "1. **`class ChunkKey`** (защищённый от перезаписи ключ с поддержкой `==` и `repr`):\n"
                "   - `__init__(self, doc_id: str, chunk_index: int)` — сохраняет данные в `self._doc_id` и `self._chunk_index`.\n"
                "   - `@property def doc_id(self) -> str` и `@property def chunk_index(self) -> int` — read-only свойства (при попытке записи должен возникать `AttributeError`).\n"
                "   - `__eq__(self, other: object) -> bool` — возвращает `NotImplemented`, если `other` не `ChunkKey`, иначе сравнивает `(self._doc_id, self._chunk_index)`.\n"
                "   - `__repr__(self) -> str` — возвращает `f\"ChunkKey(doc_id={self._doc_id!r}, chunk_index={self._chunk_index!r})\"`.\n\n"
                "2. **`clone_with_tag(tags: list[str], tag: str) -> list[str]`**:\n"
                "   - **Не мутирует** входной список `tags` и всегда возвращает **новый** список-копию (`result is not tags`).\n"
                "   - Добавляет `tag` в конец нового списка, только если его там ещё нет.\n"
                "   - Пример: `clone_with_tag([\"rag\"], \"llm\") -> [\"rag\", \"llm\"]`, при этом исходный список остаётся `[\"rag\"]`."
            ),
            "starter_code": '''class ChunkKey:
    def __init__(self, doc_id: str, chunk_index: int) -> None:
        # Шаг 1: сохрани аргументы в приватных полях self._doc_id и self._chunk_index
        self.doc_id = doc_id
        self.chunk_index = chunk_index

    # Шаг 2: добавь read-only геттеры @property для doc_id и chunk_index

    # Шаг 3: реализуй __eq__(self, other: object) -> bool (возвращай NotImplemented для чужих типов)

    # Шаг 4: реализуй __repr__(self) -> str в формате ChunkKey(doc_id=..., chunk_index=...)


def clone_with_tag(tags: list[str], tag: str) -> list[str]:
    # Шаг 1: сделай независимую копию списка tags (например, list(tags))
    # Шаг 2: если tag ещё нет в копии, добавь его через .append(tag)
    # Шаг 3: верни новый список
    raise NotImplementedError
''',
            "reference_solution": '''class ChunkKey:
    def __init__(self, doc_id: str, chunk_index: int) -> None:
        self._doc_id = doc_id
        self._chunk_index = chunk_index

    @property
    def doc_id(self) -> str:
        return self._doc_id

    @property
    def chunk_index(self) -> int:
        return self._chunk_index

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ChunkKey):
            return NotImplemented
        return (self._doc_id, self._chunk_index) == (other._doc_id, other._chunk_index)

    def __repr__(self) -> str:
        return f"ChunkKey(doc_id={self._doc_id!r}, chunk_index={self._chunk_index!r})"


def clone_with_tag(tags: list[str], tag: str) -> list[str]:
    result = list(tags)
    if tag not in result:
        result.append(tag)
    return result
''',
            "test_code": '''import pytest
from solution import ChunkKey, clone_with_tag


def test_chunk_key_readonly_properties():
    k = ChunkKey("doc-1", 0)
    assert k.doc_id == "doc-1"
    assert k.chunk_index == 0

    with pytest.raises(AttributeError):
        k.doc_id = "doc-2"  # type: ignore[misc]
    with pytest.raises(AttributeError):
        k.chunk_index = 1  # type: ignore[misc]


def test_chunk_key_equality_identity_and_repr():
    k1 = ChunkKey("doc-1", 0)
    k2 = ChunkKey("doc-1", 0)
    k3 = ChunkKey("doc-1", 1)

    assert k1 is not k2
    assert k1 == k2
    assert k1 != k3
    assert (k1 == ("doc-1", 0)) is False
    assert k1.__eq__(("doc-1", 0)) is NotImplemented
    assert repr(k1) == "ChunkKey(doc_id='doc-1', chunk_index=0)"


def test_clone_with_tag_does_not_mutate_input():
    original = ["python", "rag"]
    updated = clone_with_tag(original, "llm")

    assert updated is not original
    assert original == ["python", "rag"]
    assert updated == ["python", "rag", "llm"]


def test_clone_with_tag_idempotent_and_empty():
    assert clone_with_tag([], "ai") == ["ai"]
    existing = ["ai", "ml"]
    again = clone_with_tag(existing, "ai")
    assert again == ["ai", "ml"]
    assert again is not existing
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Приватные поля и @property",
                    "content": "В `__init__` запиши `self._doc_id = doc_id` и `self._chunk_index = chunk_index`, а сверху добавь два метода с декоратором `@property`, которые их возвращают.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Реализация __eq__ и __repr__",
                    "content": "В `__eq__` сначала проверь `if not isinstance(other, ChunkKey): return NotImplemented`, а затем сравни кортежи `(self._doc_id, self._chunk_index) == (other._doc_id, other._chunk_index)`. Для `__repr__` используй спецификатор `!r` внутри f-строки.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Безопасное копирование в clone_with_tag",
                    "content": "Создай `result = list(tags)`, затем `if tag not in result: result.append(tag)` и `return result`.",
                },
            ],
        },
        {
            "id": "m5-l2-hashing-safe-defaults",
            "order": 2,
            "title": "Контракт хэширования (__hash__) и ловушка Mutable Default",
            "lesson_type": "python",
            "xp": 110,
            "estimated_minutes": 18,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Как объекты попадают в `dict` и `set`, и почему `tags=[]` ломает код\n\n"
                "В прошлом уроке мы добавили в класс метод `__eq__`. Как только класс переопределяет `__eq__`, Python автоматически отключает хэширование (`__hash__ = None`), "
                "и попытка положить объект в `set` или ключом в `dict` падает с `TypeError: unhashable type`.\n\n"
                "#### 3 правила безопасной работы с ключами и коллекциями:\n"
                "1. **Hashability Contract**: если `a == b`, то обязательно `hash(a) == hash(b)`. "
                "Для неизменяемого объекта реализуй `def __hash__(self) -> int: return hash((self._doc_id, self._chunk_index))`.\n"
                "2. **Mutable Default Arguments (`def f(tags=[])`)**: список по умолчанию создаётся **один раз** при определении функции! "
                "Все вызовы без этого аргумента делят один и тот же список. Всегда пиши `default_tags: list[str] | None = None`.\n"
                "3. **Глубокая защита вложенных списков**: `doc_tags.copy()` копирует только внешний словарь — вложенные списки остаются общими ссылками! "
                "Чтобы не мутировать чужое состояние, копируй и каждый список: `{k: list(v) for k, v in doc_tags.items()}`."
            ),
            "worked_example_markdown": (
                "### Шаг за шагом: `__hash__`, ловушка `tags=[]` и копирование вложенных списков\n\n"
                "**1. Зачем нужен `__hash__` на примере `Point(x, y)`:**\n"
                "- Если в `Point` есть только `__eq__`: `cache = {Point(1, 2): \"hit\"}` падает с `TypeError: unhashable type: 'Point'`.\n"
                "- Добавляем `def __hash__(self) -> int: return hash((self._x, self._y))`.\n"
                "- Теперь `p1 = Point(1, 2)` и `p2 = Point(1, 2)` дают одинаковый `hash(p1) == hash(p2)` → словарь `cache[p2]` находит корзину по хэшу, сверяет `p1 == p2` и возвращает `\"hit\"`!\n\n"
                "**2. Как работает ловушка `default_tags=[]` в памяти:**\n"
                "- Плохо: `def add(x, buf=[]): buf.append(x); return buf`\n"
                "  - 1-й вызов `add(1)` → `buf` (адрес `0x100`) становится `[1]`.\n"
                "  - 2-й вызов `add(2)` → берёт тот же `buf` (`0x100`) и возвращает `[1, 2]` вместо `[2]`!\n"
                "- Хорошо: `def add(x, buf: list[int] | None = None): res = list(buf) if buf is not None else []` → каждый вызов создаёт новый список.\n\n"
                "**3. Копирование `dict[str, list[str]]`:**\n"
                "- Вход: `src = {\"u1\": [\"a\"]}`\n"
                "- `shallow = src.copy()` → `shallow[\"u1\"] is src[\"u1\"]` (`True` — опасность! Правка `shallow[\"u1\"]` испортит `src`!).\n"
                "- `safe = {k: list(v) for k, v in src.items()}` → `safe[\"u1\"] is not src[\"u1\"]` (`True` — безопасно!).\n\n"
                "> **Частая ошибка:** использовать в `__hash__` изменяемые поля или делать `result = doc_tags.copy()` вместо копирования каждого вложенного списка."
            ),
            "official_docs": {
                "title": "Python Data Model — __hash__ & Default Parameter Values",
                "url": "https://docs.python.org/3/reference/datamodel.html#object.__hash__",
                "signature": "object.__hash__(self) -> int  |  default_tags: list[str] | None = None",
                "ru_explanation": (
                    "Если класс переопределяет `__eq__`, Python выставляет `__hash__ = None`, пока вы явно не определите `__hash__`, согласованный с `__eq__`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M5-02",
                "title": "Hash Buckets, __hash__ & Mutable Default Trap",
                "what_to_draw": (
                    "Нарисуй хэш-таблицу `dict`, куда `ChunkKey` попадает по `hash((doc_id, chunk_index))`, и схему вызова функции с `tags=[]` (один общий список в `__defaults__`) vs `tags=None` (новый список при каждом вызове)."
                ),
                "why_it_matters": (
                    "90% багов с «чужими тегами между пользователями» в FastAPI и пропадающими ключами кэша возникают из-за мутабельных дефолтов и несогласованного `__hash__`."
                ),
            },
            "interview_trap": {
                "question": "Что произойдёт, если в классе определить только `__eq__`, но не определить `__hash__`? И почему `def f(items=[]):` опасен?",
                "ideal_answer": (
                    "Без `__hash__` Python выставит `__hash__ = None`, и экземпляры нельзя будет использовать ключами `dict` или элементами `set` (`TypeError: unhashable type`). "
                    "А список `items=[]` в сигнатуре создаётся один раз при определении функции — все вызовы без этого аргумента будут делить и мутировать один и тот же объект в памяти."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Доработай `ChunkKey` из прошлого урока и реализуй безопасную функцию `append_tag` в `solution.py`:\n\n"
                "1. **`class ChunkKey`** (хэшируемый ключ для `dict` и `set`):\n"
                "   - Сохрани read-only `@property` (`doc_id`, `chunk_index`) и `__eq__` с `NotImplemented`.\n"
                "   - Добавь **`__hash__(self) -> int`** — возвращает `hash((self._doc_id, self._chunk_index))`.\n"
                "   - Добавь **`__repr__(self) -> str`** — возвращает `f\"ChunkKey(doc_id={self._doc_id!r}, chunk_index={self._chunk_index!r})\"`.\n\n"
                "2. **`append_tag(doc_tags: dict[str, list[str]], doc_id: str, tag: str, *, default_tags: list[str] | None = None) -> dict[str, list[str]]`**:\n"
                "   - **Исправь ловушку** `default_tags: list[str] = []` в стартовом коде на `default_tags: list[str] | None = None`.\n"
                "   - Не мутирует исходный `doc_tags` и его вложенные списки (делает новый словарь со скопированными списками).\n"
                "   - Если `doc_id` ещё нет в словаре, начинает с копии `list(default_tags)` (или `[]`, если `default_tags is None`).\n"
                "   - Добавляет `tag` в конец списка только если его там ещё нет (идемпотентно, сохраняя порядок)."
            ),
            "starter_code": '''class ChunkKey:
    def __init__(self, doc_id: str, chunk_index: int) -> None:
        self._doc_id = doc_id
        self._chunk_index = chunk_index

    @property
    def doc_id(self) -> str:
        return self._doc_id

    @property
    def chunk_index(self) -> int:
        return self._chunk_index

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ChunkKey):
            return NotImplemented
        return (self._doc_id, self._chunk_index) == (other._doc_id, other._chunk_index)

    # Шаг 1: реализуй __hash__(self) -> int через hash((self._doc_id, self._chunk_index))

    # Шаг 2: реализуй __repr__(self) -> str: f"ChunkKey(doc_id={self._doc_id!r}, chunk_index={self._chunk_index!r})"


def append_tag(
    doc_tags: dict[str, list[str]],
    doc_id: str,
    tag: str,
    *,
    default_tags: list[str] = [],
) -> dict[str, list[str]]:
    # Шаг 1: замени опасный default_tags=[] на default_tags: list[str] | None = None
    # Шаг 2: скопируй внешний словарь и каждый вложенный список: {k: list(v) for k, v in doc_tags.items()}
    # Шаг 3: если doc_id нет в копии, задай list(default_tags) if default_tags is not None else []
    # Шаг 4: добавь tag в конец, только если его ещё нет, и верни новый словарь
    raise NotImplementedError
''',
            "reference_solution": '''class ChunkKey:
    def __init__(self, doc_id: str, chunk_index: int) -> None:
        self._doc_id = doc_id
        self._chunk_index = chunk_index

    @property
    def doc_id(self) -> str:
        return self._doc_id

    @property
    def chunk_index(self) -> int:
        return self._chunk_index

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ChunkKey):
            return NotImplemented
        return (self._doc_id, self._chunk_index) == (other._doc_id, other._chunk_index)

    def __hash__(self) -> int:
        return hash((self._doc_id, self._chunk_index))

    def __repr__(self) -> str:
        return f"ChunkKey(doc_id={self._doc_id!r}, chunk_index={self._chunk_index!r})"


def append_tag(
    doc_tags: dict[str, list[str]],
    doc_id: str,
    tag: str,
    *,
    default_tags: list[str] | None = None,
) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {k: list(v) for k, v in doc_tags.items()}
    if doc_id not in result:
        result[doc_id] = list(default_tags) if default_tags is not None else []
    if tag not in result[doc_id]:
        result[doc_id].append(tag)
    return result
''',
            "test_code": '''from solution import ChunkKey, append_tag


def test_chunk_key_equality_and_identity():
    k1 = ChunkKey("doc-1", 0)
    k2 = ChunkKey("doc-1", 0)
    k3 = ChunkKey("doc-1", 1)

    assert k1 is not k2
    assert k1 == k2
    assert k1 != k3
    assert (k1 == ("doc-1", 0)) is False
    assert k1.__eq__(("doc-1", 0)) is NotImplemented


def test_chunk_key_hashable_in_set_and_dict():
    k1 = ChunkKey("doc-1", 2)
    k2 = ChunkKey("doc-1", 2)
    cache = {k1: "embedding_vec"}

    assert hash(k1) == hash(k2)
    assert cache[k2] == "embedding_vec"
    assert len({k1, k2, ChunkKey("doc-2", 2)}) == 2
    assert "ChunkKey" in repr(k1)


def test_append_tag_does_not_mutate_input():
    original = {"d1": ["rag"]}
    updated = append_tag(original, "d1", "llm")

    assert updated is not original
    assert updated["d1"] is not original["d1"]
    assert original == {"d1": ["rag"]}
    assert updated == {"d1": ["rag", "llm"]}


def test_append_tag_idempotent_and_safe_defaults():
    r1 = append_tag({}, "d1", "ai")
    r2 = append_tag({}, "d2", "ml")
    assert r1 == {"d1": ["ai"]}
    assert r2 == {"d2": ["ml"]}

    defaults = ["base"]
    r3 = append_tag({}, "d3", "rag", default_tags=defaults)
    assert r3 == {"d3": ["base", "rag"]}
    assert defaults == ["base"]

    r4 = append_tag(r3, "d3", "base")
    assert r4 == {"d3": ["base", "rag"]}
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Как реализовать __hash__ и __repr__",
                    "content": "Реализуй `__hash__` как `hash((self._doc_id, self._chunk_index))` и `__repr__` через `f\"ChunkKey(doc_id={self._doc_id!r}, chunk_index={self._chunk_index!r})\"`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Исправление default_tags и копирование словаря",
                    "content": "Замени `default_tags: list[str] = []` на `default_tags: list[str] | None = None`. Внутри скопируй словарь и вложенные списки: `{k: list(v) for k, v in doc_tags.items()}`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Полный каркас append_tag",
                    "content": "Если `doc_id not in result`: `result[doc_id] = list(default_tags) if default_tags is not None else []`. Затем `if tag not in result[doc_id]: result[doc_id].append(tag)` и `return result`.",
                },
            ],
        },
        {
            "id": "m5-l3-generators-streaming",
            "order": 3,
            "title": "Генераторы (yield) и ленивый стриминг документов",
            "lesson_type": "python",
            "xp": 120,
            "estimated_minutes": 20,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Lazy Evaluation: обработка гигабайтов в O(1) RAM\n\n"
                "Когда функция возвращает `list`, весь файл или набор чанков загружается в оперативную память сразу. "
                "Функция с `yield` (**generator function**) возвращает объект-генератор: код внутри неё **не выполняется до вызова `next()`** "
                "и отдаёт по одному элементу за раз.\n\n"
                "#### Ключевые свойства:\n"
                "- **Память O(1)**: в RAG-пайплайне можно стримить миллионы строк логов или PDF-страниц без `MemoryError`.\n"
                "- **Single-pass**: генератор истощается после одного прохода.\n"
                "- **Eager vs Lazy validation**: тело генераторной функции не запускается при вызове `gen = f()`, а только при первом `next(gen)`. "
                "Если нужно проверить аргументы сразу (например, `batch_size < 1`), валидируй до возврата внутреннего генератора `_generate()`!"
            ),
            "worked_example_markdown": (
                "### Шаг за шагом: как паузится `yield` и зачем нужна обёртка для валидации\n\n"
                "**1. Трассировка обычного генератора:**\n"
                "```python\n"
                "def clean_words(text: str):\n"
                "    for word in text.split():\n"
                "        yield word.lower()\n"
                "```\n"
                "- `g = clean_words(\"AI Forge\")` → цикл **ещё не начался**! В памяти только объект-генератор `g`.\n"
                "- `next(g)` → код доходит до первого `yield \"ai\"`, возвращает `\"ai\"` и **замирает** на этой строке.\n"
                "- `next(g)` → продолжает со следующей итерации цикла, возвращает `\"forge\"`.\n"
                "- `next(g)` → цикл закончился → выбрасывается `StopIteration`.\n\n"
                "**2. Ловушка отложенной проверки аргументов:**\n"
                "- Если написать `if step < 1: raise ValueError(...)` прямо в функции с `yield`, то вызов `g = take_steps(items, step=0)` **не упадёт сразу** — ошибка случится позже при первом `next(g)`!\n"
                "- **Правильный паттерн:** проверяй параметры в обычной функции, а внутри объяви `def _generate(): ... yield ...` и сделай `return _generate()`:\n"
                "  1. `take_steps(items, step=0)` → мгновенно проверяет `step < 1` и сразу бросает `ValueError`.\n"
                "  2. `take_steps(items, step=2)` → возвращает уже готовый ленивый генератор `_generate()`.\n\n"
                "> **Частая ошибка:** сбрасывать накопленный батч через `batch.clear()` после `yield batch` вместо `batch = []` — так внешний код получит ссылку на список, который очистится на следующем шаге!"
            ),
            "official_docs": {
                "title": "Python Glossary & PEP 255 — Generators",
                "url": "https://docs.python.org/3/glossary.html#term-generator",
                "signature": "def gen() -> Iterator[T]: yield item",
                "ru_explanation": (
                    "Генератор реализует протокол итератора (`__iter__` и `__next__`), сохраняя состояние локальных переменных и указатель инструкций между `yield`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M5-03",
                "title": "List vs Generator Pipeline (O(N) vs O(1) RAM)",
                "what_to_draw": (
                    "Нарисуй конвейер из двух коробок: `[raw_text] -> iter_nonempty_lines -> batch_stream -> consumer`, "
                    "показав стрелкой по 1 элементу (pull-модель через `next()`), вместо полного массива в памяти."
                ),
                "why_it_matters": (
                    "Стриминг логов, LLM-ответов и батчинг эмбеддингов в AI-сервисах строятся на ленивых конвейерах."
                ),
            },
            "interview_trap": {
                "question": "Почему `gen = batch_stream(items, batch_size=0)` может НЕ выбросить `ValueError` в момент вызова, если `raise` написан прямо в теле генераторной функции?",
                "ideal_answer": (
                    "Вызов генераторной функции (содержащей `yield`) лишь создаёт объект-генератор и НЕ исполняет ни одной строки её тела до первого вызова `next()`. "
                    "Чтобы ошибка валидации аргументов срабатывала мгновенно при вызове, аргументы проверяют в обычной функции-обёртке, которая затем возвращает внутренний генератор."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` два потоковых примитива:\n\n"
                "1. **`iter_nonempty_lines(raw_text: str) -> Iterator[str]`**:\n"
                "   - Должна быть **настоящей генераторной функцией** (`inspect.isgeneratorfunction(iter_nonempty_lines) is True`).\n"
                "   - Итерируется по `raw_text.splitlines()`, обрезает пробелы (`.strip()`), пропускает пустые строки и строки-комментарии, начинающиеся с `'#'`.\n"
                "   - Лениво делает `yield` каждой очищенной строки.\n\n"
                "2. **`batch_stream(items: Iterable[T], batch_size: int) -> Iterator[list[T]]`**:\n"
                "   - Если `batch_size < 1`, немедленно (до начала итерации) выбрасывает `ValueError(\"batch_size must be >= 1\")`.\n"
                "   - Возвращает генератор (`inspect.isgenerator(...) is True`).\n"
                "   - Лениво группирует `items` (включая бесконечные итераторы!) в списки размером `batch_size`; последний неполный батч тоже отдаётся, если не пуст."
            ),
            "starter_code": '''from collections.abc import Iterable, Iterator
from typing import TypeVar

T = TypeVar("T")


def iter_nonempty_lines(raw_text: str) -> Iterator[str]:
    # Шаг 1: пройдись по строкам через for line in raw_text.splitlines():
    # Шаг 2: очисти строку cleaned = line.strip()
    # Шаг 3: пропусти пустые строки и комментарии (cleaned.startswith("#"))
    # Шаг 4: отдай очищенную строку через yield cleaned
    raise NotImplementedError


def batch_stream(items: Iterable[T], batch_size: int) -> Iterator[list[T]]:
    # Шаг 1: проверь if batch_size < 1: raise ValueError("batch_size must be >= 1") сразу здесь
    # Шаг 2: создай внутренний генератор def _generate() -> Iterator[list[T]]:
    # Шаг 3: собирай элементы в batch = [] и отдавай yield batch при len(batch) == batch_size (затем batch = [])
    # Шаг 4: после цикла отдай хвост if batch: yield batch, и верни _generate()
    raise NotImplementedError
''',
            "reference_solution": '''from collections.abc import Iterable, Iterator
from typing import TypeVar

T = TypeVar("T")


def iter_nonempty_lines(raw_text: str) -> Iterator[str]:
    for line in raw_text.splitlines():
        cleaned = line.strip()
        if not cleaned or cleaned.startswith("#"):
            continue
        yield cleaned


def batch_stream(items: Iterable[T], batch_size: int) -> Iterator[list[T]]:
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")

    def _generate() -> Iterator[list[T]]:
        batch: list[T] = []
        for item in items:
            batch.append(item)
            if len(batch) == batch_size:
                yield batch
                batch = []
        if batch:
            yield batch

    return _generate()
''',
            "test_code": '''import inspect
import itertools
import pytest

from solution import iter_nonempty_lines, batch_stream


def test_iter_nonempty_lines_is_lazy_generator():
    assert inspect.isgeneratorfunction(iter_nonempty_lines)
    raw = """
    # header comment
      first line  

      # another comment
    second line
    """
    gen = iter_nonempty_lines(raw)
    assert inspect.isgenerator(gen)
    assert next(gen) == "first line"
    assert next(gen) == "second line"
    with pytest.raises(StopIteration):
        next(gen)


def test_batch_stream_regular_and_remainder():
    gen = batch_stream([1, 2, 3, 4, 5], batch_size=2)
    assert inspect.isgenerator(gen)
    assert list(gen) == [[1, 2], [3, 4], [5]]
    assert list(batch_stream([], batch_size=3)) == []


def test_batch_stream_works_on_infinite_iterator():
    batches = batch_stream(itertools.count(10), batch_size=3)
    first_two = list(itertools.islice(batches, 2))
    assert first_two == [[10, 11, 12], [13, 14, 15]]


def test_batch_stream_eager_validation():
    with pytest.raises(ValueError):
        batch_stream([1, 2, 3], batch_size=0)
    with pytest.raises(ValueError):
        batch_stream([1, 2, 3], batch_size=-5)
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Валидация vs Generator",
                    "content": "В `iter_nonempty_lines` используй `yield` прямо внутри функции. В `batch_stream` проверь `if batch_size < 1: raise ValueError(...)` снаружи, а логику `yield` вынеси во внутреннюю функцию `_generate()`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Сбор батча в _generate()",
                    "content": "Накапливай элементы в `batch = []`. Как только `len(batch) == batch_size`, сделай `yield batch` и сбрось `batch = []` (создай новый список, не `clear()`, чтобы не затереть уже отданный!).",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Обработка хвоста",
                    "content": "После цикла `for item in items:` добавь `if batch: yield batch`, чтобы отдать последний неполный батч.",
                },
            ],
        },
        {
            "id": "m5-l4-closures-retry-decorator",
            "order": 4,
            "title": "Замыкания и кастомный @retry с Exponential Backoff",
            "lesson_type": "python",
            "xp": 140,
            "estimated_minutes": 25,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Closures & Parameterized Decorators\n\n"
                "Внешние API LLM и баз данных периодически возвращают `429 Rate Limit` или временные сетевые сбои. "
                "Декоратор с параметрами `@retry(...)` — это **трёхуровневая функция-замыкание (closure)**:\n"
                "1. Фабрика `retry(max_attempts, ...)` запоминает настройки в closure.\n"
                "2. `decorator(func)` принимает декорируемую функцию.\n"
                "3. `wrapper(*args, **kwargs)` исполняет логику повторов.\n\n"
                "#### Правила продакшена:\n"
                "- Всегда ставь `@functools.wraps(func)` на `wrapper`, иначе теряются `__name__`, `__doc__` и `__wrapped__` (ломает FastAPI и OpenAPI!).\n"
                "- **Exponential Backoff**: задержка после `attempt`-й неудачи (`0, 1, ...`) равна `base_delay * (2 ** attempt)`.\n"
                "- **Dependency Injection для времени**: принимай `sleep_fn=time.sleep`, чтобы unit-тесты проверяли задержки мгновенно без реального ожидания."
            ),
            "worked_example_markdown": (
                "### Шаг за шагом: как разворачивается 3-уровневый декоратор и считается backoff\n\n"
                "**1. Что происходит в момент `@retry(max_attempts=3, base_delay=0.5)` над `def call_api(x)`:**\n"
                "- Python сначала вызывает фабрику `retry(max_attempts=3, base_delay=0.5)` — она проверяет аргументы и возвращает функцию `decorator`.\n"
                "- Затем Python передаёт саму функцию в `decorator(call_api)`.\n"
                "- `decorator` создаёт `wrapper(*args, **kwargs)` с `@functools.wraps(call_api)` (чтобы `call_api.__name__` остался `'call_api'`, а не `'wrapper'`) и возвращает `wrapper`.\n\n"
                "**2. Трассировка попыток при `max_attempts=3, base_delay=0.5`:**\n"
                "| `attempt` | Вызов `func(...)` | Ошибка? | Последняя попытка? | Действие |\n"
                "| --- | --- | --- | --- | --- |\n"
                "| `0` | падает с `ValueError` | да | нет (`0 < 2`) | `sleep_fn(0.5 * 2**0)` = `0.5` сек |\n"
                "| `1` | падает с `ValueError` | да | нет (`1 < 2`) | `sleep_fn(0.5 * 2**1)` = `1.0` сек |\n"
                "| `2` | падает с `ValueError` | да | **да (`2 == 2`)** | **без `sleep_fn`**, сразу `raise` наружу! |\n\n"
                "> **Частая ошибка:** вызывать `sleep_fn` даже после самой последней неудачной попытки (вместо проверки `if attempt == max_attempts - 1: raise`) или забыть `@functools.wraps(func)`."
            ),
            "official_docs": {
                "title": "functools.wraps — Preserving Function Metadata",
                "url": "https://docs.python.org/3/library/functools.html#functools.wraps",
                "signature": "@functools.wraps(wrapped, assigned=WRAPPER_ASSIGNMENTS)",
                "ru_explanation": (
                    "Копирует `__name__`, `__doc__`, `__annotations__`, `__module__` и выставляет `__wrapped__` для интроспекции."
                ),
            },
            "notebook_prompt": {
                "note_number": "M5-04",
                "title": "3-Layer Decorator & Exponential Backoff Timeline",
                "what_to_draw": (
                    "Нарисуй 3 вложенные рамки (`retry` -> `decorator` -> `wrapper`) с указанием свободных переменных в closure, "
                    "и ось времени с попытками: `attempt 0 -> sleep(base*1) -> attempt 1 -> sleep(base*2) -> attempt 2`."
                ),
                "why_it_matters": (
                    "Понимание замыканий и `@wraps` нужно для создания любых декораторов кэширования, трейсинга, retry и auth в FastAPI/Agents."
                ),
            },
            "interview_trap": {
                "question": "Что ломается, если забыть `@functools.wraps(func)` в декораторе над эндпоинтом FastAPI или инструментом AI-агента?",
                "ideal_answer": (
                    "Имя функции станет `'wrapper'`, исчезнут `__doc__` и `__annotations__` (или `__wrapped__`). "
                    "FastAPI/Swagger перепутает имена маршрутов, pytest/логи покажут бесполезный `'wrapper'`, "
                    "а агент потеряет docstring инструмента, по которому LLM понимает, как его вызывать."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` фабрику декораторов:\n\n"
                "`retry(max_attempts: int = 3, base_delay: float = 0.5, exceptions: tuple[type[BaseException], ...] = (Exception,), sleep_fn: Callable[[float], None] = time.sleep)`\n\n"
                "**Требования и edge cases:**\n"
                "- Сразу при вызове `retry(...)` проверь `max_attempts >= 1` и `base_delay >= 0` — иначе выброси `ValueError`.\n"
                "- Используй `@functools.wraps(func)` на `wrapper`.\n"
                "- Вызывай `func(*args, **kwargs)` до `max_attempts` раз.\n"
                "- Если возникло исключение из кортежа `exceptions` и это **не последняя** попытка (индекс `attempt` от `0` до `max_attempts - 2`): "
                "вызови `sleep_fn(base_delay * (2 ** attempt))` и повтори попытку.\n"
                "- На последней попытке (или если исключение не входит в `exceptions`) пробрось исключение наверх без лишнего `sleep_fn`."
            ),
            "starter_code": '''from collections.abc import Callable
import functools
import time


def retry(
    max_attempts: int = 3,
    base_delay: float = 0.5,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
    sleep_fn: Callable[[float], None] = time.sleep,
):
    # Шаг 1: сразу проверь max_attempts < 1 и base_delay < 0 (выброси ValueError)
    # Шаг 2: определи def decorator(func): и внутри @functools.wraps(func) def wrapper(*args, **kwargs):
    # Шаг 3: в цикле for attempt in range(max_attempts): вызови return func(*args, **kwargs) внутри try
    # Шаг 4: в except exceptions: на последней попытке сделай raise, иначе sleep_fn(base_delay * (2 ** attempt))
    # Шаг 5: верни wrapper из decorator, а decorator — из retry
    raise NotImplementedError
''',
            "reference_solution": '''from collections.abc import Callable
import functools
import time


def retry(
    max_attempts: int = 3,
    base_delay: float = 0.5,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
    sleep_fn: Callable[[float], None] = time.sleep,
):
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")
    if base_delay < 0:
        raise ValueError("base_delay must be >= 0")

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions:
                    if attempt == max_attempts - 1:
                        raise
                    delay = base_delay * (2 ** attempt)
                    sleep_fn(delay)

        return wrapper

    return decorator
''',
            "test_code": '''import pytest
from solution import retry


def test_retry_succeeds_after_failures_with_exponential_backoff():
    sleeps: list[float] = []
    calls = 0

    @retry(max_attempts=4, base_delay=0.5, exceptions=(ValueError,), sleep_fn=sleeps.append)
    def fetch(x: int) -> int:
        """Fetch x."""
        nonlocal calls
        calls += 1
        if calls < 3:
            raise ValueError("rate limit")
        return x * 10

    assert fetch(3) == 30
    assert calls == 3
    assert sleeps == [0.5, 1.0]
    assert fetch.__name__ == "fetch"
    assert fetch.__doc__ == "Fetch x."
    assert hasattr(fetch, "__wrapped__")


def test_retry_exhausts_attempts_and_raises():
    sleeps: list[float] = []

    @retry(max_attempts=3, base_delay=0.1, exceptions=(RuntimeError,), sleep_fn=sleeps.append)
    def always_fails():
        raise RuntimeError("down")

    with pytest.raises(RuntimeError, match="down"):
        always_fails()
    assert sleeps == [pytest.approx(0.1), pytest.approx(0.2)]


def test_retry_does_not_catch_unlisted_exception():
    sleeps: list[float] = []

    @retry(max_attempts=3, base_delay=1.0, exceptions=(ValueError,), sleep_fn=sleeps.append)
    def key_err():
        raise KeyError("missing")

    with pytest.raises(KeyError):
        key_err()
    assert sleeps == []


def test_retry_validates_arguments():
    with pytest.raises(ValueError):
        retry(max_attempts=0)
    with pytest.raises(ValueError):
        retry(base_delay=-0.1)
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Структура 3-х функций",
                    "content": "`retry(...)` возвращает `decorator(func)`, а `decorator` возвращает `@functools.wraps(func)` над `wrapper(*args, **kwargs)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Цикл попыток и backoff",
                    "content": "Внутри `wrapper` запусти `for attempt in range(max_attempts):`, оберни `return func(*args, **kwargs)` в `try ... except exceptions:`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Проброс ошибки на последней попытке",
                    "content": "В `except exceptions:`: если `attempt == max_attempts - 1`, сделай голый `raise`; иначе `sleep_fn(base_delay * (2 ** attempt))`.",
                },
            ],
        },
        {
            "id": "m5-l5-pydantic-v2",
            "order": 5,
            "title": "Pydantic v2: Field, @field_validator и @model_validator",
            "lesson_type": "python",
            "xp": 140,
            "estimated_minutes": 25,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Pydantic v2 — контракт данных в AI-инженерии\n\n"
                "Весь современный Python AI-стек (FastAPI, Structured Outputs от LLM, MCP, RAG-инжестия) держится на **Pydantic v2** "
                "(ядро написано на Rust `pydantic-core`).\n\n"
                "#### 4 главных инструмента:\n"
                "1. **`Field(...)`**: ограничения на уровне поля (`min_length=1`, `ge=0`, `gt=0`, `default_factory=list`).\n"
                "2. **`@field_validator(..., mode=\"before\")`**: очищает и нормализует сырые данные **до** строгой проверки типов (например, `strip()` строк или `None -> []`).\n"
                "3. **`@field_validator(..., mode=\"after\")`**: проверяет уже приведённое значение (например, непустой текст после `strip()`).\n"
                "4. **`@model_validator(mode=\"after\")`**: кросс-полевая валидация, когда нужно сравнить два поля экземпляра `self` (например, `self.char_end > self.char_start`)."
            ),
            "worked_example_markdown": (
                "### Шаг за шагом: жизненный цикл валидации модели `RangeNote`\n\n"
                "Предположим, у нас есть модель с полями `title: str = Field(..., min_length=1)`, `tags: list[str] = Field(default_factory=list)`, `start: int`, `end: int`.\n\n"
                "**Входной словарь (грязный JSON):** `{\"title\": \"  Intro  \", \"tags\": None, \"start\": 10, \"end\": 5}`\n\n"
                "1. **Фаза 1 (`@field_validator(..., mode=\"before\")`)**:\n"
                "   - `title`: `\"  Intro  \".strip()` превращается в `\"Intro\"`.\n"
                "   - `tags`: `None` превращается в `[]` (если не обработать `None` в `mode='before'`, Pydantic отклонит `None` для поля `list[str]`).\n"
                "2. **Фаза 2 (проверка типов и `Field(...)`)**:\n"
                "   - `\"Intro\"` имеет длину `5 >= 1` (ок! А если бы пришло `\"   \"`, после `.strip()` стало бы `\"\"` и `min_length=1` сразу отклонил бы строку!).\n"
                "   - `start = 10`, `end = 5` — оба `int` (ок).\n"
                "3. **Фаза 3 (`@model_validator(mode=\"after\")`)**:\n"
                "   - Проверяет связь двух полей на `self`: `if self.end <= self.start: raise ValueError(...)`.\n"
                "   - `5 <= 10` → выбрасывается `ValidationError`!\n\n"
                "> **Частая ошибка:** забыть `@classmethod` над `@field_validator` или забыть `return self` в конце `@model_validator(mode='after')` (тогда экземпляр превратится в `None`)."
            ),
            "official_docs": {
                "title": "Pydantic v2 Validators Documentation",
                "url": "https://docs.pydantic.dev/latest/concepts/validators/",
                "signature": "@field_validator('field', mode='before'|'after')  |  @model_validator(mode='after')",
                "ru_explanation": (
                    "В Pydantic v2 `@field_validator` должен быть `@classmethod`, а `@model_validator(mode='after')` — обычным методом экземпляра `self`, возвращающим `self`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M5-05",
                "title": "Pydantic v2 Validation Lifecycle",
                "what_to_draw": (
                    "Нарисуй конвейер валидации: `raw dict -> field_validator(before) -> Type Coercion + Field constraints "
                    "-> field_validator(after) -> model_validator(after) -> Valid Model | ValidationError`."
                ),
                "why_it_matters": (
                    "Понимание порядка фаз спасает от падений при парсинге грязного JSON от LLM и неверных кросс-полевых проверках."
                ),
            },
            "interview_trap": {
                "question": "В чём разница между `mode='before'` и `mode='after'` в `@field_validator` и почему для списка по умолчанию пишут `Field(default_factory=list)`?",
                "ideal_answer": (
                    "`mode='before'` получает сырое значение до приведения типов (например, может принять `None` или строку с пробелами и преобразовать их), "
                    "а `mode='after'` получает уже провалидированный тип. `Field(default_factory=list)` создаёт новый список для каждого экземпляра модели, исключая разделяемый мутабельный объект."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` модель **`DocumentChunk(BaseModel)`** и функцию **`parse_chunks`**:\n\n"
                "1. **`DocumentChunk(BaseModel)`**:\n"
                "   - `doc_id: str` — строка; пробелы по краям обрезаются, после обрезки не может быть пустой (`min_length=1` или проверка).\n"
                "   - `chunk_index: int` — `>= 0` (`Field(..., ge=0)`).\n"
                "   - `text: str` — строка; пробелы по краям обрезаются, после обрезки не может быть пустой (`ValueError`).\n"
                "   - `token_count: int` — `> 0` (`Field(..., gt=0)`).\n"
                "   - `char_start: int` — `>= 0` (`Field(..., ge=0)`).\n"
                "   - `char_end: int` — `> 0` (`Field(..., gt=0)`).\n"
                "   - `tags: list[str] = Field(default_factory=list)` — нормализуется: если `None`, превращается в `[]`; каждый тег `.strip().lower()`, пустые удаляются, дубликаты убираются с сохранением порядка.\n"
                "   - `@model_validator(mode=\"after\")`: проверяет `self.char_end > self.char_start`, иначе выбрасывает `ValueError(\"char_end must be greater than char_start\")`.\n\n"
                "2. **`parse_chunks(raw_items: list[dict]) -> tuple[list[DocumentChunk], list[dict]]`**:\n"
                "   - Проходит по `raw_items` с индексом `idx`, вызывает `DocumentChunk.model_validate(item)`.\n"
                "   - Возвращает `(valid_chunks, errors)`, где каждая ошибка имеет формат `{\"index\": idx, \"error\": str(exc)}`."
            ),
            "starter_code": '''from typing import Any
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator


class DocumentChunk(BaseModel):
    # Шаг 1: опиши поля doc_id, chunk_index, text, token_count, char_start, char_end, tags с ограничениями Field(...)
    # Шаг 2: добавь @field_validator("doc_id", "text", mode="before") для .strip() и @field_validator("tags", mode="before")
    # Шаг 3: добавь @model_validator(mode="after") для проверки self.char_end > self.char_start (и не забудь return self!)
    doc_id: str


def parse_chunks(raw_items: list[dict[str, Any]]) -> tuple[list[DocumentChunk], list[dict[str, Any]]]:
    # Шаг 1: создай списки valid и errors
    # Шаг 2: перебери enumerate(raw_items) и вызови DocumentChunk.model_validate(item) внутри try/except ValidationError
    # Шаг 3: верни (valid, errors)
    raise NotImplementedError
''',
            "reference_solution": '''from typing import Any
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator


class DocumentChunk(BaseModel):
    doc_id: str = Field(..., min_length=1)
    chunk_index: int = Field(..., ge=0)
    text: str = Field(..., min_length=1)
    token_count: int = Field(..., gt=0)
    char_start: int = Field(..., ge=0)
    char_end: int = Field(..., gt=0)
    tags: list[str] = Field(default_factory=list)

    @field_validator("doc_id", "text", mode="before")
    @classmethod
    def strip_text_fields(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("tags", mode="before")
    @classmethod
    def normalize_tags(cls, value: Any) -> Any:
        if value is None:
            return []
        if not isinstance(value, list):
            return value
        seen: set[str] = set()
        cleaned: list[str] = []
        for item in value:
            if not isinstance(item, str):
                raise ValueError("Each tag must be a string")
            norm = item.strip().lower()
            if norm and norm not in seen:
                seen.add(norm)
                cleaned.append(norm)
        return cleaned

    @model_validator(mode="after")
    def validate_char_span(self) -> "DocumentChunk":
        if self.char_end <= self.char_start:
            raise ValueError("char_end must be greater than char_start")
        return self


def parse_chunks(raw_items: list[dict[str, Any]]) -> tuple[list[DocumentChunk], list[dict[str, Any]]]:
    valid: list[DocumentChunk] = []
    errors: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_items):
        try:
            valid.append(DocumentChunk.model_validate(item))
        except ValidationError as exc:
            errors.append({"index": idx, "error": str(exc)})
    return valid, errors
''',
            "test_code": '''import pytest
from pydantic import ValidationError

from solution import DocumentChunk, parse_chunks


def test_document_chunk_normalizes_text_and_tags():
    c = DocumentChunk(
        doc_id="  doc-1 ",
        chunk_index=0,
        text="  Hello world  ",
        token_count=2,
        char_start=0,
        char_end=11,
        tags=["  AI ", "Python", "ai", "   ", "RAG"],
    )
    assert c.doc_id == "doc-1"
    assert c.text == "Hello world"
    assert c.tags == ["ai", "python", "rag"]

    c_none = DocumentChunk(
        doc_id="doc-2",
        chunk_index=1,
        text="abc",
        token_count=1,
        char_start=0,
        char_end=3,
        tags=None,
    )
    assert c_none.tags == []


def test_document_chunk_rejects_blank_strings_and_bad_numbers():
    with pytest.raises(ValidationError):
        DocumentChunk(doc_id="   ", chunk_index=0, text="hi", token_count=1, char_start=0, char_end=2)
    with pytest.raises(ValidationError):
        DocumentChunk(doc_id="d1", chunk_index=-1, text="hi", token_count=1, char_start=0, char_end=2)
    with pytest.raises(ValidationError):
        DocumentChunk(doc_id="d1", chunk_index=0, text="  ", token_count=1, char_start=0, char_end=2)
    with pytest.raises(ValidationError):
        DocumentChunk(doc_id="d1", chunk_index=0, text="hi", token_count=0, char_start=0, char_end=2)


def test_document_chunk_model_validator_char_span():
    with pytest.raises(ValidationError, match="char_end"):
        DocumentChunk(doc_id="d1", chunk_index=0, text="hi", token_count=1, char_start=10, char_end=10)
    with pytest.raises(ValidationError):
        DocumentChunk(doc_id="d1", chunk_index=0, text="hi", token_count=1, char_start=15, char_end=5)


def test_parse_chunks_splits_valid_and_errors():
    items = [
        {"doc_id": "d1", "chunk_index": 0, "text": "ok", "token_count": 1, "char_start": 0, "char_end": 2},
        {"doc_id": "d2", "chunk_index": 0, "text": "bad span", "token_count": 2, "char_start": 5, "char_end": 2},
        {"doc_id": "d3", "chunk_index": 1, "text": "ok2", "token_count": 1, "char_start": 2, "char_end": 5},
    ]
    valid, errors = parse_chunks(items)
    assert len(valid) == 2
    assert [v.doc_id for v in valid] == ["d1", "d3"]
    assert len(errors) == 1
    assert errors[0]["index"] == 1
    assert "error" in errors[0]
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Обрезка пробелов до проверки min_length",
                    "content": "Используй `@field_validator('doc_id', 'text', mode='before')` — тогда `.strip()` выполнится ДО проверки `Field(..., min_length=1)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Нормализация tags и @model_validator",
                    "content": "В `@field_validator('tags', mode='before')` обработай `None -> []`, приведи строки к `strip().lower()`, отфильтруй пустые и дедуплицируй через `set`. В `@model_validator(mode='after')` проверь `if self.char_end <= self.char_start: raise ValueError(...)`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "parse_chunks",
                    "content": "В `parse_chunks` оборачивай `DocumentChunk.model_validate(item)` в `try ... except ValidationError as exc:` и складывай `{'index': idx, 'error': str(exc)}`.",
                },
            ],
        },
        {
            "id": "m5-l6-context-managers",
            "order": 6,
            "title": "Контекстные менеджеры (__enter__/__exit__ и @contextmanager)",
            "lesson_type": "python",
            "xp": 130,
            "estimated_minutes": 20,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Гарантированный cleanup ресурсов при любых ошибках\n\n"
                "Контекстный менеджер (`with ... as ...`) гарантирует освобождение соединений с БД, файлов и снятие метрик, "
                "даже если внутри блока вылетело исключение.\n\n"
                "#### Два способа реализации:\n"
                "1. **Протокол класса**: `__enter__(self)` возвращает ресурс; `__exit__(self, exc_type, exc_val, exc_tb)` выполняется **всегда** при выходе. "
                "Если `__exit__` возвращает `False` (или `None`), исключение пробрасывается дальше; если `True` — подавляется (опасно без веской причины!).\n"
                "2. **`@contextlib.contextmanager`**: превращает генератор с одним `yield` в контекстный менеджер. "
                "Всё до `yield` — аналог `__enter__`, блок **`finally:`** после `yield` — гарантированный `__exit__`!"
            ),
            "worked_example_markdown": (
                "### Шаг за шагом: что происходит внутри `with ... as ...` при ошибке и без неё\n\n"
                "**Сценарий А (обычный выход из `with`):**\n"
                "1. Вход в `with Box() as b:` вызывает `b = Box.__enter__()`.\n"
                "2. Тело блока `with` выполняется без ошибок.\n"
                "3. На выходе Python автоматически вызывает `__exit__(None, None, None)` — `exc_val is None`.\n\n"
                "**Сценарий Б (внутри `with` выброшена ошибка `raise KeyError(\"x\")`):**\n"
                "1. `__enter__()` отрабатывает, код доходит до `raise KeyError(\"x\")`.\n"
                "2. Python перехватывает ошибку и передаёт её в `__exit__(KeyError, KeyError('x'), tb)` (`exc_val is not None`!).\n"
                "3. Если `__exit__` возвращает `False` → ресурс закрывается, а `KeyError(\"x\")` летит дальше наружу.\n"
                "4. Если `__exit__` вернёт `True` → ошибка тихо «проглотится»!\n\n"
                "**Как то же самое работает с `@contextmanager`:**\n"
                "```python\n"
                "@contextmanager\n"
                "def track_step(name: str):\n"
                "    print(\"start\", name)      # аналог __enter__\n"
                "    try:\n"
                "        yield name            # передаёт управление в тело with\n"
                "    finally:\n"
                "        print(\"finish\", name) # выполнится даже при ошибке внутри with!\n"
                "```\n\n"
                "> **Частая ошибка:** написать код очистки после `yield` без `try ... finally:` — тогда при исключении внутри `with` очистка просто не запустится."
            ),
            "official_docs": {
                "title": "contextlib.contextmanager & With Statement Context Managers",
                "url": "https://docs.python.org/3/library/contextlib.html#contextlib.contextmanager",
                "signature": "@contextlib.contextmanager  |  __exit__(self, exc_type, exc_val, exc_tb) -> bool",
                "ru_explanation": (
                    "Если внутри `with` происходит исключение, `contextmanager` передаёт его в точку `yield`, поэтому очистка ресурсов обязана находиться в `try: yield ... finally:`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M5-06",
                "title": "Context Manager Control Flow (Normal vs Exception)",
                "what_to_draw": (
                    "Нарисуй 2 ветки выхода из `with` блока: обычная (`__enter__ -> body -> __exit__(None, None, None)`) "
                    "и аварийная (`__enter__ -> body raises E -> __exit__(type(E), E, tb) -> False -> propagate E`)."
                ),
                "why_it_matters": (
                    "Утечка DB-транзакций или открытых сокетов в production происходит именно тогда, когда cleanup не завёрнут в `finally` / `__exit__`."
                ),
            },
            "interview_trap": {
                "question": "Что случится, если в `@contextmanager` не обернуть `yield` в `try ... finally`, а код внутри `with`-блока выбросит исключение?",
                "ideal_answer": (
                    "Python пробросит исключение внутрь генератора прямо в строку `yield`. Код после `yield` без `finally:` вообще НЕ выполнится — "
                    "соединение с БД останется открытым или метрика не запишется."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` два контекстных менеджера:\n\n"
                "1. **`class IngestionSession`** (протокол `__enter__` / `__exit__`):\n"
                "   - `__init__(self, name: str)`: инициализирует `self.name = name`, `self.closed: bool = False`, "
                "`self.error: BaseException | None = None`, `self.events: list[str] = []`.\n"
                "   - `__enter__(self) -> IngestionSession`: добавляет `\"enter\"` в `self.events`, возвращает `self`.\n"
                "   - `__exit__(self, exc_type, exc_val, exc_tb) -> bool`: устанавливает `self.closed = True`; "
                "если `exc_val is not None`, записывает `self.error = exc_val` и добавляет `\"error\"` в `self.events`; "
                "всегда добавляет `\"exit\"` в `self.events`; возвращает `False` (никогда не глушит исключения).\n\n"
                "2. **`@contextmanager def timed_stage(stage_name: str, metrics: dict[str, float], clock_fn: Callable[[], float] = time.perf_counter)`**:\n"
                "   - Засекает `start = clock_fn()`.\n"
                "   - Делает `yield stage_name` внутри `try:`.\n"
                "   - В `finally:` записывает `metrics[stage_name] = clock_fn() - start` (даже если внутри `with` возникла ошибка)."
            ),
            "starter_code": '''from collections.abc import Callable, Iterator
from contextlib import contextmanager
import time


class IngestionSession:
    def __init__(self, name: str) -> None:
        self.name = name
        self.closed: bool = False
        self.error: BaseException | None = None
        self.events: list[str] = []

    def __enter__(self) -> "IngestionSession":
        # Шаг 1: добавь "enter" в self.events и верни self
        raise NotImplementedError

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        # Шаг 1: установи self.closed = True
        # Шаг 2: если exc_val is not None, запиши self.error = exc_val и добавь "error" в self.events
        # Шаг 3: добавь "exit" в self.events и верни False (чтобы исключение не подавлялось)
        raise NotImplementedError


@contextmanager
def timed_stage(
    stage_name: str,
    metrics: dict[str, float],
    clock_fn: Callable[[], float] = time.perf_counter,
) -> Iterator[str]:
    # Шаг 1: засеки start = clock_fn()
    # Шаг 2: внутри try сделай yield stage_name
    # Шаг 3: в finally запиши metrics[stage_name] = clock_fn() - start
    raise NotImplementedError
''',
            "reference_solution": '''from collections.abc import Callable, Iterator
from contextlib import contextmanager
import time


class IngestionSession:
    def __init__(self, name: str) -> None:
        self.name = name
        self.closed: bool = False
        self.error: BaseException | None = None
        self.events: list[str] = []

    def __enter__(self) -> "IngestionSession":
        self.events.append("enter")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        self.closed = True
        if exc_val is not None:
            self.error = exc_val
            self.events.append("error")
        self.events.append("exit")
        return False


@contextmanager
def timed_stage(
    stage_name: str,
    metrics: dict[str, float],
    clock_fn: Callable[[], float] = time.perf_counter,
) -> Iterator[str]:
    start = clock_fn()
    try:
        yield stage_name
    finally:
        metrics[stage_name] = clock_fn() - start
''',
            "test_code": '''import pytest
from solution import IngestionSession, timed_stage


def test_ingestion_session_normal_exit():
    with IngestionSession("batch-1") as sess:
        assert sess.name == "batch-1"
        assert sess.closed is False

    assert sess.closed is True
    assert sess.error is None
    assert sess.events == ["enter", "exit"]


def test_ingestion_session_exception_not_suppressed():
    sess = IngestionSession("batch-err")
    with pytest.raises(ValueError, match="bad payload"):
        with sess:
            raise ValueError("bad payload")

    assert sess.closed is True
    assert isinstance(sess.error, ValueError)
    assert sess.events == ["enter", "error", "exit"]


def test_timed_stage_records_elapsed_on_success():
    ticks = iter([100.0, 103.5])
    metrics: dict[str, float] = {}

    with timed_stage("chunking", metrics, clock_fn=lambda: next(ticks)) as name:
        assert name == "chunking"

    assert metrics["chunking"] == pytest.approx(3.5)


def test_timed_stage_records_elapsed_on_exception():
    ticks = iter([5.0, 6.25])
    metrics: dict[str, float] = {}

    with pytest.raises(RuntimeError):
        with timed_stage("embedding", metrics, clock_fn=lambda: next(ticks)):
            raise RuntimeError("api error")

    assert metrics["embedding"] == pytest.approx(1.25)
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Возвращаемое значение __exit__",
                    "content": "Чтобы исключение НЕ подавлялось, `__exit__` должен вернуть `False`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Логика __exit__ и try/finally",
                    "content": "В `__exit__` всегда выставляй `self.closed = True`, проверяй `if exc_val is not None:` для `self.error` и события `'error'`, затем добавь `'exit'`. В `timed_stage` оберни `yield stage_name` в `try ... finally:`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Точная реализация timed_stage",
                    "content": "`start = clock_fn()`, затем `try: yield stage_name`, затем `finally: metrics[stage_name] = clock_fn() - start`.",
                },
            ],
        },
        {
            "id": "m5-l7-oop-abc-protocol",
            "order": 7,
            "title": "ООП в продакшене: super(), ABC (@abstractmethod) и typing.Protocol",
            "lesson_type": "python",
            "xp": 135,
            "estimated_minutes": 18,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Номинальное наследование (`abc.ABC`) vs Структурная типизация (`typing.Protocol`)\n\n"
                "В коммерческом Python-бэкенде компоненты пайплайна (парсеры чанков, клиенты эмбеддингов, реранкеры) "
                "проектируют через чёткие контракты, чтобы бизнес-логика не зависела от конкретного вендора:\n\n"
                "1. **`abc.ABC` + `@abstractmethod` + `super()` (Номинальное наследование и Template Method)**:\n"
                "   - Используй, когда у семейства классов есть **общее состояние и общая логика** (например, валидация `source` и счётчик `processed_count` в базовом `BaseChunkProcessor.process()`), "
                "а отличается только конкретный шаг `transform(text)`.\n"
                "   - Python запретит создать экземпляр `BaseChunkProcessor` или наследника, забывшего реализовать `@abstractmethod`, выбросив `TypeError` сразу при инициализации.\n"
                "   - Вызов `super().__init__(source)` делегирует инициализацию базовых полей родителю по цепочке MRO (Method Resolution Order).\n\n"
                "2. **`typing.Protocol` + `@runtime_checkable` (Структурная типизация / Static Duck Typing)**:\n"
                "   - Используй на границах сервисов, когда нужно принимать **любой объект с нужным методом** (например, `OpenAIEmbedder`, `LocalGGUFEmbedder` или тестовый стаб `FakeEmbedder`) **без принудительного наследования** от общего базового класса.\n"
                "   - Декоратор `@runtime_checkable` позволяет проверять соответствие протоколу в рантайме через `isinstance(obj, EmbedderProtocol)`."
            ),
            "worked_example_markdown": (
                "### Шаг за шагом: `ABC` + `super()` для общей логики и `Protocol` для слабой связности\n\n"
                "**1. Как работает связка `BaseChunkProcessor(ABC)` + `super()`:**\n"
                "```python\n"
                "class BaseFormatter(ABC):\n"
                "    def __init__(self, prefix: str) -> None:\n"
                "        self.prefix = prefix.strip()\n"
                "        self.calls = 0\n\n"
                "    @abstractmethod\n"
                "    def format_body(self, text: str) -> str: ...\n\n"
                "    def run(self, text: str) -> str:\n"
                "        self.calls += 1\n"
                "        return f\"{self.prefix}:{self.format_body(text)}\"\n"
                "```\n"
                "- Попытка вызвать `BaseFormatter(\"doc\")` → `TypeError: Can't instantiate abstract class`.\n"
                "- В наследнике `UpperFormatter(BaseFormatter)` вызываем `super().__init__(prefix)` и реализуем `format_body` → `run(\"hi\")` увеличивает `self.calls` до `1` и возвращает `\"doc:HI\"`.\n\n"
                "**2. Как `@runtime_checkable Protocol` принимает чужой класс без наследования:**\n"
                "```python\n"
                "@runtime_checkable\n"
                "class TokenizerProtocol(Protocol):\n"
                "    def count(self, text: str) -> int: ...\n\n"
                "class WordSpaceCounter:  # НЕ наследуется от TokenizerProtocol!\n"
                "    def count(self, text: str) -> int:\n"
                "        return len(text.split())\n"
                "```\n"
                "- `isinstance(WordSpaceCounter(), TokenizerProtocol)` → **`True`** (метод `count` присутствует!).\n"
                "- `isinstance(object(), TokenizerProtocol)` → **`False`** (метода `count` нет → можно выбросить понятный `TypeError`).\n\n"
                "> **Частая ошибка:** забыть вызвать `super().__init__(...)` в `__init__` подкласса (тогда поля родителя `self.source` и `self.processed_count` вообще не создадутся и упадут с `AttributeError`) или забыть `@runtime_checkable` перед `Protocol` (тогда `isinstance` выбросит `TypeError`!)."
            ),
            "official_docs": {
                "title": "Python Docs — abc.ABC & typing.Protocol (PEP 544)",
                "url": "https://docs.python.org/3/library/typing.html#typing.Protocol",
                "signature": "class Base(ABC): @abstractmethod ...  |  @runtime_checkable class P(Protocol): ...",
                "ru_explanation": (
                    "`abc.ABC` задаёт номинальный контракт с общим кодом через наследование, а `typing.Protocol` (PEP 544) — структурный контракт по наличию методов (duck typing) без общей иерархии классов."
                ),
            },
            "notebook_prompt": {
                "note_number": "M5-07",
                "title": "Nominal ABC + super() vs Structural typing.Protocol",
                "what_to_draw": (
                    "Нарисуй слева дерево наследования `BaseChunkProcessor(ABC) <-- NormalizeChunkProcessor` (стрелка `super().__init__` + шаблонный метод `process -> transform`), "
                    "а справа `EmbedderProtocol` со штриховой стрелкой `matches shape: .embed(text)` к независимому классу `HashEmbedder` без наследования."
                ),
                "why_it_matters": (
                    "На собеседованиях Strong Junior и Middle постоянно спрашивают, когда выбрать `ABC`, а когда `Protocol`, и как тестировать внешние LLM/Embedding клиенты без жёсткой связности."
                ),
            },
            "interview_trap": {
                "question": "В чём разница между `abc.ABC` и `typing.Protocol`, и какое ограничение есть у `@runtime_checkable` при вызове `isinstance()`?",
                "ideal_answer": (
                    "`ABC` требует явного наследования (номинальная типизация) и удобен для переиспользования общего кода/состояния через `super()`. "
                    "`Protocol` проверяет структуру объекта (наличие методов/атрибутов) без наследования. "
                    "В рантайме `@runtime_checkable` с `isinstance()` проверяет только **наличие** атрибутов/методов по имени, но НЕ валидирует типы их аргументов и возвращаемого значения (сигнатуры проверяет статический тайпчекер `mypy`/`pyright`)."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` архитектуру обработки и векторизации чанков на базе `ABC`, `super()` и `Protocol`:\n\n"
                "1. **`class BaseChunkProcessor(ABC)`**:\n"
                "   - `__init__(self, source: str) -> None`: очищает `cleaned = source.strip()`; если строка пуста — выбрасывает `ValueError(\"source must not be empty\")`; сохраняет `self.source: str = cleaned` и `self.processed_count: int = 0`.\n"
                "   - `@abstractmethod def transform(self, text: str) -> str`: абстрактный метод очистки текста.\n"
                "   - `def process(self, text: str) -> dict[str, Any]`: увеличивает `self.processed_count += 1`, вызывает `cleaned_text = self.transform(text)` и возвращает `{\"source\": self.source, \"seq\": self.processed_count, \"text\": cleaned_text}`.\n\n"
                "2. **`class NormalizeChunkProcessor(BaseChunkProcessor)`**:\n"
                "   - `__init__(self, source: str, *, lowercase: bool = True) -> None`: вызывает `super().__init__(source)` и сохраняет `self.lowercase = lowercase`.\n"
                "   - `def transform(self, text: str) -> str`: схлопывает любые пробельные последовательности в одиночные пробелы (`\" \".join(text.split())`), и если `self.lowercase` равно `True` — переводит строку в нижний регистр (`.lower()`).\n\n"
                "3. **`@runtime_checkable class EmbedderProtocol(Protocol)`**:\n"
                "   - Описывает структурный интерфейс с методом `def embed(self, text: str) -> list[float]: ...`.\n\n"
                "4. **`def run_embed_pipeline(processor: BaseChunkProcessor, embedder: EmbedderProtocol, texts: list[str]) -> list[dict[str, Any]]`**:\n"
                "   - Проверяет `isinstance(processor, BaseChunkProcessor)` и `isinstance(embedder, EmbedderProtocol)` — если любой из объектов не соответствует своему контракту, выбрасывает `TypeError`.\n"
                "   - Для каждого элемента `raw` в `texts` вызывает `item = processor.process(raw)` и `vector = embedder.embed(item[\"text\"])`, возвращая список словарей вида:\n"
                "     `{\"source\": item[\"source\"], \"seq\": item[\"seq\"], \"text\": item[\"text\"], \"vector\": vector}`."
            ),
            "starter_code": '''from abc import ABC, abstractmethod
from typing import Any, Protocol, runtime_checkable


class BaseChunkProcessor(ABC):
    def __init__(self, source: str) -> None:
        # Шаг 1: очисти source.strip(), проверь на пустоту (ValueError) и сохрани self.source и self.processed_count = 0
        raise NotImplementedError

    # Шаг 2: объяви @abstractmethod def transform(self, text: str) -> str

    def process(self, text: str) -> dict[str, Any]:
        # Шаг 3: увеличь self.processed_count += 1, вызови self.transform(text) и верни словарь {"source", "seq", "text"}
        raise NotImplementedError


class NormalizeChunkProcessor(BaseChunkProcessor):
    def __init__(self, source: str, *, lowercase: bool = True) -> None:
        # Шаг 1: вызови super().__init__(source) и сохрани self.lowercase = lowercase
        raise NotImplementedError

    def transform(self, text: str) -> str:
        # Шаг 2: схлопни пробелы через " ".join(text.split()) и примени .lower() при self.lowercase
        raise NotImplementedError


@runtime_checkable
class EmbedderProtocol(Protocol):
    # Шаг 1: опиши сигнатуру метода embed(self, text: str) -> list[float]
    pass


def run_embed_pipeline(
    processor: BaseChunkProcessor,
    embedder: EmbedderProtocol,
    texts: list[str],
) -> list[dict[str, Any]]:
    # Шаг 1: проверь isinstance(processor, BaseChunkProcessor) и isinstance(embedder, EmbedderProtocol), иначе TypeError
    # Шаг 2: прогони каждый текст через processor.process(raw) и embedder.embed(...), собрав итоговый список словарей
    raise NotImplementedError
''',
            "reference_solution": '''from abc import ABC, abstractmethod
from typing import Any, Protocol, runtime_checkable


class BaseChunkProcessor(ABC):
    def __init__(self, source: str) -> None:
        cleaned = source.strip()
        if not cleaned:
            raise ValueError("source must not be empty")
        self.source: str = cleaned
        self.processed_count: int = 0

    @abstractmethod
    def transform(self, text: str) -> str:
        """Transform raw chunk text."""

    def process(self, text: str) -> dict[str, Any]:
        self.processed_count += 1
        cleaned_text = self.transform(text)
        return {
            "source": self.source,
            "seq": self.processed_count,
            "text": cleaned_text,
        }


class NormalizeChunkProcessor(BaseChunkProcessor):
    def __init__(self, source: str, *, lowercase: bool = True) -> None:
        super().__init__(source)
        self.lowercase = lowercase

    def transform(self, text: str) -> str:
        collapsed = " ".join(text.split())
        return collapsed.lower() if self.lowercase else collapsed


@runtime_checkable
class EmbedderProtocol(Protocol):
    def embed(self, text: str) -> list[float]:
        ...


def run_embed_pipeline(
    processor: BaseChunkProcessor,
    embedder: EmbedderProtocol,
    texts: list[str],
) -> list[dict[str, Any]]:
    if not isinstance(processor, BaseChunkProcessor):
        raise TypeError("processor must inherit from BaseChunkProcessor")
    if not isinstance(embedder, EmbedderProtocol):
        raise TypeError("embedder must satisfy EmbedderProtocol")

    results: list[dict[str, Any]] = []
    for raw in texts:
        item = processor.process(raw)
        vec = embedder.embed(item["text"])
        results.append(
            {
                "source": item["source"],
                "seq": item["seq"],
                "text": item["text"],
                "vector": vec,
            }
        )
    return results
''',
            "test_code": '''import pytest
from solution import (
    BaseChunkProcessor,
    EmbedderProtocol,
    NormalizeChunkProcessor,
    run_embed_pipeline,
)


def test_abc_blocks_direct_and_incomplete_instantiation():
    with pytest.raises(TypeError):
        BaseChunkProcessor("docs.md")  # type: ignore[abstract]

    class IncompleteProcessor(BaseChunkProcessor):
        pass

    with pytest.raises(TypeError):
        IncompleteProcessor("docs.md")  # type: ignore[abstract]


def test_normalize_processor_uses_super_and_counts():
    with pytest.raises(ValueError):
        NormalizeChunkProcessor("   ")

    proc = NormalizeChunkProcessor("  handbook.md  ", lowercase=True)
    assert isinstance(proc, BaseChunkProcessor)
    assert proc.source == "handbook.md"
    assert proc.processed_count == 0

    r1 = proc.process("  Hello   RAG \\n World  ")
    assert r1 == {"source": "handbook.md", "seq": 1, "text": "hello rag world"}
    assert proc.processed_count == 1

    proc_case = NormalizeChunkProcessor("spec.md", lowercase=False)
    assert proc_case.process("  Fast   API ")["text"] == "Fast API"


def test_duck_typed_embedder_matches_protocol_without_inheritance():
    class DuckEmbedder:
        def embed(self, text: str) -> list[float]:
            return [float(len(text)), float(len(text.split()))]

    duck = DuckEmbedder()
    assert EmbedderProtocol not in DuckEmbedder.__mro__
    assert isinstance(duck, EmbedderProtocol)

    proc = NormalizeChunkProcessor("kb.md")
    out = run_embed_pipeline(proc, duck, ["  Alpha   Beta ", "Gamma"])
    assert out == [
        {"source": "kb.md", "seq": 1, "text": "alpha beta", "vector": [10.0, 2.0]},
        {"source": "kb.md", "seq": 2, "text": "gamma", "vector": [5.0, 1.0]},
    ]
    assert proc.processed_count == 2


def test_pipeline_rejects_invalid_embedder_or_processor():
    class BrokenEmbedder:
        def encode(self, text: str) -> list[float]:
            return [1.0]

    proc = NormalizeChunkProcessor("kb.md")
    with pytest.raises(TypeError):
        run_embed_pipeline(proc, BrokenEmbedder(), ["hi"])  # type: ignore[arg-type]

    class FakeProc:
        def process(self, text: str):
            return {"source": "x", "seq": 1, "text": text}

    class OkEmbedder:
        def embed(self, text: str) -> list[float]:
            return [1.0]

    with pytest.raises(TypeError):
        run_embed_pipeline(FakeProc(), OkEmbedder(), ["hi"])  # type: ignore[arg-type]
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Абстрактный метод и super().__init__",
                    "content": "В `BaseChunkProcessor` пометь `transform` декоратором `@abstractmethod`. В `NormalizeChunkProcessor.__init__` обязательно вызови `super().__init__(source)` первой строкой.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Структурный контракт @runtime_checkable Protocol",
                    "content": "В `EmbedderProtocol(Protocol)` объяви метод `def embed(self, text: str) -> list[float]: ...` (вместо пустого `pass`, иначе `isinstance` примет любой объект!).",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Проверка контрактов в run_embed_pipeline",
                    "content": "Проверь `if not isinstance(processor, BaseChunkProcessor) or not isinstance(embedder, EmbedderProtocol): raise TypeError(...)`, затем в цикле вызывай `item = processor.process(raw)` и `embedder.embed(item['text'])`.",
                },
            ],
        },
    ],
}
