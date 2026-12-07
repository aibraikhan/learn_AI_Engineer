# Мини-Boss M1: CLI-анализатор логов и расходов

Первый практический проект из блока **Python с нуля I (M1)**.  
Здесь нужно закрепить только базовые кирпичики без ООП, словарей и `try/except`:
`def`/`return`, списки, кортежи, циклы `for`, срезы и очистку строк (`.strip()`, `.lower()`, `.split()`).

## Где писать код

Открой файл [analyzer.py](analyzer.py) и реализуй 4 функции:

1. `parse_expense_lines(lines: list[str]) -> list[tuple[str, float]]` — парсинг строк вида `"Food: 250.50"` с пропуском пустых строк, `# комментариев`, битых строк без `:` и сумм `<= 0`.
2. `filter_large_expenses(records: list[tuple[str, float]], min_amount: float) -> list[tuple[str, float]]` — фильтр крупных трат в **новый** список без мутации исходного.
3. `summarize_by_prefix(records: list[tuple[str, float]], prefix: str) -> tuple[int, float]` — подсчёт количества и суммы по префиксу категории (с округлением до 2 знаков).
4. `top_expense(records: list[tuple[str, float]]) -> tuple[str, float] | None` — поиск самой крупной траты с безопасным возвратом `None` на пустом списке.

## Как проверить решение

Запусти проверку прямо из интерфейса платформы (кнопка **Проверить Boss Stage** на карточке модуля **M1**) или через `pytest`.
