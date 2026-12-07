"""Module 1: Core Python, Memory Model, Decorators, Pydantic v2 & Context Managers."""

MODULE: dict = {
    "id": "m1-python-core",
    "order": 1,
    "code": "M1",
    "title": "Core Python & Pydantic v2",
    "subtitle": "Ссылки, мутабельность, генераторы, замыкания, Pydantic v2 и контекстные менеджеры — фундамент надёжного бэкенда.",
    "grade_unlocked": "L1: Core Python Developer",
    "skills": [
        "Mutability & Hashing",
        "Generators & Lazy Streaming",
        "Closures & Retry Decorators",
        "Pydantic v2 Validation",
        "Context Managers",
    ],
    "ai_setup_required": "none",
    "boss": {
        "id": "boss-m1",
        "title": "NexusAI Stage 1: Chunk Parser, Pydantic Schemas & Retry Wrapper",
        "workspace_dir": "student_workspace/nexus_ai/stage_1_core",
        "xp_reward": 300,
        "deliverables": ["schemas.py", "parser.py", "retry.py"],
        "description_markdown": (
            "### Миссия Stage 1 — Ядро инжестии NexusAI\n\n"
            "Ты строишь первый этап реального пайплайна **NexusAI**: модуль надёжного разбиения документов "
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
            "id": "m1-l1-mutability-hashing",
            "order": 1,
            "title": "Мутабельность, Identity vs Equality и Custom Hash",
            "lesson_type": "python",
            "xp": 110,
            "estimated_minutes": 20,
            "theory_markdown": (
                "### Модель памяти Python: ссылки, а не коробки\n\n"
                "Переменная в Python — это **reference** (ярлык) на объект в куче. "
                "Оператор `is` сравнивает **identity** (`id(a) == id(b)` — один и тот же адрес в памяти), "
                "а `==` вызывает `__eq__` и сравнивает **equality** (логическое равенство).\n\n"
                "#### 3 главные ловушки продакшена:\n"
                "1. **Mutable Default Arguments**: `def f(tags=[])` создаёт список **один раз** при определении функции (`__defaults__`). "
                "Все вызовы делят один и тот же список! Всегда используй `tags: list[str] | None = None`.\n"
                "2. **Мутация чужих структур**: изменяя переданный `dict` или вложенный `list` на месте, ты ломаешь состояние вызывающего кода (side effects).\n"
                "3. **Hashability Contract**: чтобы объект можно было положить в `set` или использовать ключом `dict`, нужны согласованные `__eq__` и `__hash__`: "
                "`a == b => hash(a) == hash(b)`. Поля, участвующие в хэше, не должны мутировать после создания, а при несовместимом типе `__eq__` обязан возвращать `NotImplemented`."
            ),
            "official_docs": {
                "title": "Python Data Model — __hash__ & __eq__",
                "url": "https://docs.python.org/3/reference/datamodel.html#object.__hash__",
                "signature": "object.__hash__(self) -> int  |  object.__eq__(self, other: object) -> bool",
                "ru_explanation": (
                    "Если класс переопределяет `__eq__`, Python автоматически устанавливает `__hash__ = None` "
                    "(объект становится unhashable), пока ты явно не реализуешь `__hash__`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-01",
                "title": "References, Hash Buckets & Mutable Defaults",
                "what_to_draw": (
                    "Нарисуй две колонки: (1) два ярлыка `a` и `b`, указывающие на один `list` vs два разных объекта с равным содержимым (`is` vs `==`); "
                    "(2) хэш-таблицу `dict`, куда `ChunkKey` попадает через `hash((doc_id, chunk_index))`."
                ),
                "why_it_matters": (
                    "90% багов с «пропавшими данными» в кэше и утечкой тегов между пользователями в FastAPI возникают из-за разделяемых мутабельных ссылок."
                ),
            },
            "interview_trap": {
                "question": "Что произойдёт, если в классе определить только `__eq__`, но не определить `__hash__`? И почему `a == b` не всегда значит `a is b`?",
                "ideal_answer": (
                    "Python автоматически выставит `__hash__ = None`, и экземпляры нельзя будет использовать как ключи `dict` или элементы `set` "
                    "(возникнет `TypeError: unhashable type`). `is` проверяет идентичность объекта в памяти (`id()`), а `==` — равенство значений через `__eq__`; "
                    "например, два разных `ChunkKey('d1', 0)` имеют `a == b`, но `a is not b`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` два компонента:\n\n"
                "1. **`class ChunkKey`** (неизменяемый хэшируемый ключ чанка):\n"
                "   - `__init__(self, doc_id: str, chunk_index: int)` — сохраняет `doc_id` и `chunk_index` (сделай их read-only через `@property` или храни аккуратно).\n"
                "   - `__eq__(self, other: object) -> bool` — возвращает `True`, если `other` является `ChunkKey` с теми же `(doc_id, chunk_index)`, "
                "`False` если это `ChunkKey` с другими полями, и **`NotImplemented`**, если `other` другого типа.\n"
                "   - `__hash__(self) -> int` — возвращает `hash((self.doc_id, self.chunk_index))`.\n"
                "   - `__repr__(self) -> str` — возвращает `f\"ChunkKey(doc_id={self.doc_id!r}, chunk_index={self.chunk_index!r})\"`.\n\n"
                "2. **`append_tag(doc_tags: dict[str, list[str]], doc_id: str, tag: str, *, default_tags: list[str] | None = None) -> dict[str, list[str]]`**:\n"
                "   - Не мутирует исходный `doc_tags` и его вложенные списки (делает новый dict со скопированными списками).\n"
                "   - Безопасно обрабатывает `default_tags=None` (без ловушки mutable default).\n"
                "   - Если `doc_id` ещё нет в словаре, стартует со списка `list(default_tags)` (или `[]`).\n"
                "   - Добавляет `tag` в конец списка только если его там ещё нет (идемпотентно, сохраняя порядок)."
            ),
            "starter_code": '''class ChunkKey:
    def __init__(self, doc_id: str, chunk_index: int) -> None:
        self.doc_id = doc_id
        self.chunk_index = chunk_index


def append_tag(
    doc_tags: dict[str, list[str]],
    doc_id: str,
    tag: str,
    *,
    default_tags: list[str] = [],
) -> dict[str, list[str]]:
    # TODO: избегай mutable default и не мутируй входной словарь/списки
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
                    "title": "Как сравнить типы в __eq__",
                    "content": "Проверь `if not isinstance(other, ChunkKey): return NotImplemented`, а затем сравни кортежи `(self.doc_id, self.chunk_index)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Хэш и копирование словаря",
                    "content": "Реализуй `__hash__` как `hash((self.doc_id, self.chunk_index))`. В `append_tag` сделай `{k: list(v) for k, v in doc_tags.items()}` и замени `default_tags: list[str] | None = None`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Полный каркас append_tag",
                    "content": "Скопируй словарь через dict comprehension, при отсутствии `doc_id` положи `list(default_tags) if default_tags is not None else []`, и сделай `if tag not in result[doc_id]: result[doc_id].append(tag)`.",
                },
            ],
        },
        {
            "id": "m1-l2-generators-streaming",
            "order": 2,
            "title": "Генераторы (yield) и ленивый стриминг документов",
            "lesson_type": "python",
            "xp": 120,
            "estimated_minutes": 20,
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
            "official_docs": {
                "title": "Python Glossary & PEP 255 — Generators",
                "url": "https://docs.python.org/3/glossary.html#term-generator",
                "signature": "def gen() -> Iterator[T]: yield item",
                "ru_explanation": (
                    "Генератор реализует протокол итератора (`__iter__` и `__next__`), сохраняя состояние локальных переменных и указатель инструкций между `yield`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-02",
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
    # TODO: реализуй ленивый генератор очищенных строк (пропуская пустые и # комментарии)
    raise NotImplementedError


def batch_stream(items: Iterable[T], batch_size: int) -> Iterator[list[T]]:
    # TODO: валидируй batch_size >= 1 сразу и возвращай генератор батчей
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
            "id": "m1-l3-closures-retry-decorator",
            "order": 3,
            "title": "Замыкания и кастомный @retry с Exponential Backoff",
            "lesson_type": "python",
            "xp": 140,
            "estimated_minutes": 25,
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
            "official_docs": {
                "title": "functools.wraps — Preserving Function Metadata",
                "url": "https://docs.python.org/3/library/functools.html#functools.wraps",
                "signature": "@functools.wraps(wrapped, assigned=WRAPPER_ASSIGNMENTS)",
                "ru_explanation": (
                    "Копирует `__name__`, `__doc__`, `__annotations__`, `__module__` и выставляет `__wrapped__` для интроспекции."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-03",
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
    # TODO: проверь параметры, реализуй 3-уровневый декоратор с @functools.wraps и exponential backoff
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
        \"\"\"Fetch x.\"\"\"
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
            "id": "m1-l4-pydantic-v2",
            "order": 4,
            "title": "Pydantic v2: Field, @field_validator и @model_validator",
            "lesson_type": "python",
            "xp": 140,
            "estimated_minutes": 25,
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
            "official_docs": {
                "title": "Pydantic v2 Validators Documentation",
                "url": "https://docs.pydantic.dev/latest/concepts/validators/",
                "signature": "@field_validator('field', mode='before'|'after')  |  @model_validator(mode='after')",
                "ru_explanation": (
                    "В Pydantic v2 `@field_validator` должен быть `@classmethod`, а `@model_validator(mode='after')` — обычным методом экземпляра `self`, возвращающим `self`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-04",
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
    # TODO: опиши поля, Field-ограничения, @field_validator и @model_validator
    doc_id: str


def parse_chunks(raw_items: list[dict[str, Any]]) -> tuple[list[DocumentChunk], list[dict[str, Any]]]:
    # TODO: провалидируй список словарей, разделив валидные чанки и ошибки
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
            "id": "m1-l5-context-managers",
            "order": 5,
            "title": "Контекстные менеджеры (__enter__/__exit__ и @contextmanager)",
            "lesson_type": "python",
            "xp": 130,
            "estimated_minutes": 20,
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
            "official_docs": {
                "title": "contextlib.contextmanager & With Statement Context Managers",
                "url": "https://docs.python.org/3/library/contextlib.html#contextlib.contextmanager",
                "signature": "@contextlib.contextmanager  |  __exit__(self, exc_type, exc_val, exc_tb) -> bool",
                "ru_explanation": (
                    "Если внутри `with` происходит исключение, `contextmanager` передаёт его в точку `yield`, поэтому очистка ресурсов обязана находиться в `try: yield ... finally:`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-05",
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
        raise NotImplementedError

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        raise NotImplementedError


@contextmanager
def timed_stage(
    stage_name: str,
    metrics: dict[str, float],
    clock_fn: Callable[[], float] = time.perf_counter,
) -> Iterator[str]:
    # TODO: используй try ... finally для замера времени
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
    ],
}
