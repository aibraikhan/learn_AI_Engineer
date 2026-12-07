"""Мини-Boss M1: CLI-анализатор логов и расходов.

Реализуй все 4 функции, используя только навыки из M1:
def/return, списки, кортежи, циклы for, срезы и строковые методы (.strip, .lower, .split).
"""


def parse_expense_lines(lines: list[str]) -> list[tuple[str, float]]:
    """Разобрать строки вида 'категория: сумма' в список (category, amount).

    Правила:
    - Пропускай пустые строки и строки, начинающиеся с '#' (после .strip()).
    - Пропускай строки без ':' или с пустой категорией/суммой.
    - Дели по первому ':' (split(":", 1)).
    - Категорию очисти (.strip().lower()), сумму преобразуй в float(...).
    - Пропускай записи, где сумма <= 0.
    """
    # Шаг 1: создай пустой список records = []
    # Шаг 2: пройди циклом for line in lines: и очисти края line.strip()
    # Шаг 3: проверь пустую строку, комментарий '#' и наличие ':'
    # Шаг 4: раздели через split(":", 1), проверь непустые части и amount > 0, добавь (category, amount)
    raise NotImplementedError


def filter_large_expenses(
    records: list[tuple[str, float]],
    min_amount: float,
) -> list[tuple[str, float]]:
    """Вернуть новый список записей с суммой >= min_amount (не мутируя records)."""
    # Шаг 1: собери новый список через цикл for или list comprehension
    # Шаг 2: оставь только пары (category, amount), где amount >= min_amount
    raise NotImplementedError


def summarize_by_prefix(
    records: list[tuple[str, float]],
    prefix: str,
) -> tuple[int, float]:
    """Посчитать количество и сумму (round(..., 2)) записей, чья категория начинается с prefix."""
    # Шаг 1: очисти prefix = prefix.strip().lower(); если пуст — сразу верни (0, 0.0)
    # Шаг 2: в цикле посчитай count и total для category.startswith(prefix)
    # Шаг 3: верни (count, round(total, 2))
    raise NotImplementedError


def top_expense(records: list[tuple[str, float]]) -> tuple[str, float] | None:
    """Вернуть запись с самой большой суммой, или None если список пуст."""
    # Шаг 1: если not records — верни None (защита от IndexError!)
    # Шаг 2: возьми best = records[0] и в цикле обновляй, если amount > best[1]
    # Шаг 3: верни best
    raise NotImplementedError
