"""Module 3: Algorithms, Data Structures (DSA) & Big O Complexity."""

from __future__ import annotations

MODULE: dict = {
    "id": "m3-dsa-algorithms",
    "order": 3,
    "code": "M3",
    "tier": "junior",
    "title": "Алгоритмы, структуры данных (DSA) и Big O",
    "subtitle": "Технический скрининг Google, Яндекс и Ozon: оценка сложности O(n), хэш-таблицы, два указателя, бинарный поиск, стек и обход графов.",
    "grade_unlocked": "L2: Junior: CS, DSA & Testing",
    "skills": [
        "Big O и HashMap",
        "Two Pointers и Sliding Window",
        "Бинарный поиск по ответу",
        "Stack и Monotonic Deque",
        "BFS и DFS на графах",
    ],
    "ai_setup_required": "none",
    "boss": {
        "id": "boss-m3",
        "title": "Boss M3: In-Memory движок индексации и планирования задач",
        "workspace_dir": "student_workspace/foundations_m3_dsa_index",
        "xp_reward": 280,
        "deliverables": ["search_index.py"],
        "description_markdown": (
            "### Финальный проект M3 — In-Memory движок индексации и планирования задач\n\n"
            "В продакшн-очередях и оркестраторах (вроде Airflow, Temporal или внутренних воркеров Ozon/Яндекса) "
            "планировщик должен мгновенно находить задачи по тегам, выбирать пачки по диапазону приоритета "
            "и выстраивать безопасный порядок запуска зависимостей без бесконечных циклов.\n\n"
            "#### Что нужно реализовать в `student_workspace/foundations_m3_dsa_index/search_index.py`:\n"
            "Класс **`InMemoryTaskIndex`**:\n"
            "1. **`add_task(task_id, priority, tags=(), depends_on=()) -> None`**:\n"
            "   - Очищает `task_id` через `.strip()`. Если ID пустой или уже зарегистрирован — выбрасывает `ValueError`.\n"
            "   - Нормализует `tags` (`.strip().lower()`, без пустых строк, уникальные в отсортированном `tuple`) "
            "и `depends_on` (`.strip()`, без пустых строк, уникальные в отсортированном `tuple`).\n"
            "   - Сохраняет `TaskRecord` в `self._tasks` (`O(1)` доступ), пополняет инвертированный индекс "
            "`self._tag_index[tag]` (`set[str]`) и вставляет `(priority, clean_id)` в `self._priority_entries` через `bisect.insort`.\n"
            "2. **`search_by_all_tags(required_tags) -> list[str]`**:\n"
            "   - Нормализует `required_tags` (`.strip().lower()`, без пустых). Если тегов нет — возвращает `[]`.\n"
            "   - Если хотя бы одного тега нет в инвертированном индексе — сразу возвращает `[]` за `O(1)`.\n"
            "   - Пересекает множества `set` (начиная с самого маленького по размеру) и возвращает `sorted(...)`.\n"
            "3. **`query_priority_range(min_priority, max_priority) -> list[str]`**:\n"
            "   - Если `min_priority > max_priority`, возвращает `[]`.\n"
            "   - Находит левую границу `(min_priority, \"\")` и правую `(max_priority + 1, \"\")` через `bisect_left` "
            "и возвращает список `task_id` из среза в порядке `(priority, task_id)`.\n"
            "4. **`build_execution_plan(target_task_id) -> list[str]`**:\n"
            "   - Строит топологический план запуска для `target_task_id` и всех его транзитивных зависимостей "
            "через 3-цветный пост-ордер DFS.\n"
            "   - Если `target_task_id` или любая задача из его цепочки `depends_on` не найдена — выбрасывает `KeyError`.\n"
            "   - Если обнаружен цикл (например, `A -> B -> A` или `A -> A`) — выбрасывает `ValueError`.\n"
            "   - Все зависимости идут в плане **раньше** зависящих от них задач, а `target_task_id` — последним."
        ),
        "notebook_blueprint": (
            "Нарисуй 3 структуры внутри InMemoryTaskIndex:\n"
            "1) _tag_index: {'gpu': {'t1', 't3'}, 'etl': {'t3'}} -> пересечение множеств O(min_set)\n"
            "2) _priority_entries: [(1, 't2'), (5, 't1'), (5, 't3'), (9, 't4')] -> bisect_left границы [lo:hi]\n"
            "3) 3-цветный DFS (White=0 -> Gray=1 -> Black=2): ребро в Gray = ValueError('cycle'), выход в Black = append в план."
        ),
        "test_code": """import pytest

from search_index import InMemoryTaskIndex


def test_add_task_and_tag_inverted_index():
    idx = InMemoryTaskIndex()
    idx.add_task("ingest", priority=3, tags=["ETL", "  gpu ", ""])
    idx.add_task("embed", priority=7, tags=["GPU", "rag"], depends_on=["ingest"])
    idx.add_task("rerank", priority=7, tags=["gpu", "RAG", "prod"], depends_on=["embed"])

    assert idx.search_by_all_tags(["gpu"]) == ["embed", "ingest", "rerank"]
    assert idx.search_by_all_tags(["  RAG ", "GPU"]) == ["embed", "rerank"]
    assert idx.search_by_all_tags(["gpu", "nonexistent"]) == []
    assert idx.search_by_all_tags(["   ", ""]) == []

    with pytest.raises(ValueError):
        idx.add_task("ingest", priority=1)
    with pytest.raises(ValueError):
        idx.add_task("   ", priority=1)


def test_query_priority_range_uses_sorted_order():
    idx = InMemoryTaskIndex()
    idx.add_task("task_c", priority=5, tags=["core"])
    idx.add_task("task_a", priority=5, tags=["core"])
    idx.add_task("task_low", priority=1, tags=["bg"])
    idx.add_task("task_high", priority=10, tags=["urgent"])

    assert idx.query_priority_range(2, 8) == ["task_a", "task_c"]
    assert idx.query_priority_range(1, 5) == ["task_low", "task_a", "task_c"]
    assert idx.query_priority_range(8, 2) == []
    assert idx.query_priority_range(11, 20) == []


def test_build_execution_plan_topological_and_errors():
    idx = InMemoryTaskIndex()
    idx.add_task("fetch_raw", priority=2)
    idx.add_task("clean_text", priority=4, depends_on=["fetch_raw"])
    idx.add_task("chunk_docs", priority=5, depends_on=["fetch_raw"])
    idx.add_task("build_vectors", priority=8, depends_on=["chunk_docs", "clean_text"])
    idx.add_task("unrelated_job", priority=1)

    plan = idx.build_execution_plan("build_vectors")
    assert plan == ["fetch_raw", "chunk_docs", "clean_text", "build_vectors"]
    assert "unrelated_job" not in plan

    with pytest.raises(KeyError):
        idx.build_execution_plan("unknown_task")

    idx.add_task("broken_dep", priority=3, depends_on=["missing_upstream"])
    with pytest.raises(KeyError):
        idx.build_execution_plan("broken_dep")


def test_build_execution_plan_detects_cycles():
    idx = InMemoryTaskIndex()
    idx.add_task("step_a", priority=5, depends_on=["step_c"])
    idx.add_task("step_b", priority=5, depends_on=["step_a"])
    idx.add_task("step_c", priority=5, depends_on=["step_b"])
    idx.add_task("self_loop", priority=5, depends_on=["self_loop"])

    with pytest.raises(ValueError):
        idx.build_execution_plan("step_c")
    with pytest.raises(ValueError):
        idx.build_execution_plan("self_loop")
""",
    },
    "lessons": [
        {
            "id": "m3-l1-big-o-hashmap-lookup",
            "order": 1,
            "title": "Big O и хэш-таблицы: как превратить O(n²) в один проход O(n)",
            "lesson_type": "python",
            "xp": 100,
            "estimated_minutes": 15,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Почему код, который «работает на 10 элементах», вешает продакшн\n\n"
                "На техническом скрининге в Google, Яндекс и Ozon интервьюер всегда спрашивает: "
                "*«Какова асимптотическая сложность по времени (Time) и по памяти (Space)?»*\n\n"
                "**Big O** показывает, как растёт число операций при росте размера входа `n`:\n"
                "- **`O(1)` (константное время)** — время не зависит от размера коллекции: чтение `nums[i]`, "
                "проверка `key in my_dict` или `item in my_set` (в среднем за счёт хэш-функции).\n"
                "- **`O(n)` (линейное время)** — один или два независимых прохода по списку длины `n`. "
                "При `n = 100_000` это ~`10⁵` операций (доли миллисекунды).\n"
                "- **`O(n²)` (квадратичное время)** — вложенный цикл `for i ... for j ...` или проверка `x in some_list` "
                "**внутри** цикла `for`. При `n = 100_000` это `10¹⁰` операций — сервис зависает на десятки секунд!\n\n"
                "#### Главное оружие против `O(n²)` — `dict` и `set`\n"
                "Проверка `x in some_list` сканирует список слева направо за `O(n)`. "
                "Проверка `x in some_dict` или `x in some_set` вычисляет `hash(x)` и сразу прыгает в нужную ячейку памяти за **`O(1)`**.\n\n"
                "Поэтому две классические задачи решаются за `O(n)`:\n"
                "1. **Поиск пары с заданной суммой (One-Pass HashMap):** идём по массиву один раз и для каждого числа `val` "
                "спрашиваем словарь `seen`: *«Мы уже видели недостающее слагаемое `need = target - val`?»*\n"
                "2. **Первый уникальный элемент (Two-Pass Frequency Map):** первым проходом считаем частоты `counts[token]`, "
                "вторым проходом возвращаем первый элемент с `counts[token] == 1` (`O(n) + O(n) = O(n)`)."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: поиск пары суммы за один проход `O(n)`\n\n"
                "**Вход:** `nums = [4, 11, 7, 2, 7]`, `target = 9`.\n\n"
                "```python\n"
                "def find_pair_sum(nums: list[int], target: int) -> tuple[int, int] | None:\n"
                "    seen: dict[int, int] = {}  # число -> самый первый индекс, где оно встретилось\n"
                "    for idx, val in enumerate(nums):\n"
                "        need = target - val\n"
                "        if need in seen:\n"
                "            return (seen[need], idx)\n"
                "        if val not in seen:\n"
                "            seen[val] = idx\n"
                "    return None\n"
                "```\n\n"
                "**Пошаговая трассировка:**\n\n"
                "| Шаг (`idx`) | `val` | `need = 9 - val` | `need in seen`? | Словарь `seen` после шага |\n"
                "| :--- | :--- | :--- | :--- | :--- |\n"
                "| `0` | `4` | `5` | Нет | `{4: 0}` |\n"
                "| `1` | `11` | `-2` | Нет | `{4: 0, 11: 1}` |\n"
                "| `2` | `7` | `2` | Нет | `{4: 0, 11: 1, 7: 2}` |\n"
                "| `3` | `2` | `7` | **Да (`seen[7] == 2`)** | Сразу `return (2, 3)`! |\n\n"
                "> **Важная деталь:** мы проверяем `need in seen` **до** записи `seen[val] = idx`, "
                "поэтому число не сложит само себя с собой (например, при `target = 8` элемент `4` на индексе `0` не вернёт `(0, 0)`)."
            ),
            "official_docs": {
                "title": "Python Wiki & Docs — TimeComplexity of dict and set",
                "url": "https://docs.python.org/3/library/stdtypes.html#mapping-types-dict",
                "signature": "key in dict -> O(1) avg | dict.get(key, default) -> O(1) avg",
                "ru_explanation": (
                    "Словари `dict` и множества `set` в CPython реализованы как открыто-адресуемые хэш-таблицы: "
                    "поиск, вставка и удаление выполняются за амортизированное O(1), расходуя O(n) дополнительной памяти."
                ),
            },
            "notebook_prompt": {
                "note_number": "M3-01",
                "title": "Размен памяти O(n) на скорость O(n) через HashMap",
                "what_to_draw": (
                    "Нарисуй рядом две схемы для массива из n элементов: квадратную сетку n×n для двойного цикла O(n²) "
                    "и одну стрелку вдоль массива со словарём `seen = {число: индекс}` для O(n)."
                ),
                "why_it_matters": (
                    "Скрытый `if x in my_list:` внутри цикла `for` — причина №1 деградации микросервисов и провала алгоритмической секции."
                ),
            },
            "interview_trap": {
                "question": "Какова сложность поиска в `dict` в худшем случае и какие типы данных могут быть ключами словаря в Python?",
                "ideal_answer": (
                    "В среднем поиск в `dict` стоит `O(1)`, а в теоретическом худшем случае при коллизиях всех хэшей — `O(n)` "
                    "(в Python от намеренных коллизий защищает рандомизация `PYTHONHASHSEED` / SipHash). "
                    "Ключом может быть только хэшируемый (неизменяемый) объект с неизменным `__hash__` и `__eq__`: "
                    "`str`, `int`, `tuple` из неизменяемых элементов, `frozenset`, но НЕ `list`, `dict` или `set`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две `O(n)` функции в `solution.py` без вложенных циклов:\n\n"
                "1. **`find_pair_sum(nums: list[int], target: int) -> tuple[int, int] | None`**:\n"
                "   - Пройди по `nums` слева направо за один проход со словарём `seen: dict[int, int]`.\n"
                "   - Как только для текущего `val` на позиции `idx` в `seen` уже есть `target - val`, "
                "сразу верни кортеж индексов `(seen[target - val], idx)`.\n"
                "   - Если `val` ещё нет в `seen`, сохрани его самый ранний индекс `seen[val] = idx`.\n"
                "   - Если подходящей пары нет — верни `None`.\n\n"
                "2. **`first_unique_token(tokens: list[str]) -> str | None`**:\n"
                "   - Найди и верни первую строку в списке `tokens`, которая встречается в нём **ровно 1 раз**.\n"
                "   - Если список пуст или все строки повторяются — верни `None`."
            ),
            "starter_code": '''def find_pair_sum(nums: list[int], target: int) -> tuple[int, int] | None:
    # Шаг 1: создай словарь seen: dict[int, int] = {}
    # Шаг 2: пройди через for idx, val in enumerate(nums): и вычисли need = target - val
    # Шаг 3: если need in seen — верни (seen[need], idx); иначе сохрани самый ранний индекс для val
    # Шаг 4: если цикл завершился без находки — верни None
    pass


def first_unique_token(tokens: list[str]) -> str | None:
    # Шаг 1: посчитай количество вхождений каждого токена в словаре counts: dict[str, int] = {}
    # Шаг 2: пройди по tokens во второй раз и верни первый токен с counts[token] == 1
    # Шаг 3: если уникальных токенов нет — верни None
    pass
''',
            "reference_solution": '''def find_pair_sum(nums: list[int], target: int) -> tuple[int, int] | None:
    seen: dict[int, int] = {}
    for idx, val in enumerate(nums):
        need = target - val
        if need in seen:
            return (seen[need], idx)
        if val not in seen:
            seen[val] = idx
    return None


def first_unique_token(tokens: list[str]) -> str | None:
    counts: dict[str, int] = {}
    for token in tokens:
        counts[token] = counts.get(token, 0) + 1
    for token in tokens:
        if counts[token] == 1:
            return token
    return None
''',
            "test_code": '''from solution import find_pair_sum, first_unique_token


def test_find_pair_sum_basic_and_duplicates():
    assert find_pair_sum([2, 7, 11, 15], 9) == (0, 1)
    assert find_pair_sum([3, 3], 6) == (0, 1)
    assert find_pair_sum([4, 4, 5], 9) == (0, 2)
    assert find_pair_sum([-5, 12, -3, 8], 3) == (0, 3)


def test_find_pair_sum_no_self_pairing_and_missing():
    assert find_pair_sum([4, 1, 2], 8) is None
    assert find_pair_sum([10], 10) is None
    assert find_pair_sum([], 0) is None


def test_find_pair_sum_linear_scale():
    large = list(range(15_000))
    assert find_pair_sum(large, 14_998 + 14_999) == (14_998, 14_999)


def test_first_unique_token():
    assert first_unique_token(["err", "warn", "info", "err", "warn", "debug"]) == "info"
    assert first_unique_token(["a", "b", "a", "b"]) is None
    assert first_unique_token([]) is None
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Проверяй seen ДО сохранения текущего элемента",
                    "content": "Если сначала проверить `if (target - val) in seen:`, а только потом делать `if val not in seen: seen[val] = idx`, элемент никогда не образует пару сам с собой, а дубликаты вроде `[3, 3]` сработают корректно.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Два линейных прохода — это всё ещё O(n)",
                    "content": "В `first_unique_token` не вызывай `tokens.count(t)` внутри цикла (это даст `O(n²)`!). Сначала собери словарь частот `counts[t] = counts.get(t, 0) + 1`, а вторым циклом найди первый `counts[t] == 1`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Скелет обеих функций",
                    "content": "В `find_pair_sum`: `need = target - val`; `if need in seen: return (seen[need], idx)`; `seen.setdefault(val, idx)`. В `first_unique_token`: два цикла `for token in tokens:` со словарём `counts`.",
                },
            ],
        },
        {
            "id": "m3-l2-two-pointers-sliding-window",
            "order": 2,
            "title": "Two Pointers и Sliding Window: подотрезки без пересчёта с нуля",
            "lesson_type": "python",
            "xp": 105,
            "estimated_minutes": 15,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Скользящее окно (Sliding Window): почему два цикла дают `O(n)`, а не `O(n²)`\n\n"
                "Представь поток метрик RPS или токенов контекста LLM, где нужно анализировать непрерывные подотрезки (окна):\n"
                "1. **Окно фиксированной длины `k`:** если на каждом шаге считать `sum(nums[i : i + k])`, "
                "мы заново складываем `k` чисел `n` раз — это `O(n * k)`. "
                "А если хранить сумму текущего окна `window_sum`, то при сдвиге на 1 шаг вправо достаточно "
                "**прибавить новый правый элемент и вычесть ушедший левый**:\n"
                "   `window_sum += nums[right] - nums[right - k]` (`O(1)` на шаг, `O(n)` суммарно!).\n"
                "2. **Плавающее окно (Two Pointers `left` и `right`):** правый указатель `right` расширяет окно на каждом шаге. "
                "Если инвариант окна нарушен (например, появился дубликат в множестве `window: set[str]`), "
                "левый указатель `left` сжимает окно (`window.remove(items[left]); left += 1`), пока дубликат не уйдёт.\n\n"
                "#### Почему амортизированная сложность равна `O(n)`?\n"
                "Хотя внутри `for right ...` стоит `while ...: left += 1`, указатель `left` **никогда не двигается назад**. "
                "За всю работу функции `right` сделает `n` шагов, и `left` сделает максимум `n` шагов — итого не более `2n` операций (`O(n)`)."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: самое длинное окно без повторов\n\n"
                "**Вход:** `items = [\"a\", \"b\", \"c\", \"b\", \"d\"]`.\n\n"
                "```python\n"
                "def longest_unique_window(items: list[str]) -> int:\n"
                "    window: set[str] = set()\n"
                "    left = 0\n"
                "    best = 0\n"
                "    for right, item in enumerate(items):\n"
                "        while item in window:\n"
                "            window.remove(items[left])\n"
                "            left += 1\n"
                "        window.add(item)\n"
                "        best = max(best, right - left + 1)\n"
                "    return best\n"
                "```\n\n"
                "**Трассировка указателей `[left..right]`:**\n"
                "1. `right=0 ('a')`: `window={'a'}`, `left=0`, длина `1`, `best=1`.\n"
                "2. `right=1 ('b')`: `window={'a','b'}`, `left=0`, длина `2`, `best=2`.\n"
                "3. `right=2 ('c')`: `window={'a','b','c'}`, `left=0`, длина `3`, `best=3`.\n"
                "4. `right=3 ('b')`: `'b'` уже в `window`! Цикл `while` удаляет `items[0]='a'` (`left=1`), "
                "затем удаляет `items[1]='b'` (`left=2`). Добавляем `'b'` → окно `['c', 'b']`, длина `2`, `best=3`.\n"
                "5. `right=4 ('d')`: окно `['c', 'b', 'd']`, `left=2`, длина `4 - 2 + 1 = 3`, `best=3`.\n\n"
                "**Итог:** `3`."
            ),
            "official_docs": {
                "title": "Python Docs — Built-in Set Types (set.add / set.remove)",
                "url": "https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset",
                "signature": "s.add(elem) -> O(1) | s.remove(elem) -> O(1) | elem in s -> O(1)",
                "ru_explanation": (
                    "Множество `set` позволяет за O(1) проверять наличие элемента в текущем скользящем окне, "
                    "добавлять правый элемент и удалять левый при сжатии окна."
                ),
            },
            "notebook_prompt": {
                "note_number": "M3-02",
                "title": "Гусеница Sliding Window: расширение right и сжатие left",
                "what_to_draw": (
                    "Нарисуй ленту массива `['a', 'b', 'c', 'b', 'd']`, рамку окна от `left` до `right` и подпиши формулу длины окна: "
                    "`length = right - left + 1`."
                ),
                "why_it_matters": (
                    "Ошибка на единицу (`right - left` вместо `right - left + 1`) и инициализация `best = 0` на отрицательных числах — классические ловушки на собеседовании."
                ),
            },
            "interview_trap": {
                "question": "Почему в задаче максимальной суммы окна нельзя инициализировать `best = 0`?",
                "ideal_answer": (
                    "Если все числа в массиве отрицательные (например, `[-8, -3, -5]`, `k = 2`), реальная максимальная сумма окна равна `-8`, "
                    "а `best = 0` вернёт несуществующий ноль. Инициализировать `best` нужно суммой первого реального окна `sum(nums[:k])`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две функции скользящего окна за `O(n)` в `solution.py`:\n\n"
                "1. **`longest_unique_window(items: list[str]) -> int`**:\n"
                "   - Верни максимальную длину непрерывного подсписка `items`, в котором все строки уникальны.\n"
                "   - Для пустого списка верни `0`.\n\n"
                "2. **`max_window_sum(nums: list[int], k: int) -> int | None`**:\n"
                "   - Найди максимальную сумму непрерывного окна длины ровно `k`.\n"
                "   - Если `k <= 0` или `k > len(nums)` — верни `None`.\n"
                "   - Не пересчитывай `sum(...)` на каждом сдвиге: обновляй `window_sum += nums[right] - nums[right - k]`."
            ),
            "starter_code": '''def longest_unique_window(items: list[str]) -> int:
    # Шаг 1: создай window: set[str] = set(), left = 0 и best = 0
    # Шаг 2: двигай right по enumerate(items); пока item in window — удаляй items[left] и двигай left += 1
    # Шаг 3: добавляй item в window и обновляй best = max(best, right - left + 1)
    pass


def max_window_sum(nums: list[int], k: int) -> int | None:
    # Шаг 1: если k <= 0 или k > len(nums) — верни None
    # Шаг 2: посчитай стартовое окно window_sum = sum(nums[:k]) и best = window_sum
    # Шаг 3: для right от k до len(nums) - 1 обновляй window_sum и best за O(1)
    pass
''',
            "reference_solution": '''def longest_unique_window(items: list[str]) -> int:
    window: set[str] = set()
    left = 0
    best = 0
    for right, item in enumerate(items):
        while item in window:
            window.remove(items[left])
            left += 1
        window.add(item)
        curr_len = right - left + 1
        if curr_len > best:
            best = curr_len
    return best


def max_window_sum(nums: list[int], k: int) -> int | None:
    if k <= 0 or k > len(nums):
        return None
    window_sum = sum(nums[:k])
    best = window_sum
    for right in range(k, len(nums)):
        window_sum += nums[right] - nums[right - k]
        if window_sum > best:
            best = window_sum
    return best
''',
            "test_code": '''from solution import longest_unique_window, max_window_sum


def test_longest_unique_window():
    assert longest_unique_window(["a", "b", "c", "b", "d"]) == 3
    assert longest_unique_window(["x", "x", "x"]) == 1
    assert longest_unique_window(["p", "w", "w", "k", "e", "w"]) == 3
    assert longest_unique_window([]) == 0


def test_max_window_sum_positive_and_all_negative():
    assert max_window_sum([2, 1, 5, 1, 3, 2], 3) == 9
    assert max_window_sum([-10, -4, -2, -9], 2) == -6
    assert max_window_sum([7, 3], 2) == 10


def test_max_window_sum_invalid_k():
    assert max_window_sum([1, 2, 3], 0) is None
    assert max_window_sum([1, 2, 3], -2) is None
    assert max_window_sum([1, 2, 3], 4) is None
    assert max_window_sum([], 1) is None
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Как сжимать окно при повторе",
                    "content": "В `longest_unique_window` используй `while item in window:` (а не `if`!), потому что дубликат может стоять не на самом левом краю, а посередине окна.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Отрицательные числа в max_window_sum",
                    "content": "После проверки `if k <= 0 or k > len(nums): return None` положи `window_sum = sum(nums[:k])` и `best = window_sum`. Тогда даже массив из одних отрицательных чисел даст точный максимум.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Формула сдвига фиксированного окна",
                    "content": "В цикле `for right in range(k, len(nums)):` делай `window_sum += nums[right] - nums[right - k]` и `best = max(best, window_sum)`.",
                },
            ],
        },
        {
            "id": "m3-l3-binary-search-answer",
            "order": 3,
            "title": "Бинарный поиск и Binary Search по монотонному ответу",
            "lesson_type": "python",
            "xp": 110,
            "estimated_minutes": 18,
            "difficulty": "beginner",
            "theory_markdown": (
                "### От поиска в отсортированном массиве к поиску по ответу `O(log M)`\n\n"
                "Классический **бинарный поиск (`lower_bound`)** ищет в отсортированном списке первый индекс `i`, "
                "где `sorted_nums[i] >= target`, отсекая половину диапазона на каждом шаге (`O(log n)`): "
                "для миллиарда элементов (`10⁹`) нужно всего **30 сравнений**!\n\n"
                "#### Любимый паттерн Google и Ozon: Бинарный поиск по ответу\n"
                "Иногда отсортированного массива вообще нет, но есть **монотонное условие `can_finish(capacity)`**:\n"
                "- Если GPU-воркер со скоростью `capacity` задач/час **не успевает** обработать все батчи за `max_hours` (`False`), "
                "то любая меньшая скорость тем более даст `False`.\n"
                "- Если со скоростью `capacity` он **успевает** (`True`), то любая бóльшая скорость тоже даст `True`.\n\n"
                "Шкала возможных ответов от `1` до `max(batches)` выглядит как:\n"
                "`[False, False, False, True, True, True]` — и нам нужна **самая первая точка `True`**!\n\n"
                "#### Инвариант без бесконечных циклов (`lo < hi`)\n"
                "- `mid = (lo + hi) // 2`\n"
                "- Если `mid` подходит (`True`): ответ `<= mid`, сдвигаем правую границу **`hi = mid`**.\n"
                "- Если `mid` мал (`False`): ответ строго `> mid`, сдвигаем левую границу **`lo = mid + 1`**.\n"
                "Когда `lo == hi`, мы нашли точный минимальный ответ.\n\n"
                "*Полезная формула целочисленного округления вверх (`ceil(a / b)` без погрешности `float`):* `(a + b - 1) // b`."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: минимальная мощность воркера\n\n"
                "**Вход:** `batches = [6, 11, 8]`, `max_hours = 5`.\n"
                "За один час воркер обрабатывает до `cap` элементов **из одного батча** "
                "(остаток мощности на следующий батч в тот же час не переносится). Значит батч размера `b` требует `(b + cap - 1) // cap` часов.\n\n"
                "**Границы ответа:** `lo = 1`, `hi = max(batches) = 11`.\n\n"
                "| Шаг | `[lo, hi]` | `mid` | Часы по батчам `(b + mid - 1) // mid` | Сумма `<= 5`? | Новые границы |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| 1 | `[1, 11]` | `6` | `1 + 2 + 2 = 5` | **Да (`5 <= 5`)** | `hi = 6` → `[1, 6]` |\n"
                "| 2 | `[1, 6]` | `3` | `2 + 4 + 3 = 9` | Нет (`9 > 5`) | `lo = 4` → `[4, 6]` |\n"
                "| 3 | `[4, 6]` | `5` | `2 + 3 + 2 = 7` | Нет (`7 > 5`) | `lo = 6` → `[6, 6]` |\n\n"
                "Цикл `while lo < hi:` завершается при `lo == hi == 6`. Минимальная мощность: **`6`**."
            ),
            "official_docs": {
                "title": "Python Docs — bisect (Array bisection algorithm)",
                "url": "https://docs.python.org/3/library/bisect.html",
                "signature": "bisect.bisect_left(a, x, lo=0, hi=len(a))",
                "ru_explanation": (
                    "Стандартный модуль `bisect` реализует `lower_bound` (`bisect_left`) и `upper_bound` (`bisect_right`) на полуинтервале `[lo, hi)`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M3-03",
                "title": "Граница False -> True в бинарном поиске",
                "what_to_draw": (
                    "Нарисуй ось ответов `[F, F, F, T, T, T]`, стрелку на первый `T` и две ветки обновления полуинтервала `[lo, hi]`: "
                    "`True -> hi = mid`, `False -> lo = mid + 1`."
                ),
                "why_it_matters": (
                    "Написание `lo = mid` вместе с `mid = (lo + hi) // 2` приводит к бесконечному зависанию при `hi == lo + 1`."
                ),
            },
            "interview_trap": {
                "question": "Почему при проверке `ceil(batch / mid)` опасно писать `math.ceil(batch / mid)` для очень больших целых чисел (`> 2^53`)?",
                "ideal_answer": (
                    "Оператор `/` переводит `int` в 64-битный `float` (IEEE 754), у которого всего 53 бита мантиссы. "
                    "На числах порядка `10^16` деление через `float` теряет младшие биты и может ошибиться на 1. "
                    "Целочисленная формула `(batch + mid - 1) // mid` работает в точной арифметике `int` произвольной длины."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две функции бинарного поиска в `solution.py`:\n\n"
                "1. **`lower_bound(sorted_nums: list[int], target: int) -> int`**:\n"
                "   - Самостоятельно (через `lo = 0`, `hi = len(sorted_nums)` и `while lo < hi:`) найди самый левый индекс `i`, "
                "где `sorted_nums[i] >= target`.\n"
                "   - Если все элементы меньше `target`, верни `len(sorted_nums)`.\n\n"
                "2. **`min_worker_capacity(batches: list[int], max_hours: int) -> int`**:\n"
                "   - Если `batches` пуст — верни `0`.\n"
                "   - Если `max_hours < len(batches)` (нельзя даже начать каждый батч в отдельный час) — выброси `ValueError`.\n"
                "   - Через бинарный поиск по ответу от `lo = 1` до `hi = max(batches)` найди минимальную целую скорость `capacity`, "
                "при которой `sum((b + capacity - 1) // capacity for b in batches) <= max_hours`."
            ),
            "starter_code": '''def lower_bound(sorted_nums: list[int], target: int) -> int:
    # Шаг 1: задай полуинтервал lo = 0 и hi = len(sorted_nums)
    # Шаг 2: пока lo < hi, считай mid = (lo + hi) // 2
    # Шаг 3: если sorted_nums[mid] >= target — сдвигай hi = mid, иначе lo = mid + 1
    # Шаг 4: верни lo
    pass


def min_worker_capacity(batches: list[int], max_hours: int) -> int:
    # Шаг 1: если not batches — верни 0; если max_hours < len(batches) — выброси ValueError
    # Шаг 2: задай границы ответа lo = 1 и hi = max(batches)
    # Шаг 3: бинарным поиском проверяй hours_needed = sum((b + mid - 1) // mid for b in batches) <= max_hours
    # Шаг 4: верни найденную минимальную скорость lo
    pass
''',
            "reference_solution": '''def lower_bound(sorted_nums: list[int], target: int) -> int:
    lo = 0
    hi = len(sorted_nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_nums[mid] >= target:
            hi = mid
        else:
            lo = mid + 1
    return lo


def min_worker_capacity(batches: list[int], max_hours: int) -> int:
    if not batches:
        return 0
    if max_hours < len(batches):
        raise ValueError("max_hours must be at least len(batches)")

    lo = 1
    hi = max(batches)
    while lo < hi:
        mid = (lo + hi) // 2
        hours_needed = sum((b + mid - 1) // mid for b in batches)
        if hours_needed <= max_hours:
            hi = mid
        else:
            lo = mid + 1
    return lo
''',
            "test_code": '''import pytest

from solution import lower_bound, min_worker_capacity


def test_lower_bound_duplicates_and_edges():
    assert lower_bound([1, 3, 3, 3, 7, 9], 3) == 1
    assert lower_bound([1, 3, 5, 7], 4) == 2
    assert lower_bound([1, 3, 5, 7], 0) == 0
    assert lower_bound([1, 3, 5, 7], 10) == 4
    assert lower_bound([], 5) == 0


def test_min_worker_capacity_monotonic_search():
    assert min_worker_capacity([6, 11, 8], 5) == 6
    assert min_worker_capacity([3, 6, 7, 11], 8) == 4
    assert min_worker_capacity([30, 11, 23, 4, 20], 5) == 30
    assert min_worker_capacity([1_000_000_000], 2) == 500_000_000


def test_min_worker_capacity_empty_and_impossible():
    assert min_worker_capacity([], 0) == 0
    with pytest.raises(ValueError):
        min_worker_capacity([5, 5, 5], 2)
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Одинаковый шаблон while lo < hi для обеих задач",
                    "content": "И в `lower_bound`, и в `min_worker_capacity` работает один и тот же шаблон поиска первого `True`: если условие выполнено — `hi = mid`, иначе `lo = mid + 1`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Сколько часов занимает один батч",
                    "content": "При мощности `mid` батч размера `b` занимает `(b + mid - 1) // mid` часов. Сложи это по всем `b in batches` и сравни `<= max_hours`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Проверка некорректного max_hours",
                    "content": "Не забудь в начале `min_worker_capacity`: `if not batches: return 0`, затем `if max_hours < len(batches): raise ValueError(...)`.",
                },
            ],
        },
        {
            "id": "m3-l4-stack-queue-monotonic",
            "order": 4,
            "title": "Stack, collections.deque и монотонный стек за O(n)",
            "lesson_type": "python",
            "xp": 120,
            "estimated_minutes": 18,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### LIFO-стек, FIFO-очередь и ловушка `list.pop(0)`\n\n"
                "- **Стек (LIFO — Last In, First Out):** в Python обычный `list` идеально работает как стек, "
                "потому что `stack.append(x)` и `stack.pop()` с правого конца стоят **`O(1)`**. "
                "Стек хранит незакрытые контексты: скобки в парсере JSON/кода, теги HTML, кадры вызовов.\n"
                "- **Очередь (FIFO — First In, First Out):** вызов `my_list.pop(0)` удаляет нулевой элемент и **сдвигает все остальные `n - 1` элементов влево за `O(n)`**! "
                "Для очереди всегда используй `collections.deque`: и `append()`, и `popleft()` работают за честные **`O(1)`**.\n\n"
                "#### Монотонный стек (Monotonic Stack)\n"
                "Классическая задача мониторинга и алгоритмических интервью: для каждого замера задержки `latencies[i]` "
                "найти, через сколько шагов впервые случится всплеск строго выше текущего (`latencies[j] > latencies[i]`).\n"
                "- Наивный двойной цикл ищет вправо для каждого `i` за `O(n²)`.\n"
                "- **Монотонно убывающий стек индексов** хранит индексы тех замеров, которые **ещё ждут** более высокого значения:\n"
                "  когда приходит новое число `curr`, оно закрывает сразу все элементы на вершине стека, которые строго меньше `curr` "
                "(`while stack and latencies[stack[-1]] < curr:`). Каждый индекс кладётся в стек 1 раз и вынимается максимум 1 раз → **`O(n)`**!"
            ),
            "worked_example_markdown": (
                "### Разобранный пример: монотонный стек для `next_greater_latency`\n\n"
                "**Вход:** `latencies = [120, 110, 130, 125]`.\n"
                "Изначально `ans = [0, 0, 0, 0]`, `stack = []` (храним **индексы**!).\n\n"
                "1. `i = 0, curr = 120`: стек пуст → кладём `0`. `stack = [0]`.\n"
                "2. `i = 1, curr = 110`: `latencies[0] = 120` не меньше `110` → кладём `1`. `stack = [0, 1]` (значения `[120, 110]` убывают).\n"
                "3. `i = 2, curr = 130`:\n"
                "   - Вершина `stack[-1] = 1` (`110 < 130`): `prev = stack.pop()` (`1`), `ans[1] = 2 - 1 = 1`.\n"
                "   - Новая вершина `stack[-1] = 0` (`120 < 130`): `prev = stack.pop()` (`0`), `ans[0] = 2 - 0 = 2`.\n"
                "   - Стек пуст → кладём `2`. `stack = [2]`.\n"
                "4. `i = 3, curr = 125`: `latencies[2] = 130` не меньше `125` → кладём `3`. `stack = [2, 3]`.\n\n"
                "Индексы `2` и `3` так и остались в стеке — у них `ans` остаётся `0`.\n"
                "**Ответ:** `[2, 1, 0, 0]`."
            ),
            "official_docs": {
                "title": "Python Docs — collections.deque",
                "url": "https://docs.python.org/3/library/collections.html#collections.deque",
                "signature": "deque.append(x) -> O(1) | deque.pop() -> O(1) | deque.popleft() -> O(1)",
                "ru_explanation": (
                    "`collections.deque` реализован как двусвязный список блоков фиксированного размера и обеспечивает O(1) добавление и удаление с обоих концов."
                ),
            },
            "notebook_prompt": {
                "note_number": "M3-04",
                "title": "Монотонный стек индексов vs list.pop(0)",
                "what_to_draw": (
                    "Нарисуй столбики высот `[120, 110, 130, 125]` и покажи, как высокий столбик `130` выталкивает из стека ожидающие индексы `1` и `0`."
                ),
                "why_it_matters": (
                    "Хранение в стеке индексов (а не самих значений!) позволяет одним вычитанием `i - prev_idx` узнавать расстояние до события."
                ),
            },
            "interview_trap": {
                "question": "Какова сложность цикла `while queue: queue.pop(0)` на списке из `n` элементов?",
                "ideal_answer": (
                    "Квадратичная `O(n²)`! Каждый `pop(0)` копирует оставшиеся указатели массива в памяти на одну позицию влево: "
                    "`(n - 1) + (n - 2) + ... + 1 = n(n - 1)/2`. Замена `list` на `collections.deque` и `popleft()` снижает сложность до `O(n)`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две стековые функции за `O(n)` в `solution.py`:\n\n"
                "1. **`is_valid_brackets(text: str) -> bool`**:\n"
                "   - Проверь корректность вложенности скобок трех типов: `()`, `[]`, `{}`.\n"
                "   - Любые другие символы в `text` (буквы, цифры, двоеточия, пробелы) просто игнорируй.\n"
                "   - Верни `True`, если каждая открывающая скобка закрыта парной скобкой в правильном порядке и незакрытых скобок не осталось; иначе `False`.\n\n"
                "2. **`next_greater_latency(latencies: list[int]) -> list[int]`**:\n"
                "   - Для каждого индекса `i` найди расстояние `j - i` до ближайшего справа элемента `j > i`, где `latencies[j] > latencies[i]`.\n"
                "   - Если справа нет строго большего значения — на позиции `i` должен стоять `0`."
            ),
            "starter_code": '''from collections import deque


def is_valid_brackets(text: str) -> bool:
    # Шаг 1: создай словарь пар закрывающая -> открывающая: {")": "(", "]": "[", "}": "{"} и стек stack = deque()
    # Шаг 2: пройди по символам text: открывающие клади в stack, для закрывающих проверяй вершину стека
    # Шаг 3: в конце верни True только если стек пуст
    pass


def next_greater_latency(latencies: list[int]) -> list[int]:
    # Шаг 1: подготовь result = [0] * len(latencies) и стек индексов stack = deque()
    # Шаг 2: для i, curr in enumerate(latencies): пока stack не пуст и latencies[stack[-1]] < curr,
    #        доставай prev_idx = stack.pop() и записывай result[prev_idx] = i - prev_idx
    # Шаг 3: добавляй текущий индекс i в stack и верни result
    pass
''',
            "reference_solution": '''from collections import deque


def is_valid_brackets(text: str) -> bool:
    pairs = {")": "(", "]": "[", "}": "{"}
    openers = set(pairs.values())
    stack: deque[str] = deque()

    for ch in text:
        if ch in openers:
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
    return len(stack) == 0


def next_greater_latency(latencies: list[int]) -> list[int]:
    result = [0] * len(latencies)
    stack: deque[int] = deque()

    for idx, curr in enumerate(latencies):
        while stack and latencies[stack[-1]] < curr:
            prev_idx = stack.pop()
            result[prev_idx] = idx - prev_idx
        stack.append(idx)
    return result
''',
            "test_code": '''from solution import is_valid_brackets, next_greater_latency


def test_is_valid_brackets_code_and_edges():
    assert is_valid_brackets("fn(items[0], {'k': [1, 2]})") is True
    assert is_valid_brackets("") is True
    assert is_valid_brackets("plain text without brackets") is True
    assert is_valid_brackets("([)]") is False
    assert is_valid_brackets("(((") is False
    assert is_valid_brackets("]") is False


def test_next_greater_latency_monotonic_stack():
    assert next_greater_latency([120, 110, 130, 125]) == [2, 1, 0, 0]
    assert next_greater_latency([73, 74, 75, 71, 69, 72, 76, 73]) == [1, 1, 4, 2, 1, 1, 0, 0]
    assert next_greater_latency([100, 100, 100]) == [0, 0, 0]
    assert next_greater_latency([]) == []
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Игнорируй обычные символы в is_valid_brackets",
                    "content": "Заведи `pairs = {')': '(', ']': '[', '}': '{'}` и `openers = {'(', '[', '{'}`. Если символ не входит ни в `openers`, ни в `pairs`, просто переходи к следующему символу.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Строгое неравенство для задержек",
                    "content": "В `next_greater_latency` условие всплеска строгое: `latencies[stack[-1]] < curr`. При равных значениях (`100` и `100`) индекс остаётся ждать на стеке.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Не забудь проверить пустоту стека в конце",
                    "content": "Строка `'((('` не упадёт на закрывающей скобке, но оставит 3 элемента на стеке — поэтому `is_valid_brackets` должна возвращать `len(stack) == 0`.",
                },
            ],
        },
        {
            "id": "m3-l5-trees-graphs-bfs-dfs",
            "order": 5,
            "title": "Графы зависимостей: кратчайший путь BFS и поиск циклов 3-цветным DFS",
            "lesson_type": "python",
            "xp": 130,
            "estimated_minutes": 20,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Как устроены графы микросервисов, пакетов и Git-коммитов\n\n"
                "В коде ориентированный граф чаще всего задаётся **списком смежности** `graph: dict[str, list[str]]`, "
                "где `graph[\"api\"] = [\"auth\", \"db\"]` означает направленные рёбра `api -> auth` и `api -> db`.\n"
                "Сложность обоих базовых обходов равна **`O(V + E)`** (число вершин плюс число рёбер):\n\n"
                "1. **BFS (Поиск в ширину на очереди `deque`) — кратчайший путь по числу шагов:**\n"
                "   - Обходит граф **слоями** (сначала расстояние 1, затем 2, затем 3).\n"
                "   - Как только мы впервые встречаем соседа `nxt`, мы запоминаем `parent[nxt] = curr` (это сразу помечает вершину посещённой!).\n"
                "   - Дойдя до `goal`, восстанавливаем цепочку от `goal` назад к `start` по словарю `parent` и разворачиваем её (`path.reverse()`).\n\n"
                "2. **3-цветный DFS (Поиск в глубину) — поиск циклов в ориентированном графе:**\n"
                "   Почему в ориентированном графе недостаточно одного множества `visited`? "
                "В ромбовидном графе `A -> B -> D` и `A -> C -> D` вершина `D` будет посещена дважды из разных веток, **но цикла здесь нет**!\n"
                "   Цикл возникает только если мы пришли в вершину, которая **прямо сейчас находится в активном стеке текущего пути**:\n"
                "   - `0` (**White**) — ещё не заходили;\n"
                "   - `1` (**Gray**) — зашли и ещё не вышли из её поддерева (ребро в `Gray` = **цикл найден!**);\n"
                "   - `2` (**Black**) — полностью проверили всё поддерево, циклов из неё нет."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: ромб без цикла vs реальный цикл в 3-цветном DFS\n\n"
                "**Граф 1 (ромб DAG):** `{\"A\": [\"B\", \"C\"], \"B\": [\"D\"], \"C\": [\"D\"], \"D\": []}`\n"
                "1. `dfs(\"A\")`: `A=1(Gray)` → `dfs(\"B\")`: `B=1(Gray)` → `dfs(\"D\")`: `D=1(Gray)`, соседей нет → `D=2(Black)`, `B=2(Black)`.\n"
                "2. Из `A` идём во вторую ветку `dfs(\"C\")`: `C=1(Gray)` → смотрит на соседа `\"D\"`. "
                "Но у `\"D\"` цвет **`2 (Black)`**, а не `1 (Gray)`! Значит `D` уже безопасно закрыта. Цикла нет → `False`.\n\n"
                "**Граф 2 (с циклом):** `{\"A\": [\"B\"], \"B\": [\"C\"], \"C\": [\"A\"]}`\n"
                "1. `A=1(Gray)` → `B=1(Gray)` → `C=1(Gray)`.\n"
                "2. Из `C` ребро ведёт в `\"A\"`, у которой цвет **`1 (Gray)`** (она всё ещё в активном пути!) → мгновенно `return True`!"
            ),
            "official_docs": {
                "title": "Python Docs — graphlib (TopologicalSorter & Directed Graphs)",
                "url": "https://docs.python.org/3/library/graphlib.html",
                "signature": "BFS: deque + parent: dict[str, str | None] | DFS: color: dict[str, int] (0/1/2)",
                "ru_explanation": (
                    "Обход графа за O(V + E) лежит в основе планировщиков задач (модуль `graphlib` в стандартной библиотеке Python), резолверов зависимостей `pip`/`uv` и сборщиков мусора."
                ),
            },
            "notebook_prompt": {
                "note_number": "M3-05",
                "title": "Ромб DAG vs Цикл: зачем нужны 3 цвета (0/1/2)",
                "what_to_draw": (
                    "Нарисуй рядом ромб `A -> B -> D`, `A -> C -> D` (стрелка в Black = норма) "
                    "и треугольник `A -> B -> C -> A` (обратная стрелка в Gray = цикл)."
                ),
                "why_it_matters": (
                    "Перепутать ориентированный и неориентированный поиск циклов (использовать один `set` `visited` вместо 3 цветов) — самая частая ошибка на графовых собеседованиях."
                ),
            },
            "interview_trap": {
                "question": "В какой момент нужно помечать вершину посещённой в BFS: при добавлении в очередь `deque` или при извлечении `popleft()`?",
                "ideal_answer": (
                    "Строго **при добавлении в очередь**! Если помечать только при `popleft()`, одна и та же вершина может быть добавлена в очередь "
                    "десятки раз от разных соседей текущего слоя, что раздувает очередь и ломает время `O(V + E)`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две графовые функции в `solution.py`:\n\n"
                "1. **`shortest_dependency_path(graph: dict[str, list[str]], start: str, goal: str) -> list[str] | None`**:\n"
                "   - Найди кратчайший по количеству рёбер путь `[start, ..., goal]` через BFS (`deque`).\n"
                "   - Если `start == goal` — верни `[start]`.\n"
                "   - Обходи соседей в том порядке, в каком они перечислены в `graph.get(node, [])`.\n"
                "   - Если `goal` недостижима из `start` — верни `None`.\n\n"
                "2. **`has_cycle(graph: dict[str, list[str]]) -> bool`**:\n"
                "   - Проверь, содержит ли ориентированный граф хотя бы один цикл (включая петлю `u -> u` и несвязные компоненты).\n"
                "   - Учти, что некоторые вершины могут встречаться только в списках соседей `graph[u]`, не являясь ключами `graph` (используй `graph.get(node, [])`)."
            ),
            "starter_code": '''from collections import deque


def shortest_dependency_path(
    graph: dict[str, list[str]],
    start: str,
    goal: str,
) -> list[str] | None:
    # Шаг 1: если start == goal — сразу верни [start]
    # Шаг 2: запусти BFS с queue = deque([start]) и словарём предков parent: dict[str, str | None] = {start: None}
    # Шаг 3: для каждого nxt из graph.get(curr, []) запоминай parent[nxt] = curr при первом визите;
    #        как только nxt == goal — восстанови путь назад по parent и разверни список
    # Шаг 4: если очередь опустела — верни None
    pass


def has_cycle(graph: dict[str, list[str]]) -> bool:
    # Шаг 1: создай словарь цветов color: dict[str, int] = {} (0 = не были, 1 = в текущем пути, 2 = проверена)
    # Шаг 2: напиши dfs(node) -> bool: помечай color[node] = 1, проверяй соседей из graph.get(node, []),
    #        если сосед в состоянии 1 — цикл найден (True); после обхода соседей ставь color[node] = 2
    # Шаг 3: запусти dfs для каждой вершины из list(graph.keys()), у которой color.get(node, 0) == 0
    pass
''',
            "reference_solution": '''from collections import deque


def shortest_dependency_path(
    graph: dict[str, list[str]],
    start: str,
    goal: str,
) -> list[str] | None:
    if start == goal:
        return [start]

    queue: deque[str] = deque([start])
    parent: dict[str, str | None] = {start: None}

    while queue:
        curr = queue.popleft()
        for nxt in graph.get(curr, []):
            if nxt not in parent:
                parent[nxt] = curr
                if nxt == goal:
                    path: list[str] = []
                    node: str | None = goal
                    while node is not None:
                        path.append(node)
                        node = parent[node]
                    path.reverse()
                    return path
                queue.append(nxt)
    return None


def has_cycle(graph: dict[str, list[str]]) -> bool:
    color: dict[str, int] = {}

    def dfs(node: str) -> bool:
        color[node] = 1
        for nxt in graph.get(node, []):
            state = color.get(nxt, 0)
            if state == 1:
                return True
            if state == 0 and dfs(nxt):
                return True
        color[node] = 2
        return False

    for vertex in list(graph.keys()):
        if color.get(vertex, 0) == 0:
            if dfs(vertex):
                return True
    return False
''',
            "test_code": '''from solution import has_cycle, shortest_dependency_path


def test_shortest_dependency_path_found_and_unreachable():
    graph = {
        "gateway": ["auth", "catalog"],
        "auth": ["redis", "postgres"],
        "catalog": ["ClickHouse", "postgres"],
        "postgres": ["disk"],
    }
    assert shortest_dependency_path(graph, "gateway", "disk") == [
        "gateway",
        "auth",
        "postgres",
        "disk",
    ]
    assert shortest_dependency_path(graph, "gateway", "gateway") == ["gateway"]
    assert shortest_dependency_path(graph, "auth", "catalog") is None


def test_shortest_dependency_path_handles_cycles_without_hanging():
    cyclic = {"a": ["b"], "b": ["a", "c"], "c": ["d"]}
    assert shortest_dependency_path(cyclic, "a", "d") == ["a", "b", "c", "d"]
    assert shortest_dependency_path(cyclic, "a", "zzz") is None


def test_has_cycle_diamond_dag_vs_real_cycles():
    diamond_dag = {
        "app": ["service_a", "service_b"],
        "service_a": ["shared_db"],
        "service_b": ["shared_db"],
    }
    assert has_cycle(diamond_dag) is False

    disconnected_cycle = {
        "clean_1": ["clean_2"],
        "comp_x": ["comp_y"],
        "comp_y": ["comp_z"],
        "comp_z": ["comp_x"],
    }
    assert has_cycle(disconnected_cycle) is True
    assert has_cycle({"self": ["self"]}) is True
    assert has_cycle({}) is False
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Используй словарь parent одновременно как visited в BFS",
                    "content": "Если положить `parent = {start: None}` и проверять `if nxt not in parent:`, ты никогда не зациклишься на графе с циклами и сможешь восстановить путь через `while node is not None:`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Три состояния вершины в has_cycle",
                    "content": "Используй `state = color.get(nxt, 0)`. Если `state == 1` — мы нашли обратное ребро в активного предка (цикл!). Если `state == 0` — рекурсивно вызови `dfs(nxt)`. Если `state == 2` — просто пропусти.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Обходи все компоненты графа",
                    "content": "Цикл может прятаться в отдельной несвязной компоненте, поэтому снаружи обязательно пройди по всем `for vertex in list(graph.keys()): if color.get(vertex, 0) == 0: ...`.",
                },
            ],
        },
    ],
}
