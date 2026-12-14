"""Module 6: Async Python, Event Loop, Rate Limiting, Streaming & Queue Pipelines."""

MODULE: dict = {
    "id": "m6-async-python",
    "order": 6,
    "code": "M6",
    "tier": "strong_junior",
    "title": "Async Python & Concurrency",
    "subtitle": "Корутины, Event Loop, asyncio.gather, Semaphore, Async Generators, Timeouts и Producer-Consumer очереди — основа высоконагруженных AI-бэкендов.",
    "grade_unlocked": "L3: Strong Junior: Core & Async",
    "skills": [
        "async/await & Event Loop",
        "asyncio.gather & Fan-Out",
        "asyncio.Semaphore Rate Limiting",
        "Async Generators",
        "Timeouts & Error Isolation",
        "asyncio.Queue Pipelines",
    ],
    "ai_setup_required": "none",
    "boss": {
        "id": "boss-m6",
        "title": "NexusAI Stage 2: Async Batch Ingestor & Token Streamer",
        "workspace_dir": "student_workspace/nexus_ai/stage_2_async",
        "xp_reward": 300,
        "deliverables": ["ingestor.py", "streamer.py"],
        "description_markdown": (
            "### Миссия Stage 2 — Асинхронный конвейер NexusAI\n\n"
            "Синхронная обработка 100 документов по 1 сек займёт 100 секунд. "
            "На этом этапе (модуль M6) ты превращаешь ядро **NexusAI** в неблокирующий асинхронный сервис с ограничением конкурентности, таймаутами и потоковой передачей токенов.\n\n"
            "#### Что нужно реализовать в `student_workspace/nexus_ai/stage_2_async/`:\n"
            "1. **`ingestor.py`**:\n"
            "   - `class AsyncDocumentIngestor`:\n"
            "     - `__init__(self, max_concurrency: int = 4, timeout_s: float = 2.0)`: валидирует `max_concurrency >= 1` и `timeout_s > 0` (иначе `ValueError`).\n"
            "     - `async def ingest_batch(self, doc_ids: list[str], process_fn: Callable[[str], Awaitable[dict[str, Any]]]) -> dict[str, Any]`: "
            "обрабатывает `doc_ids` конкурентно с ограничением через `asyncio.Semaphore(self.max_concurrency)`, "
            "индивидуальным таймаутом `asyncio.wait_for(..., timeout=self.timeout_s)` и изоляцией ошибок (`return_exceptions=True`).\n"
            "     - Возвращает `{\"succeeded\": [{\"doc_id\": ..., \"result\": ...}], \"failed\": [{\"doc_id\": ..., \"error_type\": ..., \"message\": ...}], \"total\": len(doc_ids)}` (сохраняя порядок `doc_ids` внутри `succeeded` и `failed`).\n"
            "2. **`streamer.py`**:\n"
            "   - `async def stream_llm_tokens(raw_stream: AsyncIterator[str], *, stop_tokens: set[str] | None = None) -> AsyncIterator[str]`: "
            "пропускает пустые/пробельные чанки (`token.strip() == \"\"`), немедленно останавливается при встрече любого токена из `stop_tokens` (не отдавая его).\n"
            "   - `async def stream_through_queue(raw_stream: AsyncIterator[str], transform_fn: Callable[[str], Awaitable[str]], *, max_queue_size: int = 8) -> AsyncIterator[str]`: "
            "запускает producer-задачу, читающую `raw_stream` в ограниченный `asyncio.Queue(maxsize=max_queue_size)` с уникальным sentinel (`object()`), "
            "а consumer-сторона преобразует каждый токен через `await transform_fn(token)` и лениво делает `yield` (корректно отменяя producer в `finally`, если потребитель прервал чтение досрочно).\n"
        ),
        "notebook_blueprint": (
            "Нарисуй архитектуру Stage 2 NexusAI:\n"
            "[doc_ids] -> asyncio.Semaphore(N) + wait_for(timeout) + gather(return_exceptions=True) -> {succeeded, failed}\n"
            "[raw_stream] --(Producer Task)--> [asyncio.Queue(maxsize)] --(transform_fn)--> [async for token]"
        ),
        "test_code": """import asyncio
import inspect
import pytest

from ingestor import AsyncDocumentIngestor
from streamer import stream_llm_tokens, stream_through_queue


def test_ingestor_validates_init_params():
    with pytest.raises(ValueError):
        AsyncDocumentIngestor(max_concurrency=0)
    with pytest.raises(ValueError):
        AsyncDocumentIngestor(timeout_s=0)


def test_ingestor_respects_semaphore_and_isolates_failures():
    async def scenario():
        active = 0
        max_seen = 0

        async def process(doc_id: str) -> dict:
            nonlocal active, max_seen
            active += 1
            max_seen = max(max_seen, active)
            try:
                if doc_id == "slow":
                    await asyncio.sleep(0.2)
                    return {"id": doc_id}
                await asyncio.sleep(0.01)
                if doc_id == "bad":
                    raise RuntimeError("parse failed")
                return {"id": doc_id, "ok": True}
            finally:
                active -= 1

        ingestor = AsyncDocumentIngestor(max_concurrency=2, timeout_s=0.05)
        res = await ingestor.ingest_batch(["d1", "bad", "d2", "slow", "d3"], process)
        return res, max_seen

    res, max_seen = asyncio.run(scenario())
    assert max_seen <= 2
    assert res["total"] == 5
    assert [x["doc_id"] for x in res["succeeded"]] == ["d1", "d2", "d3"]
    assert [x["doc_id"] for x in res["failed"]] == ["bad", "slow"]
    assert res["failed"][0]["error_type"] == "RuntimeError"
    assert res["failed"][1]["error_type"] == "TimeoutError"


def test_ingestor_empty_batch():
    async def scenario():
        ingestor = AsyncDocumentIngestor(max_concurrency=3, timeout_s=1.0)
        return await ingestor.ingest_batch([], lambda d: asyncio.sleep(0))

    res = asyncio.run(scenario())
    assert res == {"succeeded": [], "failed": [], "total": 0}


def test_stream_llm_tokens_filters_and_stops_lazily():
    assert inspect.isasyncgenfunction(stream_llm_tokens)

    async def scenario():
        pulled = []

        async def raw():
            for tok in ["Hello", "   ", "", " world", "[DONE]", "SHOULD_NOT_PULL"]:
                pulled.append(tok)
                yield tok

        out = [t async for t in stream_llm_tokens(raw(), stop_tokens={"[DONE]"})]
        return out, pulled

    out, pulled = asyncio.run(scenario())
    assert out == ["Hello", " world"]
    assert "SHOULD_NOT_PULL" not in pulled


def test_stream_through_queue_transforms_and_cleans_up():
    assert inspect.isasyncgenfunction(stream_through_queue)

    async def scenario():
        async def raw():
            for tok in ["a", "b", "c", "d"]:
                await asyncio.sleep(0.002)
                yield tok

        async def upper(t: str) -> str:
            await asyncio.sleep(0.002)
            return t.upper()

        full = [t async for t in stream_through_queue(raw(), upper, max_queue_size=2)]

        # Test early break cleanup
        partial = []
        async for t in stream_through_queue(raw(), upper, max_queue_size=2):
            partial.append(t)
            if len(partial) == 2:
                break
        return full, partial

    full, partial = asyncio.run(scenario())
    assert full == ["A", "B", "C", "D"]
    assert partial == ["A", "B"]
""",
    },
    "lessons": [
        {
            "id": "m6-l1-coroutines-gather",
            "order": 1,
            "title": "Корутины (async/await) и конкурентный fan-out через asyncio.gather",
            "lesson_type": "python",
            "xp": 120,
            "estimated_minutes": 20,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Event Loop и конкурентный I/O без потоков\n\n"
                "В AI-приложениях 95% времени уходит на ожидание сети (LLM API, `pgvector`, Redis). "
                "Вызов `async def` возвращает **coroutine object**, который не запускается сам по себе — ему нужен `await` или планирование в **Event Loop**.\n\n"
                "#### Последовательный `await` vs `asyncio.gather`:\n"
                "- Если писать `for t in texts: results.append(await embed(t))`, задачи выполняются **последовательно** — выигрыша нет!\n"
                "- **`await asyncio.gather(*coros)`** запускает все корутины **конкурентно** в одном потоке Event Loop и возвращает список результатов **строго в порядке входных корутин** (независимо от того, кто завершился быстрее)."
            ),
            "worked_example_markdown": (
                "### Шаг за шагом: почему цикл с `await` тормозит и как работает `*` в `asyncio.gather`\n\n"
                "Допустим, есть `urls = [\"u1\", \"u2\"]`, где `fetch(\"u1\")` ждёт сеть `0.3` сек и возвращает `\"A\"`, а `fetch(\"u2\")` ждёт `0.1` сек и возвращает `\"B\"`.\n\n"
                "**1. Последовательно (медленно: `0.3 + 0.1 = 0.4` сек):**\n"
                "- В `for u in urls: out.append(await fetch(u))` программа ждёт полный ответ от `\"u1\"` и только потом отправляет запрос к `\"u2\"`.\n\n"
                "**2. Конкурентно через `asyncio.gather` (быстро: `max(0.3, 0.1) = 0.3` сек):**\n"
                "```python\n"
                "if not urls:\n"
                "    return []\n"
                "results = await asyncio.gather(*(fetch(u) for u in urls))\n"
                "return list(results)\n"
                "```\n"
                "- Шаг 1: `(fetch(u) for u in urls)` создаёт две невыполненные корутины.\n"
                "- Шаг 2: оператор `*` распаковывает их как два аргумента: `asyncio.gather(coro_u1, coro_u2)`.\n"
                "- Шаг 3: Event Loop запускает обе сразу в момент `t = 0`. В `t = 0.1` готова `\"B\"`, в `t = 0.3` готова `\"A\"`.\n"
                "- Шаг 4: `gather` возвращает кортеж `(\"A\", \"B\")` — **строго в исходном порядке** `urls`, а `list(results)` превращает его в `[\"A\", \"B\"]`.\n\n"
                "> **Частая ошибка:** забыть звёздочку `*` и написать `asyncio.gather(fetch(u) for u in urls)` — это вызовет `TypeError`, потому что `gather` ждёт отдельные awaitable-аргументы, а не один объект-генератор."
            ),
            "official_docs": {
                "title": "asyncio.gather — Running Tasks Concurrently",
                "url": "https://docs.python.org/3/library/asyncio-task.html#asyncio.gather",
                "signature": "await asyncio.gather(*aws, return_exceptions=False)",
                "ru_explanation": (
                    "Планирует переданные awaitables как Task-и в Event Loop и собирает их результаты в список в точном порядке аргументов."
                ),
            },
            "notebook_prompt": {
                "note_number": "M6-01",
                "title": "Sequential await vs asyncio.gather Fan-Out",
                "what_to_draw": (
                    "Нарисуй две временные диаграммы (Gantt chart): вверху 4 последовательных запроса `T1 -> T2 -> T3 -> T4` (сумма задержек), "
                    "внизу `asyncio.gather` — все 4 запроса стартуют одновременно на одном Event Loop (время = `max(Ti)`)."
                ),
                "why_it_matters": (
                    "Случайный последовательный `await` внутри цикла `for` — самая частая причина тормозов в async-бэкендах."
                ),
            },
            "interview_trap": {
                "question": "Почему `for x in items: await api_call(x)` работает медленно в `async def`, и в каком порядке `asyncio.gather` вернёт результаты, если второй запрос ответит быстрее первого?",
                "ideal_answer": (
                    "Потому что `await` внутри цикла приостанавливает корутину до завершения каждого элемента по очереди — конкурентности нет. "
                    "`asyncio.gather` всегда возвращает список результатов в **порядке передачи аргументов**, даже если задачи завершились в обратном порядке."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` две асинхронные функции:\n\n"
                "1. **`async def fetch_all_embeddings(texts: list[str], embed_fn: Callable[[str], Awaitable[list[float]]]) -> list[list[float]]`**:\n"
                "   - Если `texts` пуст, возвращает `[]`.\n"
                "   - Запускает `embed_fn(t)` для всех текстов **конкурентно** через `asyncio.gather`.\n"
                "   - Сохраняет исходный порядок `texts`.\n\n"
                "2. **`async def measure_fanout(tasks: list[Callable[[], Awaitable[T]]]) -> list[T]`**:\n"
                "   - Если `tasks` пуст, возвращает `[]`.\n"
                "   - Запускает все фабрики `fn()` конкурентно через `asyncio.gather` и возвращает результаты в исходном порядке."
            ),
            "starter_code": '''import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


async def fetch_all_embeddings(
    texts: list[str],
    embed_fn: Callable[[str], Awaitable[list[float]]],
) -> list[list[float]]:
    # Шаг 1: если texts пуст, сразу верни []
    # Шаг 2: распакуй генератор корутин (embed_fn(text) for text in texts) в await asyncio.gather(*...)
    # Шаг 3: преобразуй результат в list(...) и верни его
    raise NotImplementedError


async def measure_fanout(
    tasks: list[Callable[[], Awaitable[T]]],
) -> list[T]:
    # Шаг 1: если tasks пуст, сразу верни []
    # Шаг 2: вызови каждую фабрику fn() в генераторе и запусти через await asyncio.gather(*...)
    # Шаг 3: верни list(results)
    raise NotImplementedError
''',
            "reference_solution": '''import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


async def fetch_all_embeddings(
    texts: list[str],
    embed_fn: Callable[[str], Awaitable[list[float]]],
) -> list[list[float]]:
    if not texts:
        return []
    results = await asyncio.gather(*(embed_fn(text) for text in texts))
    return list(results)


async def measure_fanout(
    tasks: list[Callable[[], Awaitable[T]]],
) -> list[T]:
    if not tasks:
        return []
    results = await asyncio.gather(*(fn() for fn in tasks))
    return list(results)
''',
            "test_code": '''import asyncio
from solution import fetch_all_embeddings, measure_fanout


def test_fetch_all_embeddings_empty():
    async def run():
        async def embed(text: str) -> list[float]:
            return [float(len(text))]

        return await fetch_all_embeddings([], embed)

    assert asyncio.run(run()) == []


def test_fetch_all_embeddings_is_concurrent_and_ordered():
    async def run():
        active = 0
        max_active = 0

        async def embed(text: str) -> list[float]:
            nonlocal active, max_active
            active += 1
            max_active = max(max_active, active)
            # First item sleeps longer than later items to verify ordering
            delay = 0.03 if text == "first" else 0.005
            await asyncio.sleep(delay)
            active -= 1
            return [float(len(text))]

        res = await fetch_all_embeddings(["first", "second", "third", "four"], embed)
        return res, max_active

    res, max_active = asyncio.run(run())
    assert res == [[5.0], [6.0], [5.0], [4.0]]
    assert max_active == 4


def test_measure_fanout_concurrent_execution():
    async def run():
        active = 0
        max_active = 0

        def make_task(val: int):
            async def _task() -> int:
                nonlocal active, max_active
                active += 1
                max_active = max(max_active, active)
                await asyncio.sleep(0.01)
                active -= 1
                return val * 2

            return _task

        res = await measure_fanout([make_task(i) for i in range(5)])
        return res, max_active

    res, max_active = asyncio.run(run())
    assert res == [0, 2, 4, 6, 8]
    assert max_active == 5


def test_measure_fanout_empty():
    assert asyncio.run(measure_fanout([])) == []
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Как распаковать генератор корутин",
                    "content": "Используй `await asyncio.gather(*(embed_fn(t) for t in texts))` и приведи результат к `list(...)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Пустой список и measure_fanout",
                    "content": "Для пустого списка верни `[]` сразу. В `measure_fanout` вызывай каждую фабрику `fn()` внутри генератора для `asyncio.gather`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Готовый шаблон",
                    "content": "`if not tasks: return []` и `return list(await asyncio.gather(*(fn() for fn in tasks)))`.",
                },
            ],
        },
        {
            "id": "m6-l2-semaphore-rate-limit",
            "order": 2,
            "title": "Контроль нагрузки: asyncio.Semaphore для Rate Limiting",
            "lesson_type": "python",
            "xp": 130,
            "estimated_minutes": 25,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Почему безлимитный gather опасен в production\n\n"
                "Запустить `asyncio.gather` на 10 000 чанков к API эмбеддингов или PostgreSQL означает моментально получить `HTTP 429 Too Many Requests` "
                "или исчерпать connection pool. Для ограничения одновременных операций используют **`asyncio.Semaphore(max_concurrency)`**.\n\n"
                "#### Как работает Semaphore:\n"
                "- Внутри хранится счётчик разрешений (tokens).\n"
                "- `async with sem:` декрементирует счётчик перед входом и гарантированно инкрементирует при выходе (даже при исключении!).\n"
                "- Если счётчик равен `0`, следующие корутины не блокируют Event Loop — они просто засыпают в очереди до освобождения слота."
            ),
            "worked_example_markdown": (
                "### Шаг за шагом: как `Semaphore(2)` пропускает 4 задачи порциями\n\n"
                "Представим вход `items = [\"A\", \"B\", \"C\", \"D\"]` и лимит `max_concurrency = 2`:\n\n"
                "1. Внутри `async def` создаём семафор с 2 пропусками: `sem = asyncio.Semaphore(2)`.\n"
                "2. Оборачиваем работу над одним элементом в корутину:\n"
                "   ```python\n"
                "   async def _run_one(item):\n"
                "       async with sem:\n"
                "           return await worker_fn(item)\n"
                "   ```\n"
                "3. Запускаем все 4 корутины через `asyncio.gather(*(_run_one(x) for x in items))`:\n"
                "   - **Старт**: `\"A\"` берёт 1-й пропуск (`осталось 1`), `\"B\"` берёт 2-й (`осталось 0`). `\"C\"` и `\"D\"` тихо ждут у `async with sem:`.\n"
                "   - **`\"B\"` завершилась первой**: выходит из `async with sem:` → возвращает пропуск (`осталось 1`) → немедленно заходит `\"C\"`!\n"
                "   - **`\"A\"` завершилась**: освобождает пропуск → заходит `\"D\"`.\n"
                "4. На выходе `gather` собирает ответы строго в порядке `[\"A\", \"B\", \"C\", \"D\"]`.\n\n"
                "> **Частая ошибка:** забыть проверку `if max_concurrency < 1: raise ValueError(...)` — при `Semaphore(0)` корутины зависнут навечно, потому что ни одна задача не сможет зайти внутрь!"
            ),
            "official_docs": {
                "title": "asyncio.Semaphore — Synchronization Primitives",
                "url": "https://docs.python.org/3/library/asyncio-sync.html#asyncio.Semaphore",
                "signature": "sem = asyncio.Semaphore(value=1)  ->  async with sem: ...",
                "ru_explanation": (
                    "Ограничивает количество корутин, одновременно находящихся внутри критической секции `async with sem:`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M6-02",
                "title": "Bounded Fan-Out with asyncio.Semaphore",
                "what_to_draw": (
                    "Нарисуй 10 входящих задач, перед которыми стоит шлюз `Semaphore(3)` с 3 слотами: "
                    "3 задачи внутри выполняются параллельно, остальные 7 ждут своей очереди, но порядок выходного массива сохраняется."
                ),
                "why_it_matters": (
                    "Без `Semaphore` любой массовый батч в RAG или парсере ложит внешние API и исчерпывает пул соединений БД."
                ),
            },
            "interview_trap": {
                "question": "В чём разница между `asyncio.Semaphore(3)` и `threading.Semaphore(3)`, и можно ли создать `asyncio.Semaphore` один раз на уровне модуля до старта Event Loop?",
                "ideal_answer": (
                    "`asyncio.Semaphore` кооперативный — при отсутствии слотов он отдаёт управление Event Loop через `await`, не блокируя OS-поток. "
                    "Создавать примитивы синхронизации `asyncio` лучше внутри `async def` (при активном Event Loop), а не на уровне модуля, чтобы они не привязались к несуществующему/другому loop в старых версиях Python или тестах."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` функцию:\n\n"
                "`async def bounded_gather(items: list[T], worker_fn: Callable[[T], Awaitable[R]], max_concurrency: int) -> list[R]`\n\n"
                "**Требования и edge cases:**\n"
                "- Если `max_concurrency < 1`, выбрасывает `ValueError(\"max_concurrency must be >= 1\")`.\n"
                "- Если `items` пуст, возвращает `[]`.\n"
                "- Создаёт `sem = asyncio.Semaphore(max_concurrency)` внутри корутины.\n"
                "- Гарантирует, что одновременно выполняется не более `max_concurrency` вызовов `worker_fn`.\n"
                "- Возвращает результаты в точном порядке `items`."
            ),
            "starter_code": '''import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")
R = TypeVar("R")


async def bounded_gather(
    items: list[T],
    worker_fn: Callable[[T], Awaitable[R]],
    max_concurrency: int,
) -> list[R]:
    # Шаг 1: проверь max_concurrency < 1 (ValueError) и пустой список items -> []
    # Шаг 2: создай sem = asyncio.Semaphore(max_concurrency) внутри этой корутины
    # Шаг 3: объяви async def _run_one(item: T) -> R: с блоком async with sem: return await worker_fn(item)
    # Шаг 4: запусти все задачи через await asyncio.gather(*(_run_one(item) for item in items)) и верни list(...)
    raise NotImplementedError
''',
            "reference_solution": '''import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")
R = TypeVar("R")


async def bounded_gather(
    items: list[T],
    worker_fn: Callable[[T], Awaitable[R]],
    max_concurrency: int,
) -> list[R]:
    if max_concurrency < 1:
        raise ValueError("max_concurrency must be >= 1")
    if not items:
        return []

    sem = asyncio.Semaphore(max_concurrency)

    async def _run_one(item: T) -> R:
        async with sem:
            return await worker_fn(item)

    results = await asyncio.gather(*(_run_one(item) for item in items))
    return list(results)
''',
            "test_code": '''import asyncio
import pytest
from solution import bounded_gather


def test_bounded_gather_validates_limit_and_empty():
    async def dummy(x: int) -> int:
        return x

    with pytest.raises(ValueError):
        asyncio.run(bounded_gather([1, 2], dummy, max_concurrency=0))
    with pytest.raises(ValueError):
        asyncio.run(bounded_gather([1, 2], dummy, max_concurrency=-2))

    assert asyncio.run(bounded_gather([], dummy, max_concurrency=3)) == []


def test_bounded_gather_enforces_max_concurrency():
    async def run():
        active = 0
        max_seen = 0

        async def worker(x: int) -> int:
            nonlocal active, max_seen
            active += 1
            max_seen = max(max_seen, active)
            await asyncio.sleep(0.015)
            active -= 1
            return x * 10

        res = await bounded_gather(list(range(10)), worker, max_concurrency=3)
        return res, max_seen

    res, max_seen = asyncio.run(run())
    assert res == [i * 10 for i in range(10)]
    assert max_seen == 3


def test_bounded_gather_preserves_order_with_skewed_delays():
    async def run():
        async def worker(x: int) -> int:
            await asyncio.sleep(0.02 if x % 2 == 0 else 0.002)
            return x + 100

        return await bounded_gather([0, 1, 2, 3, 4, 5], worker, max_concurrency=2)

    assert asyncio.run(run()) == [100, 101, 102, 103, 104, 105]


def test_bounded_gather_concurrency_one_is_serial():
    async def run():
        active = 0
        max_seen = 0

        async def worker(x: str) -> str:
            nonlocal active, max_seen
            active += 1
            max_seen = max(max_seen, active)
            await asyncio.sleep(0.005)
            active -= 1
            return x.upper()

        res = await bounded_gather(["a", "b", "c"], worker, max_concurrency=1)
        return res, max_seen

    res, max_seen = asyncio.run(run())
    assert res == ["A", "B", "C"]
    assert max_seen == 1
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Обёртка вокруг worker_fn",
                    "content": "Создай внутреннюю корутину `async def _run_one(item): async with sem: return await worker_fn(item)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Валидация и gather",
                    "content": "Проверь `if max_concurrency < 1: raise ValueError(...)`, для пустого списка верни `[]`, иначе передай `_run_one(item)` для всех элементов в `asyncio.gather`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Полный код bounded_gather",
                    "content": "`sem = asyncio.Semaphore(max_concurrency)`, затем `return list(await asyncio.gather(*(_run_one(i) for i in items)))`.",
                },
            ],
        },
        {
            "id": "m6-l3-async-generators",
            "order": 3,
            "title": "Async Generators (async def + yield) для стриминга токенов",
            "lesson_type": "python",
            "xp": 130,
            "estimated_minutes": 25,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Стриминг токенов LLM без буферизации в RAM\n\n"
                "Когда LLM генерирует ответ, пользователь ждёт первый токен за 300ms (Time-To-First-Token), а не весь ответ через 15 секунд. "
                "Для ленивой асинхронной обработки потока используют **Async Generators** (`async def` + `yield`) и цикл **`async for`**.\n\n"
                "#### Почему это важно:\n"
                "- **Lazy Pull**: следующий токен запрашивается у источника (`__anext__`) только тогда, когда потребитель дошёл до следующей итерации.\n"
                "- **Stop Token Early Exit**: встретив стоп-токен (`[DONE]`, `<|eot_id|>`), `break` немедленно прекращает чтение — лишние токены даже не тянутся из апстрима!"
            ),
            "worked_example_markdown": (
                "### Шаг за шагом: трассировка асинхронного генератора по токенам\n\n"
                "Допустим, входной поток `stream` по одному отдаёт токены: `\"Hi\"`, `\"   \"`, `\"!\"`, `\"END\"`, `\"ignored\"`, а `stop_tokens = {\"END\"}`.\n\n"
                "| Шаг | Полученный `token` | Проверка `stop_tokens` | Проверка `token.strip()` | Что отдаётся через `yield` |\n"
                "| --- | --- | --- | --- | --- |\n"
                "| 1 | `\"Hi\"` | нет | не пуст | **`yield \"Hi\"`** |\n"
                "| 2 | `\"   \"` | нет | пуст → `continue` | ничего не отдаётся |\n"
                "| 3 | `\"!\"` | нет | не пуст | **`yield \"!\"`** |\n"
                "| 4 | `\"END\"` | **совпало → `break`** | — | цикл остановлен |\n"
                "| 5 | `\"ignored\"` | **даже не запрашивается!** | — | — |\n\n"
                "**Результат на клиенте:** `[\"Hi\", \"!\"]`, причём токен `\"ignored\"` вообще не вытягивался из сети!\n\n"
                "> **Частая ошибка:** писать `yield token.strip()` вместо `yield token` — тогда пробел в начале токена `\" world\"` удалится, и текст склеится в `\"Helloworld\"`."
            ),
            "official_docs": {
                "title": "PEP 525 — Asynchronous Generators",
                "url": "https://peps.python.org/pep-0525/",
                "signature": "async def gen() -> AsyncIterator[str]: async for x in src: yield x",
                "ru_explanation": (
                    "Асинхронный генератор сочетает `await` и `yield`, реализуя протокол `__aiter__` и `__anext__` для работы с `async for`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M6-03",
                "title": "Async Generator Token Pipeline",
                "what_to_draw": (
                    "Нарисуй цепочку `LLM Socket -> raw_stream (async def + yield) -> filter_token_stream (skip empty / break on stop_token) -> SSE client`."
                ),
                "why_it_matters": (
                    "Именно так устроен каждый стриминговый чат-интерфейс (OpenAI SSE, Gemini `streamGenerateContent`, FastAPI `StreamingResponse`)."
                ),
            },
            "interview_trap": {
                "question": "Можно ли просто сделать `return [t async for t in stream]` перед отправкой ответа пользователю, и что это сломает?",
                "ideal_answer": (
                    "Это полностью убьёт стриминг: сервер накопит весь ответ в памяти, пользователь получит нулевой TTFT (Time-To-First-Token) и будет ждать окончания генерации, "
                    "а при обрыве по стоп-токену генератор уже вытянет лишние элементы."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` два асинхронных примитива:\n\n"
                "1. **`async def filter_token_stream(stream: AsyncIterator[str], *, stop_tokens: set[str] | None = None) -> AsyncIterator[str]`**:\n"
                "   - Должна быть **асинхронной генераторной функцией** (`inspect.isasyncgenfunction(...) is True`).\n"
                "   - Читает поток через `async for token in stream:`.\n"
                "   - Если `stop_tokens` передан и `token in stop_tokens` (или `token.strip() in stop_tokens`), немедленно выходит через `break` (не отдавая этот токен и не запрашивая следующие).\n"
                "   - Если `token.strip() == \"\"` (пустая строка или одни пробелы), пропускает токен (`continue`).\n"
                "   - Остальные токены отдает через `yield token` **без изменения внутренних пробелов** (например, `\" world\"` остаётся `\" world\"`).\n\n"
                "2. **`async def collect_stream_text(stream: AsyncIterator[str]) -> tuple[str, int]`**:\n"
                "   - Собирает все токены из `stream` через `async for`, возвращая `(joined_text, token_count)`."
            ),
            "starter_code": '''from collections.abc import AsyncIterator


async def filter_token_stream(
    stream: AsyncIterator[str],
    *,
    stop_tokens: set[str] | None = None,
) -> AsyncIterator[str]:
    # Шаг 1: подготовь stops = stop_tokens or set()
    # Шаг 2: в цикле async for token in stream: сначала проверь попадание в stops (и сделай break)
    # Шаг 3: пропусти пустые/пробельные токены (if not token.strip(): continue)
    # Шаг 4: отдай исходный токен через yield token (не обрезая его пробелы!)
    if False:
        yield ""
    raise NotImplementedError


async def collect_stream_text(stream: AsyncIterator[str]) -> tuple[str, int]:
    # Шаг 1: создай список tokens = [] и собери элементы через async for token in stream:
    # Шаг 2: верни ("".join(tokens), len(tokens))
    raise NotImplementedError
''',
            "reference_solution": '''from collections.abc import AsyncIterator


async def filter_token_stream(
    stream: AsyncIterator[str],
    *,
    stop_tokens: set[str] | None = None,
) -> AsyncIterator[str]:
    stops = stop_tokens or set()
    async for token in stream:
        if token in stops or token.strip() in stops:
            break
        if not token.strip():
            continue
        yield token


async def collect_stream_text(stream: AsyncIterator[str]) -> tuple[str, int]:
    tokens: list[str] = []
    async for token in stream:
        tokens.append(token)
    return "".join(tokens), len(tokens)
''',
            "test_code": '''import asyncio
import inspect
from solution import filter_token_stream, collect_stream_text


def test_filter_token_stream_is_async_generator():
    assert inspect.isasyncgenfunction(filter_token_stream)


def test_filter_token_stream_skips_blank_and_preserves_spacing():
    async def run():
        async def raw():
            for t in ["", "Hello", "   ", " world", "!", "\\t\\n"]:
                yield t

        return [t async for t in filter_token_stream(raw())]

    assert asyncio.run(run()) == ["Hello", " world", "!"]


def test_filter_token_stream_stops_lazily_on_stop_token():
    async def run():
        consumed = []

        async def raw():
            for t in ["Hi", " there", "[DONE]", "tail-1", "tail-2"]:
                consumed.append(t)
                yield t

        filtered = [t async for t in filter_token_stream(raw(), stop_tokens={"[DONE]"})]
        return filtered, consumed

    filtered, consumed = asyncio.run(run())
    assert filtered == ["Hi", " there"]
    assert consumed == ["Hi", " there", "[DONE]"]


def test_collect_stream_text_empty_and_populated():
    async def run():
        async def empty():
            if False:
                yield ""

        async def full():
            for t in ["AI", " ", "Forge"]:
                yield t

        r1 = await collect_stream_text(empty())
        r2 = await collect_stream_text(filter_token_stream(full()))
        return r1, r2

    r1, r2 = asyncio.run(run())
    assert r1 == ("", 0)
    assert r2 == ("AIForge", 2)
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Порядок проверок в цикле",
                    "content": "Сначала проверяй `stop_tokens` (чтобы выйти через `break`), и только потом `if not token.strip(): continue`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Сохранение пробелов внутри токена",
                    "content": "Не делай `yield token.strip()` — отдавай исходный `token`, чтобы не склеить слова типа `' world'`!",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "collect_stream_text",
                    "content": "Накопи токены в список `tokens`, затем верни `(''.join(tokens), len(tokens))`.",
                },
            ],
        },
        {
            "id": "m6-l4-timeouts-error-isolation",
            "order": 4,
            "title": "Timeouts (asyncio.wait_for) и изоляция сбоев (return_exceptions=True)",
            "lesson_type": "python",
            "xp": 140,
            "estimated_minutes": 25,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Защита от зависших провайдеров и каскадных падений\n\n"
                "По умолчанию `asyncio.gather(*coros)` работает в режиме fail-fast: **одна ошибка отменяет/ломает весь батч**, "
                "а зависший TCP-сокет без таймаута держит корутину вечно.\n\n"
                "#### Два столпа отказоустойчивости:\n"
                "1. **`asyncio.wait_for(coro, timeout=timeout_s)`**: отменяет корутину, если она не уложилась в бюджет, и выбрасывает `TimeoutError`.\n"
                "2. **`asyncio.gather(*tasks, return_exceptions=True)`**: вместо обрушения всего батча возвращает пойманные `Exception` как обычные элементы списка результатов, позволяя разделить успех и ошибки."
            ),
            "worked_example_markdown": (
                "### Шаг за шагом: изоляция ошибок и пустое сообщение у `TimeoutError`\n\n"
                "Пусть в батч переданы 3 элемента `[\"ok\", \"bad\", \"slow\"]`, а бюджет `timeout_s = 0.05`.\n\n"
                "1. Для каждого элемента создаём обёртку с таймаутом: `await asyncio.wait_for(worker_fn(item), timeout=0.05)`.\n"
                "2. Запускаем всё через `raw_results = await asyncio.gather(*tasks, return_exceptions=True)`.\n"
                "3. Что лежит в `raw_results` после завершения:\n"
                "   - Индекс `0` (`\"ok\"`) → обычное значение `\"done\"` (НЕ `BaseException`) → попадёт в `ok`.\n"
                "   - Индекс `1` (`\"bad\"`) → упала с `RuntimeError(\"500\")` → `gather` поймал ошибку и положил объект `RuntimeError(\"500\")` в `raw_results[1]` → попадёт в `errors`.\n"
                "   - Индекс `2` (`\"slow\"`) → работала `0.2s > 0.05s` → `wait_for` отменил её и положил в `raw_results[2]` объект `TimeoutError()`.\n"
                "4. **Важный нюанс**: у стандартного `TimeoutError()` вызов `str(outcome)` возвращает пустую строку `\"\"`! "
                "Поэтому пишем `str(outcome) or type(outcome).__name__`, чтобы `message` гарантированно был непустым (`\"TimeoutError\"`).\n\n"
                "> **Частая ошибка:** забыть `return_exceptions=True` — тогда одна ошибка на индексе 1 обрушит весь `await asyncio.gather(...)` и потеряет успешный результат индекса 0."
            ),
            "official_docs": {
                "title": "asyncio.wait_for — Timeouts",
                "url": "https://docs.python.org/3/library/asyncio-task.html#asyncio.wait_for",
                "signature": "await asyncio.wait_for(aw, timeout)",
                "ru_explanation": (
                    "Ожидает завершение awaitable не дольше `timeout` секунд; при превышении отменяет задачу и бросает `TimeoutError`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M6-04",
                "title": "Timeout Guard + Error Isolation Pattern",
                "what_to_draw": (
                    "Нарисуй 4 задачи: две успешные, одна упала с `RuntimeError`, одна зависла и отсечена `wait_for(timeout)`. "
                    "Покажи, как `gather(return_exceptions=True)` раскладывает их в две корзины: `ok` и `errors`."
                ),
                "why_it_matters": (
                    "В батч-инжестии 1 битый PDF или таймаут 1 из 100 URL не должен терять результаты остальных 99 документов."
                ),
            },
            "interview_trap": {
                "question": "Что произойдёт с остальными 9 задачами в `asyncio.gather(*10_tasks)`, если одна из них бросит исключение при `return_exceptions=False` vs `True`?",
                "ideal_answer": (
                    "При `return_exceptions=False` (по умолчанию) `gather` немедленно пробрасывает первое исключение наружу, не дожидаясь остальных задач (и те продолжают работать в фоне или теряются). "
                    "При `return_exceptions=True` `gather` дожидается все 10 задач и возвращает объекты исключений в списке результатов, чтобы их можно было залогировать/изолировать."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` функцию:\n\n"
                "`async def resilient_batch(items: list[T], worker_fn: Callable[[T], Awaitable[R]], timeout_s: float) -> dict[str, list]`\n\n"
                "**Требования и формат результата:**\n"
                "- Если `timeout_s <= 0`, выбрасывает `ValueError(\"timeout_s must be > 0\")`.\n"
                "- Оборачивает каждый вызов `worker_fn(item)` в `asyncio.wait_for(..., timeout=timeout_s)`.\n"
                "- Запускает всё через `asyncio.gather(..., return_exceptions=True)`.\n"
                "- Возвращает словарь `{\"ok\": [...], \"errors\": [...]}` (в порядке индексов `items`):\n"
                "  - в `ok`: `{\"index\": idx, \"item\": item, \"result\": res}`\n"
                "  - в `errors`: `{\"index\": idx, \"item\": item, \"error_type\": type(exc).__name__, \"message\": str(exc) or type(exc).__name__}`."
            ),
            "starter_code": '''import asyncio
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

T = TypeVar("T")
R = TypeVar("R")


async def resilient_batch(
    items: list[T],
    worker_fn: Callable[[T], Awaitable[R]],
    timeout_s: float,
) -> dict[str, list[dict[str, Any]]]:
    # Шаг 1: проверь timeout_s <= 0 (ValueError) и пустой items -> {"ok": [], "errors": []}
    # Шаг 2: напиши async def _run_one(item: T) -> R: с asyncio.wait_for(worker_fn(item), timeout=timeout_s)
    # Шаг 3: вызови await asyncio.gather(*(_run_one(item) for item in items), return_exceptions=True)
    # Шаг 4: в enumerate(zip(items, raw_results)) отдели isinstance(outcome, BaseException) в errors, остальное в ok
    raise NotImplementedError
''',
            "reference_solution": '''import asyncio
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

T = TypeVar("T")
R = TypeVar("R")


async def resilient_batch(
    items: list[T],
    worker_fn: Callable[[T], Awaitable[R]],
    timeout_s: float,
) -> dict[str, list[dict[str, Any]]]:
    if timeout_s <= 0:
        raise ValueError("timeout_s must be > 0")
    if not items:
        return {"ok": [], "errors": []}

    async def _run_one(item: T) -> R:
        return await asyncio.wait_for(worker_fn(item), timeout=timeout_s)

    raw_results = await asyncio.gather(
        *(_run_one(item) for item in items),
        return_exceptions=True,
    )

    ok: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for idx, (item, outcome) in enumerate(zip(items, raw_results)):
        if isinstance(outcome, BaseException):
            errors.append(
                {
                    "index": idx,
                    "item": item,
                    "error_type": type(outcome).__name__,
                    "message": str(outcome) or type(outcome).__name__,
                }
            )
        else:
            ok.append({"index": idx, "item": item, "result": outcome})

    return {"ok": ok, "errors": errors}
''',
            "test_code": '''import asyncio
import pytest
from solution import resilient_batch


def test_resilient_batch_validates_timeout_and_empty():
    async def noop(x):
        return x

    with pytest.raises(ValueError):
        asyncio.run(resilient_batch(["a"], noop, timeout_s=0))
    with pytest.raises(ValueError):
        asyncio.run(resilient_batch(["a"], noop, timeout_s=-1.5))

    assert asyncio.run(resilient_batch([], noop, timeout_s=1.0)) == {"ok": [], "errors": []}


def test_resilient_batch_all_succeed():
    async def worker(x: int) -> int:
        await asyncio.sleep(0.002)
        return x * 2

    res = asyncio.run(resilient_batch([1, 2, 3], worker, timeout_s=0.5))
    assert res["errors"] == []
    assert res["ok"] == [
        {"index": 0, "item": 1, "result": 2},
        {"index": 1, "item": 2, "result": 4},
        {"index": 2, "item": 3, "result": 6},
    ]


def test_resilient_batch_isolates_exception_and_timeout():
    async def worker(tag: str) -> str:
        if tag == "fail":
            raise RuntimeError("upstream 500")
        if tag == "slow":
            await asyncio.sleep(0.2)
            return "too late"
        await asyncio.sleep(0.005)
        return f"ok:{tag}"

    res = asyncio.run(resilient_batch(["a", "fail", "slow", "b"], worker, timeout_s=0.05))
    assert res["ok"] == [
        {"index": 0, "item": "a", "result": "ok:a"},
        {"index": 3, "item": "b", "result": "ok:b"},
    ]
    assert len(res["errors"]) == 2
    assert res["errors"][0]["index"] == 1
    assert res["errors"][0]["error_type"] == "RuntimeError"
    assert "upstream 500" in res["errors"][0]["message"]
    assert res["errors"][1]["index"] == 2
    assert res["errors"][1]["error_type"] == "TimeoutError"
    assert res["errors"][1]["message"]
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Комбинация wait_for и gather",
                    "content": "Оберни `worker_fn(item)` в `asyncio.wait_for(worker_fn(item), timeout=timeout_s)` внутри вспомогательной корутины и передай их в `asyncio.gather(..., return_exceptions=True)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Разделение результатов",
                    "content": "После `gather` пройди `for idx, (item, outcome) in enumerate(zip(items, raw_results)):` и проверь `isinstance(outcome, BaseException)`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Непустой message для TimeoutError",
                    "content": "У `TimeoutError` `str(exc)` может быть пустой строкой! Используй `str(outcome) or type(outcome).__name__`.",
                },
            ],
        },
        {
            "id": "m6-l5-async-queue-pipeline",
            "order": 5,
            "title": "Producer-Consumer конвейер на asyncio.Queue и Sentinel Shutdown",
            "lesson_type": "python",
            "xp": 150,
            "estimated_minutes": 30,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Backpressure и управляемое завершение воркеров\n\n"
                "Когда поток документов поступает быстрее, чем векторная БД успевает их индексировать, "
                "нужен буфер с ограниченной ёмкостью (**Backpressure**): **`asyncio.Queue(maxsize=K)`**.\n\n"
                "#### Как устроен надёжный Producer-Consumer:\n"
                "1. **Backpressure**: когда в очереди `maxsize` элементов, `await queue.put(...)` приостанавливает producer, пока воркеры не освободят место.\n"
                "2. **Unique Sentinel (`_SENTINEL = object()`)**: вместо `None` (который сам может быть валидным элементом потока!) "
                "producer кладёт в очередь `num_workers` уникальных объектов `_SENTINEL`. Получив его, воркер завершает цикл.\n"
                "3. **`task_done()` + `try/finally`**: каждый `get()` должен сопровождаться `queue.task_done()` (лучше в `finally`), чтобы `queue.join()` не завис навсегда."
            ),
            "worked_example_markdown": (
                "### Шаг за шагом: поток через `asyncio.Queue(maxsize=2)` и 2 воркера\n\n"
                "Пусть на вход пришли элементы `[\"A\", None]` (обрати внимание: `None` — валидный элемент!), `num_workers = 2`, `max_queue_size = 2`:\n\n"
                "1. **Инициализация:** `sentinel = object()` (уникальный объект в памяти, `None is not sentinel`), `queue = asyncio.Queue(maxsize=2)`, `results = {}`.\n"
                "2. **Старт воркеров:** запускаем 2 фоновые задачи `workers = [asyncio.create_task(_worker()) for _ in range(2)]`.\n"
                "3. **Producer кладёт задачи с индексом** (чтобы сохранить порядок при разной скорости воркеров):\n"
                "   - `await queue.put((0, \"A\"))`, `await queue.put((1, None))` (запоминаем `total = 2`).\n"
                "4. **Сигнал остановки:** кладём `sentinel` **ровно `num_workers` (2) раза** — по одному для каждого воркера!\n"
                "5. **Работа `_worker()`:**\n"
                "   - Берёт `payload = await queue.get()`.\n"
                "   - В `try`: если `payload is sentinel` → `return` (выход из воркера!). Иначе распаковывает `idx, item = payload` и сохраняет `results[idx] = await process_fn(item)`.\n"
                "   - В `finally`: **всегда** вызывает `queue.task_done()` (и для задач, и для `sentinel`!).\n"
                "6. **Финал:** `await queue.join()` (ждём 0 незавершённых задач), `await asyncio.gather(*workers)` и возвращаем `[results[i] for i in range(total)]`.\n\n"
                "> **Частая ошибка:** положить только 1 `sentinel` вместо `num_workers`, использовать `None` в качестве sentinel (сломается на `items=[\"a\", None]`), или забыть `queue.task_done()` в `finally` — тогда `queue.join()` зависнет навсегда."
            ),
            "official_docs": {
                "title": "asyncio.Queue — Producer-Consumer Queues",
                "url": "https://docs.python.org/3/library/asyncio-queue.html",
                "signature": "q = asyncio.Queue(maxsize=0) -> await q.put(item) / await q.get() / q.task_done()",
                "ru_explanation": (
                    "Асинхронная FIFO-очередь для координации producer и worker-корутин без ручных блокировок."
                ),
            },
            "notebook_prompt": {
                "note_number": "M6-05",
                "title": "Bounded asyncio.Queue & Sentinel Shutdown",
                "what_to_draw": (
                    "Нарисуй Producer -> `Queue(maxsize=4)` -> 3 Worker Tasks. "
                    "Покажи два состояния: (1) Backpressure (очередь полна -> Producer ждёт); (2) Shutdown (Producer кладёт 3 `_SENTINEL` -> каждый Worker выходит)."
                ),
                "why_it_matters": (
                    "Этот паттерн лежит в основе всех фоновых очередей индексации, стриминговых буферов и батч-воркеров."
                ),
            },
            "interview_trap": {
                "question": "Почему использовать `None` как sentinel-маркер остановки бывает опасно, и зачем в `asyncio.Queue` передавать `maxsize > 0`?",
                "ideal_answer": (
                    "Если `None` может встретиться среди реальных входных данных, воркер преждевременно завершится, оставив остаток очереди необработанным; "
                    "поэтому используют уникальный `object()`. `maxsize > 0` обеспечивает backpressure — ограничивает потребление RAM, замедляя producer под скорость consumer-ов."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй в `solution.py` конвейер:\n\n"
                "`async def run_pipeline(items: Iterable[T], process_fn: Callable[[T], Awaitable[R]], *, num_workers: int = 3, max_queue_size: int = 4) -> list[R]`\n\n"
                "**Требования и edge cases:**\n"
                "- Если `num_workers < 1` или `max_queue_size < 1`, выбрасывает `ValueError`.\n"
                "- Создаёт `queue: asyncio.Queue = asyncio.Queue(maxsize=max_queue_size)` и уникальный `_SENTINEL = object()`.\n"
                "- Запускает `num_workers` воркер-задач (`asyncio.create_task`).\n"
                "- Producer кладёт пары `(idx, item)` (или проверяет индекс, чтобы сохранить порядок результатов!) в `queue`, затем кладёт `num_workers` копий `_SENTINEL`.\n"
                "- Воркеры достают элементы, при `_SENTINEL` делают `task_done()` и выходят, иначе вызывают `await process_fn(item)`, сохраняют результат по индексу `idx` и вызывают `task_done()`.\n"
                "- Дожидается завершения очереди и всех воркеров (`await asyncio.gather(*workers)`), возвращает список результатов в исходном порядке `items`.\n"
                "- Должен корректно обрабатывать пустой `items` (`[]`) и `None` как валидный элемент внутри `items`!"
            ),
            "starter_code": '''import asyncio
from collections.abc import Awaitable, Callable, Iterable
from typing import Any, TypeVar

T = TypeVar("T")
R = TypeVar("R")


async def run_pipeline(
    items: Iterable[T],
    process_fn: Callable[[T], Awaitable[R]],
    *,
    num_workers: int = 3,
    max_queue_size: int = 4,
) -> list[R]:
    # Шаг 1: проверь num_workers >= 1 и max_queue_size >= 1 (иначе ValueError)
    # Шаг 2: создай sentinel = object(), queue = asyncio.Queue(maxsize=max_queue_size) и results: dict[int, R] = {}
    # Шаг 3: реализуй async def _worker() с while True, queue.get(), выходом при payload is sentinel и queue.task_done() в finally
    # Шаг 4: запусти workers = [asyncio.create_task(_worker()) for _ in range(num_workers)]
    # Шаг 5: положи все (idx, item) в queue, затем num_workers штук sentinel; дождись queue.join(), gather(*workers) и верни [results[i] for i in range(total)]
    raise NotImplementedError
''',
            "reference_solution": '''import asyncio
from collections.abc import Awaitable, Callable, Iterable
from typing import Any, TypeVar

T = TypeVar("T")
R = TypeVar("R")


async def run_pipeline(
    items: Iterable[T],
    process_fn: Callable[[T], Awaitable[R]],
    *,
    num_workers: int = 3,
    max_queue_size: int = 4,
) -> list[R]:
    if num_workers < 1:
        raise ValueError("num_workers must be >= 1")
    if max_queue_size < 1:
        raise ValueError("max_queue_size must be >= 1")

    sentinel = object()
    queue: asyncio.Queue[Any] = asyncio.Queue(maxsize=max_queue_size)
    results: dict[int, R] = {}

    async def _worker() -> None:
        while True:
            payload = await queue.get()
            try:
                if payload is sentinel:
                    return
                idx, item = payload
                results[idx] = await process_fn(item)
            finally:
                queue.task_done()

    workers = [asyncio.create_task(_worker()) for _ in range(num_workers)]

    total = 0
    for idx, item in enumerate(items):
        total += 1
        await queue.put((idx, item))

    for _ in range(num_workers):
        await queue.put(sentinel)

    await queue.join()
    await asyncio.gather(*workers)
    return [results[i] for i in range(total)]
''',
            "test_code": '''import asyncio
import pytest
from solution import run_pipeline


def test_run_pipeline_validates_args_and_empty():
    async def noop(x):
        return x

    with pytest.raises(ValueError):
        asyncio.run(run_pipeline([1], noop, num_workers=0))
    with pytest.raises(ValueError):
        asyncio.run(run_pipeline([1], noop, max_queue_size=0))

    assert asyncio.run(run_pipeline([], noop)) == []


def test_run_pipeline_preserves_order_and_concurrency():
    async def run():
        active = 0
        max_active = 0

        async def process(x: int) -> int:
            nonlocal active, max_active
            active += 1
            max_active = max(max_active, active)
            await asyncio.sleep(0.015 if x % 2 == 0 else 0.005)
            active -= 1
            return x * 10

        out = await run_pipeline(range(8), process, num_workers=3, max_queue_size=2)
        return out, max_active

    out, max_active = asyncio.run(run())
    assert out == [i * 10 for i in range(8)]
    assert 1 <= max_active <= 3


def test_run_pipeline_supports_none_items_via_unique_sentinel():
    async def process(x):
        return "NULL" if x is None else str(x)

    res = asyncio.run(run_pipeline(["a", None, "b", None], process, num_workers=2, max_queue_size=2))
    assert res == ["a", "NULL", "b", "NULL"]


def test_run_pipeline_accepts_lazy_generator_input():
    async def process(x: int) -> int:
        return x + 1

    gen = (i for i in range(5))
    res = asyncio.run(run_pipeline(gen, process, num_workers=2, max_queue_size=2))
    assert res == [1, 2, 3, 4, 5]
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Уникальный Sentinel и сохранение порядка",
                    "content": "Создай `sentinel = object()`, а в очередь клади кортежи `(idx, item)`. Результаты складывай в словарь `results[idx] = ...`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Жизненный цикл воркера",
                    "content": "Внутри `_worker`: `payload = await queue.get()`, затем `try: if payload is sentinel: return; idx, item = payload; results[idx] = await process_fn(item)` и `finally: queue.task_done()`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Завершение конвейера",
                    "content": "После помещения всех `(idx, item)` положи `num_workers` штук `sentinel`, дождись `await queue.join()` и `await asyncio.gather(*workers)`.",
                },
            ],
        },
    ],
}
