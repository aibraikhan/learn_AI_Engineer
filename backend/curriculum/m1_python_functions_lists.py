"""Module 1: Python Foundations I — Variables, def/return, Lists, Slicing & Loops."""

MODULE: dict = {
    "id": "m1-python-functions-lists",
    "order": 1,
    "code": "M1",
    "tier": "junior",
    "title": "Python с нуля I: Функции, списки и циклы",
    "subtitle": "Учимся писать функции с return (вместо print), управлять списками, делать срезы и перебирать данные в циклах — шаг за шагом.",
    "grade_unlocked": "L1: Python Foundations I",
    "skills": [
        "def и return",
        "Аргументы по умолчанию",
        "Списки и индексы",
        "Срезы",
        "List Comprehensions",
        "Вложенные циклы",
    ],
    "ai_setup_required": "none",
    "boss": {
        "id": "boss-m1",
        "title": "Мини-Boss M1: CLI-анализатор логов и расходов",
        "workspace_dir": "student_workspace/foundations_m1_cli_parser",
        "xp_reward": 250,
        "deliverables": ["__init__.py", "analyzer.py", "README.md"],
        "description_markdown": (
            "### Финальный проект M1 — CLI-анализатор логов и расходов\n\n"
            "Ты прошёл все 9 базовых шагов: от `def`/`return` и индексов до срезов, циклов и очистки строк. "
            "Теперь соберём первый полезный мини-инструмент в папке `student_workspace/foundations_m1_cli_parser/`.\n\n"
            "#### Что нужно реализовать в `analyzer.py` (только базовый Python из M1!):\n"
            "1. **`parse_expense_lines(lines: list[str]) -> list[tuple[str, float]]`**:\n"
            "   - Принимает список строк вида `\"категория: сумма\"` (например, `\"  Food : 250.50 \"`).\n"
            "   - Пропускает пустые строки, комментарии (начинаются с `'#'` после `.strip()`), строки без `':'`, "
            "строки с пустой категорией или пустой суммой.\n"
            "   - Разбивает строку по первому `':'` (`line.split(\":\", 1)`), очищает категорию (`.strip().lower()`), "
            "переводит сумму в `float(...)` и пропускает записи, где сумма `<= 0`.\n"
            "   - Возвращает список кортежей `[(category, amount), ...]`.\n"
            "2. **`filter_large_expenses(records: list[tuple[str, float]], min_amount: float) -> list[tuple[str, float]]`**:\n"
            "   - Возвращает **новый** список записей, где `amount >= min_amount`, не изменяя исходный `records`.\n"
            "3. **`summarize_by_prefix(records: list[tuple[str, float]], prefix: str) -> tuple[int, float]`**:\n"
            "   - Считает количество и общую сумму записей, чья категория начинается с `prefix.strip().lower()` (`.startswith(...)`).\n"
            "   - Если `prefix` пустой или совпадений нет — возвращает `(0, 0.0)`. Сумму округли через `round(..., 2)`.\n"
            "4. **`top_expense(records: list[tuple[str, float]]) -> tuple[str, float] | None`**:\n"
            "   - Если список `records` пуст — возвращает `None` (без `IndexError`!).\n"
            "   - Иначе возвращает кортеж `(category, amount)` с наибольшей суммой (при равенстве — первый встреченный).\n"
        ),
        "notebook_blueprint": (
            "Нарисуй конвейер мини-анализатора M1:\n"
            "[Сырые строки 'Food: 250'] --(parse_expense_lines: strip/lower/split)--> "
            "[(category, amount)] --(filter_large_expenses / summarize_by_prefix / top_expense)--> [Отчёт]"
        ),
        "test_code": """import pytest

from analyzer import (
    filter_large_expenses,
    parse_expense_lines,
    summarize_by_prefix,
    top_expense,
)


def test_parse_expense_lines_cleans_and_skips_invalid():
    raw_lines = [
        "  Food : 250.50 ",
        "",
        "   # комментарий про обед",
        "TAXI: 120",
        "broken line without colon",
        ": 50",
        "coffee:   ",
        "refund: -40",
        "freebie: 0",
        "food_cafe: 99.25",
    ]
    parsed = parse_expense_lines(raw_lines)
    assert parsed == [
        ("food", 250.5),
        ("taxi", 120.0),
        ("food_cafe", 99.25),
    ]


def test_filter_large_expenses_returns_new_list():
    records = [("food", 250.5), ("taxi", 120.0), ("coffee", 45.0)]
    snapshot = list(records)

    large = filter_large_expenses(records, 120.0)
    assert large == [("food", 250.5), ("taxi", 120.0)]
    assert large is not records
    assert records == snapshot
    assert filter_large_expenses([], 10.0) == []


def test_summarize_by_prefix_counts_and_sums():
    records = [
        ("food_lunch", 250.1),
        ("taxi", 100.0),
        ("food_coffee", 49.2),
        ("books", 500.0),
    ]
    assert summarize_by_prefix(records, "  FOOD ") == (2, 299.3)
    assert summarize_by_prefix(records, "travel") == (0, 0.0)
    assert summarize_by_prefix(records, "   ") == (0, 0.0)


def test_top_expense_handles_empty_and_ties():
    assert top_expense([]) is None
    records = [("coffee", 50.0), ("dinner", 300.0), ("taxi", 300.0), ("snack", 20.0)]
    assert top_expense(records) == ("dinner", 300.0)
""",
    },
    "lessons": [
        {
            "id": "m1-l1-variables-types-conversion",
            "order": 1,
            "title": "Типы данных, преобразование и деление // и %",
            "lesson_type": "python",
            "xp": 80,
            "estimated_minutes": 10,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Переменная — это коробка с ярлыком, а тип — её содержимое\n\n"
                "Когда ты пишешь `age = 20`, Python кладёт число `20` в коробку с ярлыком `age`. "
                "Чтобы программа не путала текст и числа, у каждого значения есть **тип**:\n"
                "- `int` — целые числа (`5`, `-12`, `0`);\n"
                "- `float` — дробные числа с точкой (`3.5`, `100.0`);\n"
                "- `str` — строки текста в кавычках (`\"Привет\"`, `\"42\"`);\n"
                "- `bool` — логические флаги (`True` или `False`).\n\n"
                "Узнать тип можно функцией `type(x)`. Превратить одно в другое — через `int(\"42\")`, `float(\"3.5\")`, `str(42)`.\n\n"
                "#### Три вида деления в Python:\n"
                "1. `/` — обычное деление, **всегда** даёт `float`: `7 / 2 == 3.5`.\n"
                "2. `//` — целочисленное деление (сколько целых раз помещается): `7 // 2 == 3`.\n"
                "3. `%` — остаток от деления: `7 % 2 == 1`.\n\n"
                "*Подсказка к тренажёру:* здесь твой код пишется внутри готового шаблона `def ...:` и отдаёт ответ командой `return` (подробнее о `def` и `return` поговорим уже на следующем шаге)."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: перевод копеек в рубли и копейки\n\n"
                "**Задача-аналог:** дано `total_kopecks = 235`. Нужно вернуть кортеж `(rubles, kopecks)`.\n\n"
                "```python\n"
                "def convert_kopecks(total_kopecks: int) -> tuple[int, int]:\n"
                "    if total_kopecks <= 0:\n"
                "        return (0, 0)\n"
                "    rubles = total_kopecks // 100   # 235 // 100 -> 2 (целые рубли)\n"
                "    kopecks = total_kopecks % 100   # 235 % 100  -> 35 (остаток копеек)\n"
                "    return (rubles, kopecks)        # -> (2, 35)\n"
                "```\n\n"
                "**Трассировка шагов для `235`:**\n"
                "1. `235 <= 0` — ложь, идём дальше.\n"
                "2. `rubles` становится `2`, а `kopecks` — `35`.\n"
                "3. `return (rubles, kopecks)` отдаёт пару `(2, 35)`.\n\n"
                "> **Частая ошибка:** написать `235 / 100` — получится `2.35` (`float`), а не целое число `2`!"
            ),
            "official_docs": {
                "title": "Python Standard Types — Numeric & Conversion",
                "url": "https://docs.python.org/3/library/stdtypes.html#numeric-types-int-float-complex",
                "signature": "int(x) | float(x) | str(x) | x // y | x % y",
                "ru_explanation": (
                    "Оператор `//` выполняет деление с округлением вниз до целого (floor division), "
                    "а `%` возвращает остаток; `int()` преобразует строку из цифр или число в целое."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-01",
                "title": "Типы данных и три вида деления (/, //, %)",
                "what_to_draw": (
                    "Нарисуй 4 коробки с ярлыками (`int`, `float`, `str`, `bool`) и схему деления числа `135` на `60`: "
                    "`135 / 60 = 2.25`, `135 // 60 = 2` (часы), `135 % 60 = 15` (остаток минут)."
                ),
                "why_it_matters": (
                    "Склеивание строки `'10' + '5' = '105'` вместо `15` и путаница `/` с `//` — самые частые баги при чтении чисел от пользователя."
                ),
            },
            "interview_trap": {
                "question": "В чём разница между `10 / 2` и `10 // 2` в Python 3, и что вернёт `'10' + '2'`?",
                "ideal_answer": (
                    "`10 / 2` всегда возвращает `float` (`5.0`), даже если делится нацело. "
                    "`10 // 2` выполняет целочисленное деление и возвращает `int` (`5`). "
                    "`'10' + '2'` склеивает две строки в `'102'`, потому что для `str` оператор `+` означает конкатенацию."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Допиши две функции в `solution.py`:\n\n"
                "1. **`convert_minutes(total_minutes: int) -> tuple[int, int]`**:\n"
                "   - Если `total_minutes <= 0`, верни `(0, 0)`.\n"
                "   - Иначе переведи `total_minutes` в целые часы (`// 60`) и оставшиеся минуты (`% 60`) и верни кортеж `(hours, minutes)`.\n"
                "   - Примеры:\n"
                "     - `convert_minutes(135)` → `(2, 15)`\n"
                "     - `convert_minutes(60)` → `(1, 0)`\n"
                "     - `convert_minutes(-10)` → `(0, 0)`\n\n"
                "2. **`parse_and_add(a: str | int, b: str | int) -> int`**:\n"
                "   - Преобразуй оба значения `a` и `b` в целые числа через `int(...)` и верни их сумму.\n"
                "   - Примеры:\n"
                "     - `parse_and_add(\"12\", 8)` → `20`\n"
                "     - `parse_and_add(\"7\", \"-2\")` → `5`"
            ),
            "starter_code": '''def convert_minutes(total_minutes: int) -> tuple[int, int]:
    # Шаг 1: проверь, если total_minutes <= 0 — верни (0, 0)
    # Шаг 2: посчитай hours через // 60 и minutes через % 60
    # Шаг 3: верни (hours, minutes) через return
    pass


def parse_and_add(a: str | int, b: str | int) -> int:
    # Шаг 1: преобразуй a и b в int(...)
    # Шаг 2: верни их сумму через return
    pass
''',
            "reference_solution": '''def convert_minutes(total_minutes: int) -> tuple[int, int]:
    if total_minutes <= 0:
        return (0, 0)
    hours = total_minutes // 60
    minutes = total_minutes % 60
    return (hours, minutes)


def parse_and_add(a: str | int, b: str | int) -> int:
    return int(a) + int(b)
''',
            "test_code": '''from solution import convert_minutes, parse_and_add


def test_convert_minutes_regular_and_exact_hours():
    assert convert_minutes(135) == (2, 15)
    assert convert_minutes(60) == (1, 0)
    assert convert_minutes(45) == (0, 45)


def test_convert_minutes_zero_and_negative():
    assert convert_minutes(0) == (0, 0)
    assert convert_minutes(-25) == (0, 0)


def test_parse_and_add_mixed_types():
    assert parse_and_add("12", 8) == 20
    assert parse_and_add("7", "-2") == 5
    assert parse_and_add(0, "0") == 0
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Используй // 60 и % 60",
                    "content": "Чтобы узнать целые часы, подели на `60` через `//`. Остаток минут даст оператор `% 60`. Не забудь обработку `total_minutes <= 0`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Как преобразовать строку в число",
                    "content": "В `parse_and_add` достаточно вызвать `int(a)` и `int(b)` — даже если там лежит строка `'12'` или число `8`, `int()` вернёт целое число.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Пошаговый скелет решения",
                    "content": "В первой функции: `if total_minutes <= 0: return (0, 0)`, затем `return (total_minutes // 60, total_minutes % 60)`. Во второй: `return int(a) + int(b)`.",
                },
            ],
        },
        {
            "id": "m1-l2-def-return-vs-print",
            "order": 2,
            "title": "Функции def и return против print()",
            "lesson_type": "python",
            "xp": 85,
            "estimated_minutes": 12,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Главная разница: автомат с напитком (`return`) vs надпись на экране (`print`)\n\n"
                "Новички почти всегда путают `print()` и `return`. Представь функцию как **кофейный автомат**:\n"
                "- **Параметры** в скобках `def f(price, percent):` — это то, что ты передаёшь в автомат на входе.\n"
                "- **`print(...)`** — это текст на дисплее автомата. Человек его видит глазами, но в руки стаканчик не получает! "
                "Более того, после `print()` сама функция возвращает **`None`** (пустоту).\n"
                "- **`return ...`** — это выдача результата в лоток. Только с `return` результат можно сохранить в переменную "
                "`final_price = apply_discount(1000, 20)`, передать в другую функцию или проверить в тестах.\n\n"
                "#### Два важных правила `return`:\n"
                "1. Как только Python выполняет `return`, работа функции **сразу заканчивается**.\n"
                "2. Если функция дошла до конца и ни разу не встретила `return`, она автоматически вернёт `None`."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: расчёт премии сотрудника\n\n"
                "**Задача-аналог:** дана зарплата `salary` и процент премии `bonus_pct`. Нужно **вернуть** итоговую сумму с округлением до 2 знаков.\n\n"
                "```python\n"
                "def calc_salary_with_bonus(salary: float, bonus_pct: float) -> float:\n"
                "    bonus = salary * (bonus_pct / 100)   # при (1000, 15) -> 150.0\n"
                "    total = round(salary + bonus, 2)     # -> 1150.0\n"
                "    return total                         # отдаём число наружу!\n"
                "```\n\n"
                "**Трассировка для `calc_salary_with_bonus(1000, 15)`:**\n"
                "1. `bonus = 1000 * 0.15 = 150.0`.\n"
                "2. `total = round(1150.0, 2) = 1150.0`.\n"
                "3. `return total` передаёт `1150.0` вызывающему коду.\n\n"
                "> **Частая ошибка:** написать `print(total)` вместо `return total`. Тогда `res = calc_salary_with_bonus(1000, 15)` получит `None`, и тест скажет `assert None == 1150.0`!"
            ),
            "official_docs": {
                "title": "Python Tutorial — Defining Functions & return",
                "url": "https://docs.python.org/3/tutorial/controlflow.html#defining-functions",
                "signature": "def func_name(param1, param2) -> ReturnType: return value",
                "ru_explanation": (
                    "Инструкция `return` завершает выполнение функции и передаёт указанное значение в точку вызова; "
                    "без `return` функция возвращает `None`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-02",
                "title": "Кофейный автомат: параметры -> тело -> return vs print",
                "what_to_draw": (
                    "Нарисуй автомат: сверху вход (`price`, `percent`), внутри вычисления, на стекле надпись `print()` (пустота `None` в руках), "
                    "а внизу лоток выдачи `return result` (который можно положить в `x = f(...)`)."
                ),
                "why_it_matters": (
                    "В бэкенде и AI-пайплайнах функции работают как кубики LEGO: выход одной функции передаётся на вход следующей — с `print` эта цепочка обрывается на `None`."
                ),
            },
            "interview_trap": {
                "question": "Что вернёт вызов `x = show_sum(2, 3)`, если внутри функции написано только `print(2 + 3)`? И выполнится ли строка кода, написанная сразу после `return`?",
                "ideal_answer": (
                    "`x` будет равен `None`, потому что `print()` выводит текст на экран и сам возвращает `None`, а инструкции `return` в функции нет. "
                    "Строка после выполненного `return` в той же ветке никогда не выполнится, так как `return` мгновенно выходит из функции."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две чистые функции с `return` (без `print`!) в `solution.py`:\n\n"
                "1. **`apply_discount(price: float, percent: float) -> float`**:\n"
                "   - Если `price <= 0`, верни `0.0`.\n"
                "   - Если `percent < 0`, считай процент равным `0`; если `percent > 100`, ограничь его до `100`.\n"
                "   - Посчитай цену со скидкой `price * (1 - percent / 100)` и верни результат, округлённый до 2 знаков (`round(..., 2)`).\n"
                "   - Примеры:\n"
                "     - `apply_discount(1000, 20)` → `800.0`\n"
                "     - `apply_discount(99.99, 0)` → `99.99`\n"
                "     - `apply_discount(-50, 10)` → `0.0`\n\n"
                "2. **`classify_score(score: int) -> str`**:\n"
                "   - Если `score >= 90` → верни `\"excellent\"`\n"
                "   - Если `score >= 70` → верни `\"good\"`\n"
                "   - Если `score >= 50` → верни `\"pass\"`\n"
                "   - Иначе → верни `\"retry\"`\n"
                "   - Примеры: `classify_score(90)` → `\"excellent\"`, `classify_score(75)` → `\"good\"`, `classify_score(49)` → `\"retry\"`."
            ),
            "starter_code": '''def apply_discount(price: float, percent: float) -> float:
    # Шаг 1: если price <= 0, сразу верни 0.0
    # Шаг 2: зажми percent в диапазон от 0 до 100
    # Шаг 3: вычисли итог и верни round(..., 2) (используй return, не print!)
    pass


def classify_score(score: int) -> str:
    # Шаг 1: проверь пороги >= 90, >= 70, >= 50 через if / elif / else
    # Шаг 2: в каждой ветке верни нужную строку через return
    pass
''',
            "reference_solution": '''def apply_discount(price: float, percent: float) -> float:
    if price <= 0:
        return 0.0
    if percent < 0:
        percent = 0.0
    elif percent > 100:
        percent = 100.0
    final_price = price * (1 - percent / 100)
    return round(final_price, 2)


def classify_score(score: int) -> str:
    if score >= 90:
        return "excellent"
    if score >= 70:
        return "good"
    if score >= 50:
        return "pass"
    return "retry"
''',
            "test_code": '''from solution import apply_discount, classify_score


def test_apply_discount_normal_cases():
    assert apply_discount(1000, 20) == 800.0
    assert apply_discount(99.99, 0) == 99.99
    assert apply_discount(250, 15) == 212.5


def test_apply_discount_edge_cases():
    assert apply_discount(0, 20) == 0.0
    assert apply_discount(-50, 10) == 0.0
    assert apply_discount(500, -10) == 500.0
    assert apply_discount(500, 150) == 0.0


def test_classify_score_all_thresholds():
    assert classify_score(100) == "excellent"
    assert classify_score(90) == "excellent"
    assert classify_score(89) == "good"
    assert classify_score(70) == "good"
    assert classify_score(50) == "pass"
    assert classify_score(49) == "retry"
    assert classify_score(-5) == "retry"
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Проверь, что нет print вместо return",
                    "content": "Каждая функция должна отдавать значение через `return`. В `classify_score` проверяй границы строго сверху вниз: сначала `>= 90`, потом `>= 70`, потом `>= 50`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Ограничение процента скидки",
                    "content": "Перед формулой проверь `if percent < 0: percent = 0` и `elif percent > 100: percent = 100`. Затем `round(price * (1 - percent / 100), 2)`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Готовый план обеих функций",
                    "content": "Для `apply_discount`: обработай `price <= 0 -> return 0.0`, ограничь `percent`, верни `round(price * (1 - percent / 100), 2)`. Для `classify_score`: цепочка `if score >= 90: return 'excellent'` ... и в конце `return 'retry'`.",
                },
            ],
        },
        {
            "id": "m1-l3-args-defaults-scope",
            "order": 3,
            "title": "Аргументы по умолчанию, early return и область видимости",
            "lesson_type": "python",
            "xp": 85,
            "estimated_minutes": 12,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Удобный вызов, ранний выход и чистые локальные переменные\n\n"
                "1. **Аргументы по умолчанию**: можно задать запасное значение прямо в заголовке функции: "
                "`def greet(name: str, prefix: str = \"Привет\") -> str:`. Тогда `greet(\"Али\")` подставит `\"Привет\"`, "
                "а `greet(\"Али\", prefix=\"Салем\")` заменит его.\n"
                "   - *Правило порядка:* обычные параметры без `=` всегда идут **слева**, параметры с `=` — **справа**.\n"
                "2. **Позиционные и именованные аргументы**: вызов `calc(100, fee=200)` понятнее, чем `calc(100, 5000, 200)` — можно указать имя параметра явно.\n"
                "3. **Early Return (ранний возврат)**: вместо глубокой лесенки `if/else` сначала обработай простой или крайний случай и сразу напиши `return`.\n"
                "4. **Локальная область видимости (Local Scope)**: переменные внутри функции видны **только внутри неё**. "
                "Не используй `global` — принимай нужные данные через аргументы и возвращай результат через `return`."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: расчёт стоимости доставки по весу\n\n"
                "**Задача-аналог:** по умолчанию 1 кг стоит 100, а при `express=True` добавляется доплата `300`.\n\n"
                "```python\n"
                "def delivery_cost(weight_kg: float, rate: float = 100.0, express: bool = False) -> float:\n"
                "    if weight_kg <= 0:\n"
                "        return 0.0              # early return: пустой груз не везём\n"
                "    total = weight_kg * rate    # локальная переменная total\n"
                "    if express:\n"
                "        total = total + 300.0\n"
                "    return round(total, 2)\n"
                "```\n\n"
                "**Трассировка:**\n"
                "- `delivery_cost(0)` → сразу срабатывает `if weight_kg <= 0:` и возвращается `0.0`.\n"
                "- `delivery_cost(2.5, express=True)` → `rate` берётся по умолчанию `100.0`, `total = 250.0 + 300.0 = 550.0`.\n\n"
                "> **Частая ошибка:** объявить переменную `total = 0` снаружи функции и менять её через `global total` — тогда второй вызов функции испортит результат первого."
            ),
            "official_docs": {
                "title": "Python Tutorial — Default Argument Values",
                "url": "https://docs.python.org/3/tutorial/controlflow.html#default-argument-values",
                "signature": "def f(required_arg, optional_arg=default, flag=False):",
                "ru_explanation": (
                    "Значения по умолчанию делают аргументы необязательными при вызове; "
                    "передавать их можно как по позиции, так и по имени (`flag=True`)."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-03",
                "title": "Закрытая комната Local Scope и Early Return",
                "what_to_draw": (
                    "Нарисуй блок функции в виде закрытой комнаты: входная дверь (параметры с defaults), "
                    "аварийный выход сверху (`if bad: return ...` — early return) и выход результата в конце. "
                    "Подпиши: переменные внутри комнаты не видны снаружи."
                ),
                "why_it_matters": (
                    "Early return делает функции плоскими и читаемыми, а отказ от `global` избавляет код от скрытых багов при повторных вызовах."
                ),
            },
            "interview_trap": {
                "question": "Почему `def f(a=1, b):` вызовет `SyntaxError`, и в чём преимущество early return?",
                "ideal_answer": (
                    "В Python параметры без значения по умолчанию не могут стоять после параметров со значением по умолчанию, "
                    "иначе при позиционном вызове непонятно, к какому параметру относится аргумент. "
                    "Early return позволяет сразу отсечь граничные/некорректные случаи и избежать глубокой вложенности `if/else`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Напиши в `solution.py` две функции с аргументами по умолчанию и чистым early return:\n\n"
                "1. **`build_greeting(name: str, prefix: str = \"Привет\", excited: bool = False) -> str`**:\n"
                "   - Очисти пробелы по краям имени: `clean_name = name.strip()`.\n"
                "   - Если `clean_name` пустая строка (`\"\"`), используй `\"гость\"`.\n"
                "   - Сформируй строку `f\"{prefix}, {clean_name}\"`, добавив `\"!\"`, если `excited` равно `True`, иначе `\".\"` (точку).\n"
                "   - Примеры:\n"
                "     - `build_greeting(\"Али\")` → `\"Привет, Али.\"`\n"
                "     - `build_greeting(\"  Дана \", prefix=\"Салем\", excited=True)` → `\"Салем, Дана!\"`\n"
                "     - `build_greeting(\"   \")` → `\"Привет, гость.\"`\n\n"
                "2. **`calc_shipping(order_total: float, free_threshold: float = 5000.0, fee: float = 500.0) -> float`**:\n"
                "   - Если `order_total <= 0`, верни `0.0` (early return).\n"
                "   - Если `order_total >= free_threshold`, доставка бесплатная — верни `0.0`.\n"
                "   - Иначе верни `float(fee)`.\n"
                "   - Примеры:\n"
                "     - `calc_shipping(3000)` → `500.0`\n"
                "     - `calc_shipping(5000)` → `0.0`\n"
                "     - `calc_shipping(3000, free_threshold=2000)` → `0.0`"
            ),
            "starter_code": '''def build_greeting(name: str, prefix: str = "Привет", excited: bool = False) -> str:
    # Шаг 1: очисти пробелы через name.strip()
    # Шаг 2: если имя пустое, подставь "гость"
    # Шаг 3: выбери знак конца ("!" если excited, иначе ".") и верни строку
    pass


def calc_shipping(
    order_total: float,
    free_threshold: float = 5000.0,
    fee: float = 500.0,
) -> float:
    # Шаг 1: early return 0.0, если order_total <= 0
    # Шаг 2: early return 0.0, если order_total >= free_threshold
    # Шаг 3: верни float(fee)
    pass
''',
            "reference_solution": '''def build_greeting(name: str, prefix: str = "Привет", excited: bool = False) -> str:
    clean_name = name.strip()
    if not clean_name:
        clean_name = "гость"
    ending = "!" if excited else "."
    return f"{prefix}, {clean_name}{ending}"


def calc_shipping(
    order_total: float,
    free_threshold: float = 5000.0,
    fee: float = 500.0,
) -> float:
    if order_total <= 0:
        return 0.0
    if order_total >= free_threshold:
        return 0.0
    return float(fee)
''',
            "test_code": '''from solution import build_greeting, calc_shipping


def test_build_greeting_defaults_and_keywords():
    assert build_greeting("Али") == "Привет, Али."
    assert build_greeting("  Дана ", prefix="Салем", excited=True) == "Салем, Дана!"
    assert build_greeting("   ") == "Привет, гость."
    assert build_greeting("", excited=True) == "Привет, гость!"


def test_calc_shipping_defaults_and_thresholds():
    assert calc_shipping(3000) == 500.0
    assert calc_shipping(5000) == 0.0
    assert calc_shipping(7500) == 0.0
    assert calc_shipping(3000, free_threshold=2000) == 0.0
    assert calc_shipping(1000, fee=350) == 350.0


def test_calc_shipping_zero_and_negative():
    assert calc_shipping(0) == 0.0
    assert calc_shipping(-100) == 0.0
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Сначала очисти строку name",
                    "content": "Вызови `clean_name = name.strip()`. После этого проверь `if not clean_name: clean_name = 'гость'`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Два ранних возврата в calc_shipping",
                    "content": "Две короткие проверки подряд: `if order_total <= 0: return 0.0` и `if order_total >= free_threshold: return 0.0`. Всё остальное — `return float(fee)`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Сборка строки приветствия",
                    "content": "`ending = '!' if excited else '.'`, затем `return f'{prefix}, {clean_name}{ending}'`.",
                },
            ],
        },
        {
            "id": "m1-l4-lists-indexing-mutation",
            "order": 4,
            "title": "Списки: индексы, append, pop, in и безопасные границы",
            "lesson_type": "python",
            "xp": 90,
            "estimated_minutes": 14,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Список — как полка с пронумерованными ячейками\n\n"
                "Список (`list`) хранит несколько значений в строгом порядке: `items = [\"хлеб\", \"сыр\", \"чай\"]`.\n"
                "- Нумерация всегда начинается с **нуля**: `items[0]` — первый элемент (`\"хлеб\"`), `items[1]` — второй.\n"
                "- Отрицательные индексы считают с конца: `items[-1]` — последний (`\"чай\"`), `items[-2]` — предпоследний.\n"
                "- Длина списка: `len(items)` (`3`).\n\n"
                "#### Важные операции со списком:\n"
                "- `x in items` — проверяет, есть ли `x` в списке (`True` или `False`).\n"
                "- `items.append(x)` — добавляет `x` в конец списка (возвращает `None`, меняет сам список!).\n"
                "- `items.pop()` — убирает и возвращает последний элемент.\n"
                "- **Защита от `IndexError`:** обращение `items[0]` или `items[-1]` на пустом списке `[]` роняет программу! Всегда проверяй `if not items:`.\n"
                "- **Не ломай чужой список:** если функция должна вернуть обновлённый список, сначала скопируй исходный: `new_items = list(items)`."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: первый и последний элемент без падения\n\n"
                "**Задача-аналог:** вернуть кортеж `(first, last)` для списка строк, а если он пуст — `None`.\n\n"
                "```python\n"
                "def first_and_last(items: list[str]) -> tuple[str, str] | None:\n"
                "    if not items:                 # len(items) == 0 -> выходим безопасно\n"
                "        return None\n"
                "    return (items[0], items[-1])  # индекс 0 (первый) и -1 (последний)\n"
                "```\n\n"
                "**Трассировка:**\n"
                "- `first_and_last([\"a\", \"b\", \"c\"])` → `items` не пуст → `(\"a\", \"c\")`.\n"
                "- `first_and_last([\"one\"])` → `items[0]` и `items[-1]` оба дают `\"one\"` → `(\"one\", \"one\")`.\n"
                "- `first_and_last([])` → `not items` истинно → возвращает `None` без `IndexError`.\n\n"
                "> **Частая ошибка:** написать `return items.append(x)` — метод `.append()` меняет список на месте и возвращает `None`, а не новый список!"
            ),
            "official_docs": {
                "title": "Python Tutorial — Lists & Indexing",
                "url": "https://docs.python.org/3/tutorial/introduction.html#lists",
                "signature": "items[0] | items[-1] | len(items) | items.append(x) | x in items",
                "ru_explanation": (
                    "Индексация списков начинается с `0`, отрицательные индексы отсчитывают элементы с конца (`-1` — последний), "
                    "а методы вроде `.append()` и `.pop()` изменяют список на месте."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-04",
                "title": "Полка индексов (0..N-1 и -N..-1) и копирование list(items)",
                "what_to_draw": (
                    "Нарисуй 4 ячейки списка `['a', 'b', 'c', 'd']`: сверху подпиши прямые индексы `0, 1, 2, 3`, "
                    "снизу — обратные `-4, -3, -2, -1`, а рядом стрелку `list(items)` как создание отдельной новой полки."
                ),
                "why_it_matters": (
                    "Ошибки выхода за границу (`IndexError`) на пустом ответе API и случайное изменение переданного списка — классические проблемы новичков."
                ),
            },
            "interview_trap": {
                "question": "Что вернёт выражение `res = [1, 2].append(3)` и почему? Как безопасно получить последний элемент списка, который может оказаться пустым?",
                "ideal_answer": (
                    "`res` будет равен `None`, потому что `.append()` мутирует список на месте и ничего не возвращает (`None`). "
                    "Перед взятием `items[-1]` нужно проверить `if not items:` (или `if len(items) == 0:`), чтобы избежать `IndexError`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две функции в `solution.py`:\n\n"
                "1. **`safe_bounds(numbers: list[int | float]) -> tuple[int | float, int | float] | None`**:\n"
                "   - Если список `numbers` пуст, верни `None`.\n"
                "   - Иначе верни кортеж `(minimum, maximum)` — минимальное и максимальное число в списке (исходный список не меняй!).\n"
                "   - Примеры:\n"
                "     - `safe_bounds([4, 1, 9, 2])` → `(1, 9)`\n"
                "     - `safe_bounds([7])` → `(7, 7)`\n"
                "     - `safe_bounds([])` → `None`\n\n"
                "2. **`add_unique_item(items: list[str], new_item: str) -> list[str]`**:\n"
                "   - Создай **новый** список на основе `items` (`result = list(items)`), чтобы не изменить исходный список.\n"
                "   - Если `new_item` ещё отсутствует в `result` (`new_item not in result`), добавь его в конец через `.append()`.\n"
                "   - Верни `result`.\n"
                "   - Примеры:\n"
                "     - `add_unique_item([\"a\", \"b\"], \"c\")` → `[\"a\", \"b\", \"c\"]`\n"
                "     - `add_unique_item([\"a\", \"b\"], \"a\")` → `[\"a\", \"b\"]`"
            ),
            "starter_code": '''def safe_bounds(numbers: list[int | float]) -> tuple[int | float, int | float] | None:
    # Шаг 1: если список пуст (if not numbers), верни None
    # Шаг 2: найди минимум и максимум (можно через min() и max() или цикл)
    # Шаг 3: верни кортеж (minimum, maximum)
    pass


def add_unique_item(items: list[str], new_item: str) -> list[str]:
    # Шаг 1: сделай копию списка result = list(items)
    # Шаг 2: проверь, если new_item not in result — добавь его через result.append(new_item)
    # Шаг 3: верни result (не пиши return result.append(...)!)
    pass
''',
            "reference_solution": '''def safe_bounds(numbers: list[int | float]) -> tuple[int | float, int | float] | None:
    if not numbers:
        return None
    return (min(numbers), max(numbers))


def add_unique_item(items: list[str], new_item: str) -> list[str]:
    result = list(items)
    if new_item not in result:
        result.append(new_item)
    return result
''',
            "test_code": '''from solution import add_unique_item, safe_bounds


def test_safe_bounds_regular_and_single():
    data = [4, 1, 9, 2]
    assert safe_bounds(data) == (1, 9)
    assert data == [4, 1, 9, 2]
    assert safe_bounds([7]) == (7, 7)
    assert safe_bounds([-10, -3, -20]) == (-20, -3)


def test_safe_bounds_empty():
    assert safe_bounds([]) is None


def test_add_unique_item_does_not_mutate_original():
    original = ["a", "b"]
    added = add_unique_item(original, "c")
    assert added == ["a", "b", "c"]
    assert added is not original
    assert original == ["a", "b"]

    same = add_unique_item(original, "a")
    assert same == ["a", "b"]
    assert same is not original
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Пустой список проверяй самым первым",
                    "content": "В `safe_bounds` первой строкой напиши `if not numbers: return None`, и только потом вызывай `min(numbers)` и `max(numbers)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Копирование перед append",
                    "content": "В `add_unique_item` начни с `result = list(items)`. Затем `if new_item not in result: result.append(new_item)`. В конце верни `result` отдельной строкой.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Полный ориентир для обеих функций",
                    "content": "`safe_bounds`: `if not numbers: return None`, затем `return (min(numbers), max(numbers))`. `add_unique_item`: копия `list(items)`, проверка `not in`, `.append(new_item)`, `return result`.",
                },
            ],
        },
        {
            "id": "m1-l5-list-slicing-steps",
            "order": 5,
            "title": "Срезы списков [start:stop:step], копирование и разворот",
            "lesson_type": "python",
            "xp": 90,
            "estimated_minutes": 14,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Ножницы для списков: срез `items[start:stop:step]`\n\n"
                "Срез вырезает нужный фрагмент в **новый** список, не трогая оригинал:\n"
                "- `start` — с какого индекса начинаем (**включается**).\n"
                "- `stop` — перед каким индексом останавливаемся (**НЕ включается**!).\n"
                "- `step` — с каким шагом идём (по умолчанию `1`).\n\n"
                "#### Самые полезные шаблоны:\n"
                "- `items[:3]` — первые 3 элемента (от начала до индекса 3);\n"
                "- `items[-3:]` — последние 3 элемента;\n"
                "- `items[:]` — полная копия списка;\n"
                "- `items[::-1]` — новый перевёрнутый список (с шагом `-1`).\n\n"
                "#### Важная ловушка с `items[-n:]`:\n"
                "Срез сам защищает от слишком большого числа (`[1, 2][:100]` спокойно вернёт `[1, 2]`). "
                "Но если передать `n = 0`, то `items[-0:]` превратится в `items[0:]` и вернёт **весь список**! "
                "Поэтому при `n <= 0` всегда делай `return []`."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: взять последние `n` сообщений\n\n"
                "**Задача-аналог:** вернуть последние `n` элементов списка, а при `n <= 0` — пустой список `[]`.\n\n"
                "```python\n"
                "def last_n_items(items: list[int], n: int) -> list[int]:\n"
                "    if n <= 0:\n"
                "        return []         # защита от ловушки items[-0:] == items\n"
                "    return items[-n:]     # последние n элементов\n"
                "```\n\n"
                "**Трассировка для `items = [10, 20, 30, 40]`:**\n"
                "- `n = 2`: `items[-2:]` → `[30, 40]`.\n"
                "- `n = 10`: `items[-10:]` → `[10, 20, 30, 40]` (без ошибок!).\n"
                "- `n = 0`: срабатывает `if n <= 0: return []` → `[]`.\n\n"
                "> **Частая ошибка:** забыть `if n <= 0: return []` или использовать `items.reverse()` (который меняет список на месте и возвращает `None`) вместо среза `[::-1]`."
            ),
            "official_docs": {
                "title": "Python Docs — Common Sequence Operations (Slicing)",
                "url": "https://docs.python.org/3/library/stdtypes.html#common-sequence-operations",
                "signature": "s[i:j] | s[i:j:k] | s[:n] | s[-n:] | s[::-1]",
                "ru_explanation": (
                    "Срез `s[i:j:k]` создаёт новый список элементов от `i` (включительно) до `j` (исключая `j`) с шагом `k`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-05",
                "title": "Ножницы среза [start:stop:step] и ловушка n=0",
                "what_to_draw": (
                    "Нарисуй линейку элементов `0..4`, отметь `[1:-1]` (середина без краёв), "
                    "`[:2]` (первые два), `[::-1]` (разворот) и красный восклицательный знак возле `items[-0:] == items`."
                ),
                "why_it_matters": (
                    "Пагинация результатов, взятие top-N кандидатов и контекстных окон в чатах/LLM строятся на безопасных срезах."
                ),
            },
            "interview_trap": {
                "question": "Почему `items[-0:]` вернёт весь список, и чем `sorted(scores, reverse=True)` отличается от `scores.sort(reverse=True)`?",
                "ideal_answer": (
                    "В Python `-0 == 0`, поэтому `items[-0:]` эквивалентно `items[0:]`, то есть копии всего списка. "
                    "`sorted(...)` создаёт и возвращает новый отсортированный список, оставляя исходный нетронутым, "
                    "а `.sort()` сортирует список на месте и возвращает `None`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две функции в `solution.py`:\n\n"
                "1. **`top_n_scores(scores: list[int], n: int) -> list[int]`**:\n"
                "   - Если `n <= 0` или `scores` пуст — верни `[]`.\n"
                "   - Не изменяй исходный список `scores`! Отсортируй значения по убыванию через `sorted(scores, reverse=True)` "
                "и возьми первые `n` элементов срезом `[:n]`.\n"
                "   - Примеры:\n"
                "     - `top_n_scores([50, 90, 70, 85], 2)` → `[90, 85]`\n"
                "     - `top_n_scores([10, 20], 5)` → `[20, 10]`\n"
                "     - `top_n_scores([10, 20], 0)` → `[]`\n\n"
                "2. **`reverse_middle(items: list[int]) -> list[int]`**:\n"
                "   - Если элементов меньше 3 (`len(items) < 3`), верни копию `items[:]`.\n"
                "   - Иначе верни новый список, где первый (`items[0]`) и последний (`items[-1]`) элементы на своих местах, "
                "а середина (`items[1:-1]`) развёрнута в обратном порядке (`[::-1]`).\n"
                "   - Примеры:\n"
                "     - `reverse_middle([1, 2, 3, 4, 5])` → `[1, 4, 3, 2, 5]`\n"
                "     - `reverse_middle([10, 20])` → `[10, 20]`"
            ),
            "starter_code": '''def top_n_scores(scores: list[int], n: int) -> list[int]:
    # Шаг 1: если n <= 0 или not scores, верни []
    # Шаг 2: получи отсортированную копию sorted(scores, reverse=True)
    # Шаг 3: верни первые n элементов через срез [:n]
    pass


def reverse_middle(items: list[int]) -> list[int]:
    # Шаг 1: если len(items) < 3, верни копию items[:]
    # Шаг 2: вырежи середину middle = items[1:-1] и разверни её [::-1]
    # Шаг 3: собери и верни [items[0]] + middle[::-1] + [items[-1]]
    pass
''',
            "reference_solution": '''def top_n_scores(scores: list[int], n: int) -> list[int]:
    if n <= 0 or not scores:
        return []
    ordered = sorted(scores, reverse=True)
    return ordered[:n]


def reverse_middle(items: list[int]) -> list[int]:
    if len(items) < 3:
        return items[:]
    middle = items[1:-1]
    return [items[0]] + middle[::-1] + [items[-1]]
''',
            "test_code": '''from solution import reverse_middle, top_n_scores


def test_top_n_scores_preserves_input():
    raw = [50, 90, 70, 85]
    assert top_n_scores(raw, 2) == [90, 85]
    assert raw == [50, 90, 70, 85]
    assert top_n_scores([10, 20], 5) == [20, 10]


def test_top_n_scores_edge_cases():
    assert top_n_scores([10, 20], 0) == []
    assert top_n_scores([10, 20], -3) == []
    assert top_n_scores([], 3) == []


def test_reverse_middle_various_lengths():
    original = [1, 2, 3, 4, 5]
    assert reverse_middle(original) == [1, 4, 3, 2, 5]
    assert original == [1, 2, 3, 4, 5]
    assert reverse_middle([10, 20, 30]) == [10, 20, 30]

    short = [10, 20]
    res_short = reverse_middle(short)
    assert res_short == [10, 20]
    assert res_short is not short
    assert reverse_middle([]) == []
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "sorted() вместо .sort()",
                    "content": "Функция `sorted(scores, reverse=True)` не меняет исходный список и возвращает новый список по убыванию, к которому сразу можно приписать `[:n]`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Как вырезать и развернуть середину",
                    "content": "Середина без первого и последнего элементов — это `items[1:-1]`. Перевернуть её можно срезом `items[1:-1][::-1]`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Сборка результата в reverse_middle",
                    "content": "При `len(items) < 3` верни `items[:]`. Иначе верни `[items[0]] + items[1:-1][::-1] + [items[-1]]`.",
                },
            ],
        },
        {
            "id": "m1-l6-for-range-enumerate",
            "order": 6,
            "title": "Цикл for, range(), enumerate() и паттерн «фильтр-аккумулятор»",
            "lesson_type": "python",
            "xp": 90,
            "estimated_minutes": 14,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Перебор данных без ручных счётчиков\n\n"
                "Цикл `for x in items:` сам берёт каждый элемент списка по очереди:\n"
                "- Если нужна последовательность чисел — `range(start, stop, step)` (`stop` не включается: `range(1, 4)` даёт `1, 2, 3`).\n"
                "- Если нужен **и порядковый номер, и элемент**, используй `enumerate(items, start=1)` вместо `range(len(items))`.\n\n"
                "#### Паттерн «фильтр-аккумулятор» (самый частый шаблон в Python):\n"
                "1. **До цикла** создаём пустую копилку: `result = []` и/или `count = 0`.\n"
                "2. **Внутри цикла** проверяем условие `if ...:` и складываем подходящее: `result.append(...)`.\n"
                "3. **После цикла** (без лишнего отступа!) возвращаем итог через `return`."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: собрать только положительные чётные числа\n\n"
                "**Задача-аналог:** из списка чисел отобрать все числа `> 0`, которые делятся на `2` без остатка.\n\n"
                "```python\n"
                "def collect_positive_even(nums: list[int]) -> list[int]:\n"
                "    result = []                      # Шаг 1: копилка до цикла\n"
                "    for n in nums:\n"
                "        if n > 0 and n % 2 == 0:     # Шаг 2: фильтр\n"
                "            result.append(n)         # кладём в копилку\n"
                "    return result                    # Шаг 3: return ПОСЛЕ цикла!\n"
                "```\n\n"
                "**Трассировка для `[-2, 3, 4, 0, 6]`:**\n"
                "- `n = -2` → не `> 0`, пропуск;\n"
                "- `n = 3` → нечётное, пропуск;\n"
                "- `n = 4` → подходит → `result = [4]`;\n"
                "- `n = 0` → не `> 0`, пропуск;\n"
                "- `n = 6` → подходит → `result = [4, 6]`.\n"
                "- Цикл кончился → `return [4, 6]`.\n\n"
                "> **Частая ошибка:** поставить `return result` **внутри** цикла (с отступом в 8 пробелов) — тогда функция вернёт результат на самом первом шаге и не посмотрит остальные элементы!"
            ),
            "official_docs": {
                "title": "Built-in Functions — enumerate() & range()",
                "url": "https://docs.python.org/3/library/functions.html#enumerate",
                "signature": "enumerate(iterable, start=0) | range(start, stop, step)",
                "ru_explanation": (
                    "`enumerate(items, start=1)` возвращает пары `(номер, элемент)`, избавляя от ручного индексирования через `range(len(items))`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-06",
                "title": "Паттерн «фильтр-аккумулятор» и отступ у return",
                "what_to_draw": (
                    "Нарисуй 3 блока друг под другом: (1) `result = []` (пустое ведро), "
                    "(2) цикл `for` с ситом `if` (складывает в ведро), "
                    "(3) стрелка `return result` на том же отступе, что и `for` (снаружи цикла!)."
                ),
                "why_it_matters": (
                    "9 из 10 задач на обработку списков логов, заказов и ответов нейросети строятся на связке «инициализация -> цикл с фильтром -> return»."
                ),
            },
            "interview_trap": {
                "question": "Что произойдёт, если `return` случайно сдвинуть внутрь тела цикла `for`? И почему в Python предпочитают `enumerate(items)` вместо `for i in range(len(items))`?",
                "ideal_answer": (
                    "Если `return` находится внутри цикла, функция немедленно завершится на первой же итерации (обычно не проверив весь список). "
                    "`enumerate(items)` сразу даёт и индекс, и значение, читается проще и работает с любыми итерируемыми объектами, даже если у них нет `len()`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две функции в `solution.py`:\n\n"
                "1. **`filter_above_threshold(values: list[float], threshold: float) -> tuple[list[float], int]`**:\n"
                "   - Собери в новый список все числа из `values`, которые **строго больше** `threshold` (`val > threshold`).\n"
                "   - Верни кортеж `(filtered_list, count)`, где `count` — количество отобранных элементов.\n"
                "   - Примеры:\n"
                "     - `filter_above_threshold([10, 25, 15, 30], 15)` → `([25, 30], 2)`\n"
                "     - `filter_above_threshold([], 5)` → `([], 0)`\n\n"
                "2. **`format_numbered_tasks(tasks: list[str]) -> list[str]`**:\n"
                "   - Используй `enumerate(tasks, start=1)` и преврати каждую строку в формат `f\"{idx}. {task.strip()}\"`. Если `tasks` пуст — верни `[]`.\n"
                "   - Примеры:\n"
                "     - `format_numbered_tasks([\"купить кофе\", \"  написать тесты \"])` → `[\"1. купить кофе\", \"2. написать тесты\"]`\n"
                "     - `format_numbered_tasks([])` → `[]`"
            ),
            "starter_code": '''def filter_above_threshold(values: list[float], threshold: float) -> tuple[list[float], int]:
    # Шаг 1: создай пустой список filtered = []
    # Шаг 2: пройди циклом for val in values: если val > threshold, добавь в filtered
    # Шаг 3: после цикла верни (filtered, len(filtered))
    pass


def format_numbered_tasks(tasks: list[str]) -> list[str]:
    # Шаг 1: создай список result = []
    # Шаг 2: пройди циклом for idx, task in enumerate(tasks, start=1)
    # Шаг 3: добавь f"{idx}. {task.strip()}" и после цикла верни result
    pass
''',
            "reference_solution": '''def filter_above_threshold(values: list[float], threshold: float) -> tuple[list[float], int]:
    filtered: list[float] = []
    for val in values:
        if val > threshold:
            filtered.append(val)
    return (filtered, len(filtered))


def format_numbered_tasks(tasks: list[str]) -> list[str]:
    result: list[str] = []
    for idx, task in enumerate(tasks, start=1):
        result.append(f"{idx}. {task.strip()}")
    return result
''',
            "test_code": '''from solution import filter_above_threshold, format_numbered_tasks


def test_filter_above_threshold_strict_comparison():
    nums = [10, 25, 15, 30]
    res_list, res_count = filter_above_threshold(nums, 15)
    assert res_list == [25, 30]
    assert res_count == 2
    assert nums == [10, 25, 15, 30]


def test_filter_above_threshold_empty_and_none_match():
    assert filter_above_threshold([], 0) == ([], 0)
    assert filter_above_threshold([-5, 0, 3], 10) == ([], 0)


def test_format_numbered_tasks():
    assert format_numbered_tasks(["купить кофе", "  написать тесты "]) == [
        "1. купить кофе",
        "2. написать тесты",
    ]
    assert format_numbered_tasks([]) == []
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Проверь отступ у return",
                    "content": "Убедись, что `return` стоит на одном уровне с `for`, а не внутри него. Порог `val > threshold` — строго больше (`>`).",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Как использовать enumerate",
                    "content": "`for idx, task in enumerate(tasks, start=1):` сразу даёт номера `1, 2, 3...`. Добавляй в список строку `f'{idx}. {task.strip()}'`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Готовая структура обеих функций",
                    "content": "В первой: `filtered = []`, цикл с `if val > threshold: filtered.append(val)`, затем `return (filtered, len(filtered))`. Во второй: `result = []`, цикл с `enumerate(tasks, start=1)`, `return result`.",
                },
            ],
        },
        {
            "id": "m1-l7-list-comprehensions",
            "order": 7,
            "title": "Списочные выражения (List Comprehensions)",
            "lesson_type": "python",
            "xp": 95,
            "estimated_minutes": 14,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Короткая запись цикла-преобразования в одну строку\n\n"
                "Часто в Python нужно взять список, отфильтровать элементы и каждый немного изменить. "
                "Вместо 4 строк `result = [] -> for -> if -> append` можно написать **list comprehension**:\n\n"
                "```python\n"
                "[<что положить> for <элемент> in <список> if <условие>]\n"
                "```\n\n"
                "Читается слева направо: *«положи `<что>` для каждого `<элемента>` из `<списка>`, если выполняется `<условие>`»*.\n\n"
                "#### Когда использовать comprehension, а когда обычный `for`?\n"
                "- **List comprehension:** когда нужно просто получить новый список из простого преобразования и/или одного фильтра (`[x * 2 for x in nums if x > 0]`).\n"
                "- **Обычный `for`:** когда внутри несколько сложных ветвлений, счётчиков или вызовов с побочным эффектом (например `print`)."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: превращаем цикл в list comprehension\n\n"
                "**Было (обычный `for`):**\n"
                "```python\n"
                "names = [\"  ali \", \"\", \"dana\"]\n"
                "cleaned = []\n"
                "for name in names:\n"
                "    if name.strip():\n"
                "        cleaned.append(name.strip().upper())\n"
                "```\n\n"
                "**Стало (одна чистая строка):**\n"
                "```python\n"
                "def clean_upper_names(names: list[str]) -> list[str]:\n"
                "    return [name.strip().upper() for name in names if name.strip()]\n"
                "```\n\n"
                "**Трассировка для `[\"  ali \", \"\", \"dana\"]`:**\n"
                "1. `\"  ali \"`: `name.strip()` -> `\"ali\"` (непусто) -> кладём `\"ALI\"`.\n"
                "2. `\"\"`: `name.strip()` -> `\"\"` (ложно) -> пропускаем.\n"
                "3. `\"dana\"`: `name.strip()` -> `\"dana\"` -> кладём `\"DANA\"`.\n"
                "4. Возвращается `[\"ALI\", \"DANA\"]`.\n\n"
                "> **Частая ошибка:** поставить фильтр `if` **перед** `for` вместо конца — в конце стоит фильтр (пропуск элементов), а перед `for` пишется только тернарный выбор `A if cond else B`."
            ),
            "official_docs": {
                "title": "Python Tutorial — List Comprehensions",
                "url": "https://docs.python.org/3/tutorial/datastructures.html#list-comprehensions",
                "signature": "[expr for item in iterable if condition]",
                "ru_explanation": (
                    "Списочные выражения компактно создают новый список, применяя выражение к каждому элементу, прошедшему опциональное условие `if`."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-07",
                "title": "Мост: цикл for + append -> [expr for x in items if cond]",
                "what_to_draw": (
                    "Нарисуй две колонки со стрелками переезда частей кода: блок `append(expr)` едет в начало `[expr ...]`, "
                    "`for x in items:` — в середину, а `if cond:` — в конец перед закрывающей `]`."
                ),
                "why_it_matters": (
                    "List comprehensions — визитная карточка читаемого Python-кода, их постоянно используют при подготовке данных и фич."
                ),
            },
            "interview_trap": {
                "question": "В чём разница между `[x for x in nums if x > 0]` и `[x if x > 0 else 0 for x in nums]`? И почему антипаттерн писать `[print(x) for x in items]`?",
                "ideal_answer": (
                    "Первое выражение фильтрует список (отрицательные числа выбрасываются, длина списка может уменьшиться). "
                    "Второе выражение трансформирует каждый элемент через `if/else`, поэтому длина списка сохраняется. "
                    "`[print(x) for x in items]` — плохая практика, потому что ради побочного эффекта создаётся ненужный список из `[None, None, ...]`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две функции в `solution.py` с использованием list comprehensions:\n\n"
                "1. **`square_positives(nums: list[int]) -> list[int]`**:\n"
                "   - Верни список квадратов (`x ** 2`) только для чисел **строго больше `0`**, сохраняя порядок.\n"
                "   - Примеры:\n"
                "     - `square_positives([-3, 0, 2, 5])` → `[4, 25]`\n"
                "     - `square_positives([-1, 0])` → `[]`\n\n"
                "2. **`clean_short_tags(tags: list[str], max_len: int = 10) -> list[str]`**:\n"
                "   - У каждого тега убери пробелы по краям (`.strip()`) и приведи к нижнему регистру (`.lower()`).\n"
                "   - Оставь только непустые очищенные теги длиной `<= max_len`.\n"
                "   - Примеры:\n"
                "     - `clean_short_tags([\"  Python \", \"\", \"  ML  \", \"superlongtag\"], max_len=6)` → `[\"python\", \"ml\"]`\n"
                "     - `clean_short_tags([\"   \"])` → `[]`"
            ),
            "starter_code": '''def square_positives(nums: list[int]) -> list[int]:
    # Шаг 1: напиши return [x ** 2 for x in nums if ...]
    pass


def clean_short_tags(tags: list[str], max_len: int = 10) -> list[str]:
    # Шаг 1: сначала очисти теги (tag.strip().lower())
    # Шаг 2: оставь только непустые строки с len(...) <= max_len
    pass
''',
            "reference_solution": '''def square_positives(nums: list[int]) -> list[int]:
    return [x ** 2 for x in nums if x > 0]


def clean_short_tags(tags: list[str], max_len: int = 10) -> list[str]:
    cleaned = [tag.strip().lower() for tag in tags]
    return [tag for tag in cleaned if tag and len(tag) <= max_len]
''',
            "test_code": '''from solution import clean_short_tags, square_positives


def test_square_positives_positive_and_zero():
    assert square_positives([-3, 0, 2, 5]) == [4, 25]
    assert square_positives([1, 4]) == [1, 16]


def test_square_positives_nonpositive_and_empty():
    assert square_positives([-1, -2, 0]) == []
    assert square_positives([]) == []


def test_clean_short_tags_filtering_and_normalization():
    raw = ["  Python ", "", "   ", "  ML  ", "superlongtagname", "FastAPI"]
    assert clean_short_tags(raw, max_len=7) == ["python", "ml", "fastapi"]
    assert clean_short_tags(["  AI  "]) == ["ai"]


def test_clean_short_tags_empty_and_zero_limit():
    assert clean_short_tags(["   ", ""]) == []
    assert clean_short_tags(["toolong"], max_len=0) == []
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Фильтр в конце скобок",
                    "content": "В `square_positives` положи `x ** 2` для каждого `x` в `nums`, если `x > 0`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Разбей очистку тегов на два шага",
                    "content": "Чтобы не повторять `.strip().lower()` три раза, сначала сделай `cleaned = [t.strip().lower() for t in tags]`, а затем отфильтруй `[t for t in cleaned if t and len(t) <= max_len]`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Точные выражения для обеих функций",
                    "content": "1) `return [x ** 2 for x in nums if x > 0]`. 2) `cleaned = [t.strip().lower() for t in tags]`, потом `return [t for t in cleaned if t and len(t) <= max_len]`.",
                },
            ],
        },
        {
            "id": "m1-l8-nested-lists-matrices",
            "order": 8,
            "title": "Вложенные списки (таблицы) и параллельный обход zip()",
            "lesson_type": "python",
            "xp": 95,
            "estimated_minutes": 15,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Списки внутри списков и одновременный обход двух списков\n\n"
                "Таблицу (или матрицу оценок/измерений) в базовом Python удобно хранить как **список списков**:\n"
                "`matrix = [[10, 20], [30, 40]]`.\n"
                "- Первый индекс выбирает строку: `matrix[0]` → `[10, 20]`.\n"
                "- Второй индекс выбирает ячейку внутри строки: `matrix[0][1]` → `20`.\n"
                "- Чтобы обработать таблицу, можно идти циклом по строкам `for row in matrix:` (а внутри, если нужно, по ячейкам `for cell in row:`).\n\n"
                "#### Параллельный обход `zip(list_a, list_b)`:\n"
                "Когда у тебя есть два связанных списка (например, `names = [\"Аня\", \"Боря\"]` и `scores = [85, 92]`), "
                "`for name, score in zip(names, scores):` склеивает их попарно, как застёжка-молния! "
                "Если один список короче другого, `zip` аккуратно остановится по короткому без `IndexError`."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: сумма каждой строки таблицы и zip\n\n"
                "**Задача-аналог:** дана таблица чисел `matrix`; посчитать сумму каждой строки.\n\n"
                "```python\n"
                "def row_sums(matrix: list[list[int]]) -> list[int]:\n"
                "    totals = []\n"
                "    for row in matrix:          # берём одну строку за раз\n"
                "        row_total = 0\n"
                "        for val in row:         # внутренний цикл по элементам строки\n"
                "            row_total += val\n"
                "        totals.append(row_total)\n"
                "    return totals\n"
                "```\n\n"
                "**Трассировка для `[[10, 20], [], [5]]`:**\n"
                "- Строка `[10, 20]` → `row_total = 30` → `totals = [30]`.\n"
                "- Строка `[]` → внутренний цикл не крутится → `row_total = 0` → `totals = [30, 0]`.\n"
                "- Строка `[5]` → `totals = [30, 0, 5]`.\n\n"
                "> **Частая ошибка:** в среднем значении строки делить `sum(row) / len(row)` без проверки `if not row:`, получая `ZeroDivisionError` на пустой строке `[]`."
            ),
            "official_docs": {
                "title": "Built-in Functions — zip()",
                "url": "https://docs.python.org/3/library/functions.html#zip",
                "signature": "zip(*iterables) -> iterator of tuples",
                "ru_explanation": (
                    "`zip` объединяет элементы из нескольких последовательностей в кортежи на каждой позиции и завершается, когда заканчивается самая короткая последовательность."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-08",
                "title": "Сетка matrix[row][col] и застёжка zip(a, b)",
                "what_to_draw": (
                    "Нарисуй таблицу 2x3 и подпиши `matrix[строка][столбец]`; "
                    "рядом нарисуй два столбца `labels` и `values`, соединённые зубцами молнии `zip()` в пары `(label, value)`."
                ),
                "why_it_matters": (
                    "Батчи данных, матрицы признаков и склейка заголовков с колонками в CSV/RAG-пайплайнах работают ровно по этому принципу."
                ),
            },
            "interview_trap": {
                "question": "Что сделает `zip([\"a\", \"b\", \"c\"], [10, 20])` при разной длине списков? И почему при обработке пустой строки `[]` в матрице легко получить `ZeroDivisionError`?",
                "ideal_answer": (
                    "Обычный `zip` остановится по самому короткому списку и выдаст две пары: `('a', 10)` и `('b', 20)`, отбросив `'c'`. "
                    "В матрице одна из вложенных строк может быть пустой (`len(row) == 0`), поэтому перед вычислением среднего `sum(row) / len(row)` обязательна проверка `if not row:`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две функции в `solution.py`:\n\n"
                "1. **`row_averages(matrix: list[list[float]]) -> list[float]`**:\n"
                "   - Для каждой строки `row` в `matrix` посчитай среднее арифметическое, округлённое до 2 знаков (`round(sum(row) / len(row), 2)`).\n"
                "   - Если строка пустая `[]`, её среднее должно быть `0.0` (без `ZeroDivisionError`!).\n"
                "   - Если сама `matrix` пустая `[]`, верни `[]`.\n"
                "   - Примеры:\n"
                "     - `row_averages([[10, 20], [], [5, 10, 15]])` → `[15.0, 0.0, 10.0]`\n"
                "     - `row_averages([])` → `[]`\n\n"
                "2. **`pair_labels_and_values(labels: list[str], values: list[int]) -> list[str]`**:\n"
                "   - Используя `zip(labels, values)`, собери список строк формата `f\"{label}: {value}\"`.\n"
                "   - Примеры:\n"
                "     - `pair_labels_and_values([\"cpu\", \"ram\"], [45, 70])` → `[\"cpu: 45\", \"ram: 70\"]`\n"
                "     - `pair_labels_and_values([\"a\", \"b\"], [1])` → `[\"a: 1\"]`"
            ),
            "starter_code": '''def row_averages(matrix: list[list[float]]) -> list[float]:
    # Шаг 1: создай список averages = []
    # Шаг 2: пройди циклом for row in matrix:
    #        если not row -> добавь 0.0, иначе -> round(sum(row) / len(row), 2)
    # Шаг 3: верни averages
    pass


def pair_labels_and_values(labels: list[str], values: list[int]) -> list[str]:
    # Шаг 1: используй for label, value in zip(labels, values)
    # Шаг 2: верни список строк f"{label}: {value}"
    pass
''',
            "reference_solution": '''def row_averages(matrix: list[list[float]]) -> list[float]:
    averages: list[float] = []
    for row in matrix:
        if not row:
            averages.append(0.0)
        else:
            averages.append(round(sum(row) / len(row), 2))
    return averages


def pair_labels_and_values(labels: list[str], values: list[int]) -> list[str]:
    return [f"{label}: {value}" for label, value in zip(labels, values)]
''',
            "test_code": '''from solution import pair_labels_and_values, row_averages


def test_row_averages_normal_and_rounding():
    assert row_averages([[10, 20], [5, 10, 15]]) == [15.0, 10.0]
    assert row_averages([[1, 2, 4]]) == [2.33]


def test_row_averages_empty_rows_and_empty_matrix():
    assert row_averages([[10, 20], [], [5]]) == [15.0, 0.0, 5.0]
    assert row_averages([[]]) == [0.0]
    assert row_averages([]) == []


def test_pair_labels_and_values_zip_behavior():
    assert pair_labels_and_values(["cpu", "ram"], [45, 70]) == ["cpu: 45", "ram: 70"]
    assert pair_labels_and_values(["a", "b"], [1]) == ["a: 1"]
    assert pair_labels_and_values([], [1, 2]) == []
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Защити пустую строку в row_averages",
                    "content": "Внутри цикла `for row in matrix:` первым делом проверь `if not row:` — тогда добавляй `0.0` и не дели на `len(row)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Распаковка пар в zip()",
                    "content": "Цикл `for label, value in zip(labels, values):` сам распаковывает каждый кортеж на две переменные `label` и `value`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Скелет обеих функций",
                    "content": "`row_averages`: проверяй `if not row: averages.append(0.0) else: averages.append(round(sum(row) / len(row), 2))`. `pair_labels_and_values`: `return [f'{label}: {value}' for label, value in zip(labels, values)]`.",
                },
            ],
        },
        {
            "id": "m1-l9-strings-split-clean",
            "order": 9,
            "title": "Строки, .strip(), .split(), .join() и очистка ввода",
            "lesson_type": "python",
            "xp": 100,
            "estimated_minutes": 15,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Строка — неизменяемый текст, который легко превратить в список слов\n\n"
                "У строки `str` есть индексы `s[0]`, срезы `s[:3]` и проверка `in`, как у списка. "
                "Но строка **неизменяема**: методы вроде `.strip()` не меняют её на месте, а возвращают **новую** строку — её нужно сохранить в переменную (`s = s.strip()`).\n\n"
                "#### Четыре главных инструмента для разбора текста:\n"
                "1. `.strip()` — убирает пробелы, табы и `\\n` с обоих краёв строки.\n"
                "2. `.lower()` — переводит буквы в нижний регистр (удобно при сравнении `\"YES\"` и `\"yes\"`).\n"
                "3. `.split()` vs `.split(\"=\")`:\n"
                "   - `text.split()` **без аргументов** режет по любым пробелам/переносам и **сам выкидывает лишние пустые куски**!\n"
                "   - `line.split(\"=\", 1)` режет строку строго по первому знаку `=` (удобно, если внутри значения тоже встречается `=`).\n"
                "4. `\" \".join(words)` — склеивает список строк `words` обратно в одну строку через пробел."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: нормализация тегов из CSV-строки\n\n"
                "**Задача-аналог:** из строки `\"  Python , , DATA , python \"` получить очищенный список непустых тегов в нижнем регистре.\n\n"
                "```python\n"
                "def normalize_csv_tags(raw: str) -> list[str]:\n"
                "    result = []\n"
                "    for part in raw.split(\",\"):\n"
                "        clean = part.strip().lower()  # \"  Python \" -> \"python\"\n"
                "        if clean:                     # пропускаем пустую \" \"\n"
                "            result.append(clean)\n"
                "    return result\n"
                "```\n\n"
                "**Трассировка:**\n"
                "- `raw.split(\",\")` даёт `[\"  Python \", \" \", \" DATA \", \" python \"]`.\n"
                "- Второй элемент `\" \"` после `.strip()` становится `\"\"`, поэтому `if clean:` его отсекает.\n"
                "- Итог: `[\"python\", \"data\", \"python\"]`.\n\n"
                "> **Частая ошибка:** вызвать `s.strip()` без присваивания (`s.strip()` вместо `s = s.strip()`) — исходная переменная `s` останется с пробелами!"
            ),
            "official_docs": {
                "title": "Python Docs — String Methods (strip, split, join)",
                "url": "https://docs.python.org/3/library/stdtypes.html#string-methods",
                "signature": "s.strip() | s.lower() | s.split(sep=None, maxsplit=-1) | sep.join(list_of_str)",
                "ru_explanation": (
                    "`s.split()` без разделителя удаляет ведущие/хвостовые пробелы и группирует подряд идущие пробельные символы; "
                    "`sep.join(...)` объединяет список строк."
                ),
            },
            "notebook_prompt": {
                "note_number": "M1-09",
                "title": "Текстовый конвейер: str -> .split() -> list[str] -> .join() -> str",
                "what_to_draw": (
                    "Нарисуй цепочку превращений для `'  Hi   ALL  '`: "
                    "`.split()` превращает строку в коробку-список `['Hi', 'ALL']`, преобразование `.lower()` даёт `['hi', 'all']`, "
                    "а `' '.join(...)` склеивает обратно в чистую строку `'hi all'`."
                ),
                "why_it_matters": (
                    "Парсинг логов, переменных окружения `.env`, CLI-команд и пользовательского ввода всегда начинается с `strip/split/lower`."
                ),
            },
            "interview_trap": {
                "question": "В чём разница между `'  a   b  '.split()` и `'  a   b  '.split(' ')`? Что будет при вызове `', '.join([1, 2, 3])`?",
                "ideal_answer": (
                    "Вызов `.split()` без аргументов удаляет лишние пробелы по краям и между словами, возвращая `['a', 'b']`. "
                    "`.split(' ')` режет строго по каждому одиночному пробелу и вернёт `['', '', 'a', '', '', 'b', '', '']`. "
                    "`', '.join([1, 2, 3])` упадёт с `TypeError`, так как `.join()` принимает только элементы типа `str`."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две функции в `solution.py`:\n\n"
                "1. **`normalize_words(text: str) -> str`**:\n"
                "   - Разбей `text` на слова через `.split()` (без аргументов, чтобы схлопнуть лишние пробелы и `\\n`), "
                "приведи каждое слово к нижнему регистру `.lower()` и склей обратно одним пробелом `\" \".join(...)`.\n"
                "   - Примеры:\n"
                "     - `normalize_words(\"  Hello   WORLD \\n Python  \")` → `\"hello world python\"`\n"
                "     - `normalize_words(\"   \")` → `\"\"`\n\n"
                "2. **`parse_key_value_line(line: str) -> tuple[str, str] | None`**:\n"
                "   - Разбери строку формата `\"key = value\"`.\n"
                "   - Если в `line` нет `'='`, верни `None`.\n"
                "   - Раздели по **первому** `'='` (`line.split(\"=\", 1)`), очисти ключ `.strip().lower()`, а значение `.strip()`.\n"
                "   - Если после очистки ключ или значение пустые — верни `None`.\n"
                "   - Иначе верни `(key, value)`.\n"
                "   - Примеры:\n"
                "     - `parse_key_value_line(\"  Host = localhost:8000 \")` → `(\"host\", \"localhost:8000\")`\n"
                "     - `parse_key_value_line(\"token = abc=123\")` → `(\"token\", \"abc=123\")`\n"
                "     - `parse_key_value_line(\"broken_line\")` → `None`\n"
                "     - `parse_key_value_line(\" = val\")` → `None`"
            ),
            "starter_code": '''def normalize_words(text: str) -> str:
    # Шаг 1: разбей текст на слова через text.split()
    # Шаг 2: переведи каждое слово в .lower()
    # Шаг 3: склей через " ".join(...) и верни строку
    pass


def parse_key_value_line(line: str) -> tuple[str, str] | None:
    # Шаг 1: проверь, есть ли "=" в строке (if "=" not in line: return None)
    # Шаг 2: раздели по первому "=" через line.split("=", 1)
    # Шаг 3: очисти key (.strip().lower()) и value (.strip()); если кто-то пуст -> None, иначе (key, value)
    pass
''',
            "reference_solution": '''def normalize_words(text: str) -> str:
    words = [word.lower() for word in text.split()]
    return " ".join(words)


def parse_key_value_line(line: str) -> tuple[str, str] | None:
    if "=" not in line:
        return None
    raw_key, raw_value = line.split("=", 1)
    key = raw_key.strip().lower()
    value = raw_value.strip()
    if not key or not value:
        return None
    return (key, value)
''',
            "test_code": '''from solution import normalize_words, parse_key_value_line


def test_normalize_words():
    assert normalize_words("  Hello   WORLD \\n Python  ") == "hello world python"
    assert normalize_words("Single") == "single"
    assert normalize_words("   \\n\\t  ") == ""


def test_parse_key_value_line_valid_and_multiple_equals():
    assert parse_key_value_line("  Host = localhost:8000 ") == ("host", "localhost:8000")
    assert parse_key_value_line("token = abc=123") == ("token", "abc=123")


def test_parse_key_value_line_invalid():
    assert parse_key_value_line("broken_line") is None
    assert parse_key_value_line(" = val") is None
    assert parse_key_value_line("KEY =   ") is None
    assert parse_key_value_line("") is None
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "split() без аргументов сам убирает лишние пробелы",
                    "content": "Вызов `text.split()` автоматически разбивает строку по пробелам и переносам, не оставляя пустых строк. Затем приведи слова к `.lower()`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Как делить строку только по первому '='",
                    "content": "Второй аргумент `maxsplit=1` в `line.split('=', 1)` гарантирует ровно два куска, даже если в значении тоже есть знак `=`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Полный каркас обеих функций",
                    "content": "`normalize_words`: `return ' '.join([w.lower() for w in text.split()])`. `parse_key_value_line`: `raw_key, raw_val = line.split('=', 1)`, очисти через `.strip()`, проверь `if not key or not value: return None`, верни `(key, value)`.",
                },
            ],
        },
    ],
}
