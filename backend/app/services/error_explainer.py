from __future__ import annotations

import re
from typing import Any

_MAX_EXPLANATIONS = 3

_SOLUTION_LINE_RE = re.compile(r'solution\.py(?:["\'],\s*line\s+|:)(\d+)')
_SYNTAX_DETAIL_RE = re.compile(r"SyntaxError:\s*(.+)")
_INDENT_DETAIL_RE = re.compile(r"IndentationError:\s*(.+)")
_NAME_ERROR_RE = re.compile(r"NameError:\s*name\s+['\"]([^'\"]+)['\"]\s+is\s+not\s+defined")
_UNBOUND_LOCAL_RE = re.compile(
    r"UnboundLocalError:\s*cannot access local variable\s+['\"]([^'\"]+)['\"]"
)
_IMPORT_FROM_SOLUTION_RE = re.compile(
    r"ImportError:\s*cannot import name\s+['\"]([^'\"]+)['\"]\s+from\s+['\"]solution['\"]"
)
_MODULE_NOT_FOUND_RE = re.compile(
    r"(?:ModuleNotFoundError|ImportError):\s*No module named\s+['\"]([^'\"]+)['\"]"
)
_TYPE_ERROR_RE = re.compile(r"TypeError:\s*(.+)")
_ATTR_NONETYPE_RE = re.compile(
    r"AttributeError:\s*'NoneType'\s+object\s+has\s+no\s+attribute\s+'([^']+)'"
)
_ATTR_TYPE_RE = re.compile(
    r"AttributeError:\s*'([^']+)'\s+object\s+has\s+no\s+attribute\s+'([^']+)'"
)
_KEY_ERROR_RE = re.compile(r"KeyError:\s*(.+)")
_VALUE_ERROR_RE = re.compile(r"ValueError:\s*(.+)")
_ASSERT_EQ_RE = re.compile(r"^\s*(?:E\s+)?(?:AssertionError:\s*)?assert\s+(.+?)\s*==\s*(.+?)\s*$", re.MULTILINE)
_ASSERT_NONE_RE = re.compile(
    r"(?:^\s*(?:E\s+)?(?:AssertionError:\s*)?assert\s+None\b|\bwhere\s+None\s*=|\bisinstance\s*\(\s*None\s*,)",
    re.MULTILINE,
)
_DID_NOT_RAISE_RE = re.compile(r"DID NOT RAISE\s+([^\n]+)")

_SQL_NO_SUCH_TABLE_RE = re.compile(r"no such table:\s*([^\s;]+)", re.IGNORECASE)
_SQL_NO_SUCH_COL_RE = re.compile(r"no such column:\s*([^\s;]+)", re.IGNORECASE)
_SQL_AMBIGUOUS_COL_RE = re.compile(r"ambiguous column name:\s*([^\s;]+)", re.IGNORECASE)


def _truncate(value: str, max_len: int = 100) -> str:
    cleaned = " ".join(value.strip().split())
    if len(cleaned) <= max_len:
        return cleaned
    return f"{cleaned[: max_len - 1]}…"


def _extract_solution_line(text: str) -> str:
    matches = _SOLUTION_LINE_RE.findall(text)
    if not matches:
        return ""
    return f" (строка {matches[-1]})"


def _make_item(
    error_type: str, headline: str, explanation: str, what_to_check: str
) -> dict[str, str]:
    return {
        "error_type": error_type,
        "headline": headline,
        "explanation": explanation,
        "what_to_check": what_to_check,
    }


def _code_prints_without_return(student_code: str) -> bool:
    has_print = bool(re.search(r"\bprint\s*\(", student_code))
    has_return = bool(re.search(r"\breturn\b", student_code))
    return has_print and not has_return


def _explain_sql_text(text: str, sql_diff_hint: str | None) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    combined = "\n".join(p for p in [sql_diff_hint or "", text] if p).strip()
    lower = combined.lower()

    if (
        "forbidden sql" in lower
        or "разрешены только read-only" in lower
        or "разрешён только один read-only" in lower
        or "not authorized" in lower
    ):
        items.append(
            _make_item(
                "ForbiddenSQL",
                "Запрос отклонён политикой безопасности (только чтение)",
                "В тренажёре разрешён только один read-only запрос SELECT или WITH. Команды изменения данных (INSERT, UPDATE, DELETE, DROP, ALTER, CREATE) и несколько запросов через ';' заблокированы.",
                "Удалите модифицирующие инструкции и оставьте один корректный SELECT или WITH запрос.",
            )
        )
        return items

    if "sql-запрос пуст" in lower:
        items.append(
            _make_item(
                "EmptySQL",
                "SQL-запрос пока пуст",
                "В редакторе нет исполняемого SQL-запроса (либо остались только комментарии '--').",
                "Напишите SELECT-запрос согласно условию задачи и запустите проверку.",
            )
        )
        return items

    if m := _SQL_NO_SUCH_TABLE_RE.search(combined):
        tbl = m.group(1)
        items.append(
            _make_item(
                "SQLTableError",
                f"Таблица '{tbl}' не найдена",
                f"В схеме базы данных этого урока отсутствует таблица с именем '{tbl}'. Чаще всего это опечатка в названии.",
                "Проверьте точные имена таблиц в подсказке схемы над редактором и в описании задачи.",
            )
        )

    if m := _SQL_NO_SUCH_COL_RE.search(combined):
        col = m.group(1)
        items.append(
            _make_item(
                "SQLColumnError",
                f"Столбец '{col}' не найден",
                f"SQLite не нашёл столбец '{col}' в выбранных таблицах. Причиной может быть опечатка, пропущенный JOIN или попытка использовать псевдоним (alias) из SELECT внутри WHERE.",
                "Сверьте имя столбца со схемой, проверьте префикс таблицы/алиаса и помните: WHERE выполняется раньше SELECT.",
            )
        )

    if m := _SQL_AMBIGUOUS_COL_RE.search(combined):
        col = m.group(1)
        items.append(
            _make_item(
                "SQLAmbiguousColumn",
                f"Неоднозначное имя столбца '{col}'",
                f"Столбец '{col}' присутствует сразу в нескольких таблицах в JOIN, поэтому база данных не может понять, из какой таблицы его брать.",
                f"Уточните таблицу через точку или алиас, например: table_alias.{col}.",
            )
        )

    if "syntax error" in lower or "incomplete input" in lower:
        items.append(
            _make_item(
                "SQLSyntaxError",
                "Синтаксическая ошибка в SQL-запросе",
                "В запросе нарушена структура SQL: возможна лишняя или пропущенная запятая, незакрытая кавычка/скобка или неверный порядок блоков.",
                "Проверьте стандартный порядок: SELECT → FROM → JOIN → WHERE → GROUP BY → HAVING → ORDER BY → LIMIT.",
            )
        )

    if not items and sql_diff_hint:
        hint_lower = sql_diff_hint.lower()
        if "порядок" in hint_lower:
            items.append(
                _make_item(
                    "SQLOrderMismatch",
                    "Строки верные, но нарушен порядок сортировки",
                    "Набор строк совпадает с правильным ответом, однако порядок следования записей отличается от ожидаемого.",
                    "Добавьте или проверьте предложение ORDER BY (направление ASC / DESC и дополнительные столбцы сортировки).",
                )
            )
        elif "колонок" in hint_lower:
            items.append(
                _make_item(
                    "SQLColumnsMismatch",
                    "Не совпадают столбцы результата",
                    sql_diff_hint,
                    "Проверьте список выбираемых столбцов и их точные имена через AS согласно условию.",
                )
            )
        elif "количество строк" in hint_lower:
            items.append(
                _make_item(
                    "SQLRowCountMismatch",
                    "Не совпадает число возвращённых строк",
                    sql_diff_hint,
                    "Проверьте фильтрацию в WHERE / HAVING, тип объединения (INNER JOIN vs LEFT JOIN) и LIMIT.",
                )
            )
        else:
            items.append(
                _make_item(
                    "SQLResultMismatch",
                    "Результат SQL-запроса отличается от ожидаемого",
                    sql_diff_hint,
                    "Проверьте условия фильтрации, агрегатные функции, GROUP BY и вычисляемые выражения.",
                )
            )

    if not items and combined:
        items.append(
            _make_item(
                "SQLError",
                "Ошибка выполнения SQL-запроса",
                _truncate(combined, 180),
                "Проверьте синтаксис SQL и названия таблиц/столбцов по схеме урока.",
            )
        )

    return items


def _explain_python_chunk(text: str, student_code: str) -> dict[str, str] | None:
    if not text.strip():
        return None

    line_suffix = _extract_solution_line(text)

    if "Sandbox policy blocked" in text:
        return _make_item(
            "SandboxPolicy",
            "Запрещённый модуль или встроенная функция",
            "Песочница безопасности блокирует системные модули (например, subprocess, socket, ctypes) и небезопасные вызовы (eval, exec, compile).",
            "Уберите запрещённый импорт или вызов и решите задачу стандартным безопасным Python-кодом.",
        )

    if "Execution timed out" in text:
        return _make_item(
            "TimeoutError",
            "Превышен лимит времени выполнения",
            "Программа работала слишком долго и была остановлена по таймауту. Чаще всего это происходит из-за бесконечного цикла while или рекурсии без выхода.",
            "Проверьте условие завершения цикла while / рекурсии и убедитесь, что состояние меняется на каждом шаге.",
        )

    if "TabError:" in text:
        return _make_item(
            "TabError",
            f"Смешаны табы и пробелы в отступах{line_suffix}",
            "В Python нельзя смешивать символы табуляции (Tab) и пробелы для отступов в одном файле.",
            "Используйте везде одинаковые отступы из 4 пробелов.",
        )

    if m := _INDENT_DETAIL_RE.search(text):
        detail = m.group(1).lower()
        if "expected an indented block" in detail:
            expl = "После двоеточия (def, if, elif, else, for, while, class) тело блока должно иметь отступ вправо."
        elif "unexpected indent" in detail:
            expl = "На этой строке появился лишний отступ в начале, хотя новый вложенный блок здесь не открывался."
        else:
            expl = "Отступ строки не соответствует уровню вложенности окружающего блока."
        return _make_item(
            "IndentationError",
            f"Ошибка отступа{line_suffix}",
            expl,
            "Выровняйте отступы блоков ровно по 4 пробела на уровень.",
        )

    if m := _SYNTAX_DETAIL_RE.search(text):
        detail = m.group(1).lower()
        if "expected ':'" in detail:
            return _make_item(
                "SyntaxError",
                f"Пропущено двоеточие ':'{line_suffix}",
                "В конце заголовка функции def, условия if/elif/else, цикла for/while или class обязательно ставится двоеточие ':'.",
                "Добавьте ':' в конце указанной строки.",
            )
        if "unterminated string" in detail or "eol while scanning string" in detail:
            return _make_item(
                "SyntaxError",
                f"Незакрытая строка (кавычка){line_suffix}",
                "Текстовая строка открыта кавычкой, но до конца строки парная закрывающая кавычка не найдена.",
                "Проверьте, что все кавычки (' или \") закрыты правильно.",
            )
        if "cannot assign to" in detail or "maybe you meant '=='" in detail:
            return _make_item(
                "SyntaxError",
                f"Перепутаны '=' и '==' (или неверное присваивание){line_suffix}",
                "Одиночное '=' записывает значение в переменную (слева должно быть имя переменной), а двойное '==' проверяет равенство.",
                "В условиях if/while используйте '==' вместо '=', а при присваивании ставьте имя переменной слева.",
            )
        if "was never closed" in detail or "closing parenthesis" in detail or "unexpected eof" in detail:
            return _make_item(
                "SyntaxError",
                f"Незакрытая или лишняя скобка{line_suffix}",
                "Количество открытых и закрытых скобок '()', '[]' или '{}' не совпадает.",
                "Проверьте парность всех скобок в указанной строке и строках выше.",
            )
        if "'return' outside function" in detail:
            return _make_item(
                "SyntaxError",
                f"Оператор return оказался вне функции{line_suffix}",
                "Команда return может находиться только внутри тела функции def с отступом.",
                "Проверьте отступ перед return, чтобы он относился к нужной функции.",
            )
        return _make_item(
            "SyntaxError",
            f"Синтаксическая ошибка{line_suffix}",
            "Python не смог разобрать код из-за опечатки в синтаксисе (скобки, запятая, двоеточие или ключевое слово).",
            "Проверьте указанную строку и строку перед ней — часто незакрытая скобка или двоеточие тянется сверху.",
        )

    if m := _IMPORT_FROM_SOLUTION_RE.search(text):
        sym = m.group(1)
        return _make_item(
            "ImportError",
            f"Не найдена функция или класс '{sym}'",
            f"Тест пытается импортировать '{sym}' из вашего решения, но такого имени в файле нет.",
            f"Убедитесь, что в коде определена функция/класс с точным именем '{sym}' (без опечаток).",
        )

    if m := _MODULE_NOT_FOUND_RE.search(text):
        mod_name = m.group(1)
        return _make_item(
            "ModuleNotFoundError",
            f"Модуль '{mod_name}' не найден",
            f"Python не смог импортировать модуль '{mod_name}': он не установлен или имя написано с ошибкой.",
            "Проверьте написание модуля и используйте только стандартную библиотеку или разрешённые пакеты из урока.",
        )

    if m := _NAME_ERROR_RE.search(text):
        sym = m.group(1)
        return _make_item(
            "NameError",
            f"Неизвестное имя '{sym}'{line_suffix}",
            f"Переменная или функция '{sym}' не определена на момент использования. Частые причины: опечатка в названии, обращение к переменной до её создания или забытые кавычки вокруг строки.",
            f"Проверьте точное написание '{sym}' (с учётом регистра) и убедитесь, что переменная создана выше.",
        )

    if m := _UNBOUND_LOCAL_RE.search(text):
        var = m.group(1)
        return _make_item(
            "UnboundLocalError",
            f"Переменная '{var}' использована до присваивания{line_suffix}",
            f"Внутри функции вы сначала читаете '{var}', а ниже присваиваете ей значение — Python считает её локальной, но она ещё пуста.",
            f"Задайте начальное значение переменной '{var}' до её первого чтения или передайте её через аргументы функции.",
        )

    if "NotImplementedError" in text:
        return _make_item(
            "NotImplementedError",
            "Осталась незаполненная заглушка NotImplementedError",
            "Функция выбросила NotImplementedError, так как решение в этом месте ещё не дописано.",
            "Уберите raise NotImplementedError(...) и напишите рабочую реализацию с return.",
        )

    if m := _TYPE_ERROR_RE.search(text):
        detail = m.group(1)
        d_lower = detail.lower()
        if (
            "required positional argument" in d_lower
            or "positional arguments but" in d_lower
            or "positional argument but" in d_lower
            or "unexpected keyword argument" in d_lower
        ):
            return _make_item(
                "TypeError",
                "Несовпадение параметров функции",
                "Функция определена с другим набором или количеством аргументов, чем ожидает тест.",
                "Восстановите исходную сигнатуру def ...(...) из задания и не удаляйте параметры.",
            )
        if "'nonetype' object" in d_lower or "of type 'nonetype'" in d_lower:
            return _make_item(
                "TypeError",
                "Вместо ожидаемого значения получено None",
                "Попытка использовать None в операции (например, индексация [0], цикл for или сложение). Обычно это происходит, когда вспомогательная функция забыла return.",
                "Проверьте, что функции возвращают результат через return, а не выводят его через print().",
            )
        if "unsupported operand" in d_lower or "can only concatenate str" in d_lower:
            return _make_item(
                "TypeError",
                "Несовместимые типы данных в операции",
                "Вы пытаетесь выполнить операцию над несовместимыми типами (например, сложить строку str и число int).",
                "Приведите значения к одному типу с помощью int(), float() или str(), либо проверьте типы переменных.",
            )
        if "not iterable" in d_lower or "not subscriptable" in d_lower:
            return _make_item(
                "TypeError",
                "Операция коллекции применена к неподходящему типу",
                "Цикл for или доступ по индексу [i] применён к объекту (например, числу int или None), который нельзя перебирать или индексировать.",
                "Если нужно пройтись по числам от 0 до n-1, используйте range(n); проверьте, что переменная действительно список или строка.",
            )
        if "unhashable type" in d_lower:
            return _make_item(
                "TypeError",
                "Изменяемый объект нельзя использовать в set или как ключ dict",
                "Списки (list), словари (dict) и множества (set) не могут быть ключами словаря или элементами множества.",
                "Превратите коллекцию в неизменяемый кортеж tuple(...) или реализуйте __hash__.",
            )
        return _make_item(
            "TypeError",
            f"Ошибка типов (TypeError){line_suffix}",
            "Функция или операция получила значение неподходящего типа данных.",
            "Проверьте типы входных данных и то, что возвращают промежуточные вызовы.",
        )

    if "ZeroDivisionError" in text:
        return _make_item(
            "ZeroDivisionError",
            f"Деление на ноль{line_suffix}",
            "Знаменатель при делении (/, // или %) оказался равен 0. Часто это случается при делении на len(items), когда список пуст.",
            "Добавьте проверку на пустой список или нулевой делитель перед делением.",
        )

    if "IndexError" in text:
        return _make_item(
            "IndexError",
            f"Выход за границы списка или строки{line_suffix}",
            "Запрошен индекс, которого нет (например, items[0] на пустом списке или items[len(items)] вместо len(items) - 1).",
            "Обработайте пустой список отдельно (if not items:) и проверьте границы индексов.",
        )

    if m := _KEY_ERROR_RE.search(text):
        key_repr = _truncate(m.group(1), 40)
        return _make_item(
            "KeyError",
            f"Ключ {key_repr} не найден в словаре",
            f"Обращение d[{key_repr}] падает с KeyError, когда такого ключа нет в словаре.",
            "Используйте d.get(ключ, значение_по_умолчанию) или сначала проверяйте if ключ in d.",
        )

    if m := _ATTR_NONETYPE_RE.search(text):
        attr = m.group(1)
        return _make_item(
            "AttributeError",
            f"Попытка вызвать '.{attr}' у None",
            "Значение переменной оказалось равно None. Популярная ловушка: методы вроде list.append() и list.sort() меняют список на месте и возвращают None.",
            "Не присваивайте результат .append()/.sort() в переменную и проверьте наличие return в ваших функциях.",
        )

    if m := _ATTR_TYPE_RE.search(text):
        obj_type, attr = m.group(1), m.group(2)
        return _make_item(
            "AttributeError",
            f"У типа '{obj_type}' нет атрибута '.{attr}'",
            f"Вы пытаетесь обратиться к '.{attr}', но объект имеет тип '{obj_type}', у которого такого метода или поля нет.",
            "Проверьте, что переменная содержит ожидаемый тип (например, не перепутаны str, list и dict).",
        )

    if m := _VALUE_ERROR_RE.search(text):
        detail = m.group(1).lower()
        if "invalid literal for int" in detail or "could not convert string to float" in detail:
            return _make_item(
                "ValueError",
                "Строку не удалось превратить в число",
                "В int() или float() попало текстовое значение, которое не выглядит как корректное число.",
                "Очищайте строку через .strip() и обрабатывайте некорректные значения с помощью try / except ValueError.",
            )
        if "values to unpack" in detail:
            return _make_item(
                "ValueError",
                "Несовпадение числа элементов при распаковке",
                "Количество переменных слева от '=' не совпадает с количеством элементов в кортеже или результате .split().",
                "Проверьте длину последовательности перед распаковкой.",
            )
        return _make_item(
            "ValueError",
            f"Некорректное значение (ValueError){line_suffix}",
            "Тип данных верный, но само значение не проходит проверку (или тест ожидал, что вы выбросите ValueError через raise).",
            "Проверьте условия валидации входных данных и граничные значения.",
        )

    if "RecursionError" in text:
        return _make_item(
            "RecursionError",
            "Бесконечная рекурсия",
            "Функция вызывает сама себя слишком глубоко и исчерпала стек вызовов.",
            "Проверьте базовый случай (условие остановки) и убедитесь, что параметры приближаются к нему.",
        )

    if m := _DID_NOT_RAISE_RE.search(text):
        exc_name = _truncate(m.group(1), 60)
        return _make_item(
            "MissingException",
            "Функция не выбросила ожидаемое исключение",
            f"Тест ожидал, что при некорректных данных ваш код вызовет {exc_name}, но исключение не возникло.",
            "Проверьте ветки валидации входных данных и убедитесь, что вызывается raise с нужным исключением.",
        )

    if "AssertionError" in text or re.search(r"^\s*(?:E\s+)?assert\s+", text, re.MULTILINE):
        if _ASSERT_NONE_RE.search(text):
            extra = (
                " В вашем коде обнаружен print() без return — замените вывод на return."
                if _code_prints_without_return(student_code)
                else ""
            )
            return _make_item(
                "AssertionError",
                "Функция вернула None вместо ожидаемого значения",
                "функция вернула None, возможно вы забыли return или использовали print() вместо return." + extra,
                "Проверьте, что функция заканчивается оператором return и возвращает результат во всех ветках if/else.",
            )

        if m := _ASSERT_EQ_RE.search(text):
            actual = _truncate(m.group(1), 80)
            expected = _truncate(m.group(2), 80)
            return _make_item(
                "AssertionError",
                "Ответ функции не совпал с ожидаемым",
                f"Ваш код вернул {actual}, а тест ожидал получить {expected}.",
                "Пройдитесь по алгоритму на этих входных данных шаг за шагом и проверьте граничные случаи.",
            )

        if _code_prints_without_return(student_code):
            return _make_item(
                "AssertionError",
                "Тест не прошёл (вероятно, забыт return)",
                "функция вернула None, возможно вы забыли return или использовали print() вместо return.",
                "Замените print() внутри функции на return, чтобы тест мог получить вычисленное значение.",
            )

        return _make_item(
            "AssertionError",
            "Проверка assert в тесте не пройдена",
            "Код выполнился без аварийных исключений, но результат работы функции не соответствует требованиям теста.",
            "Сравните условие assert в деталях теста ниже с логикой вашей функции.",
        )

    return None


def explain_pytest_failure(
    tests: list[dict[str, Any]],
    stderr: str,
    stdout: str,
    student_code: str,
    lesson_type: str = "python",
    sql_diff_hint: str | None = None,
) -> list[dict[str, str]]:
    """Translate raw pytest/SQL failure output into up to 3 beginner-friendly Russian hints."""
    results: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def _add(item: dict[str, str] | None) -> None:
        if item is None or len(results) >= _MAX_EXPLANATIONS:
            return
        key = (item["error_type"], item["headline"])
        if key not in seen:
            seen.add(key)
            results.append(item)

    failed_messages = [
        str(t.get("message", ""))
        for t in (tests or [])
        if not t.get("passed", True) and str(t.get("message", "")).strip()
    ]

    if lesson_type == "sql":
        combined_sql = "\n".join([*failed_messages, stderr or "", stdout or ""])
        for item in _explain_sql_text(combined_sql, sql_diff_hint):
            _add(item)
        return results[:_MAX_EXPLANATIONS]

    # Inspect urgent runtime boundaries in stderr/tests first (timeout / sandbox)
    for source in [*failed_messages, stderr or "", stdout or ""]:
        if "Sandbox policy blocked" in source or "Execution timed out" in source:
            _add(_explain_python_chunk(source, student_code))

    # Inspect individual failing test tracebacks
    for msg in failed_messages:
        _add(_explain_python_chunk(msg, student_code))

    # Fallback to stderr / stdout if tests list had no structured explanation
    if not results:
        for source in [stderr or "", stdout or ""]:
            _add(_explain_python_chunk(source, student_code))

    if not results and (failed_messages or (stderr and "PytestDeprecationWarning" not in stderr)):
        _add(
            _make_item(
                "TestFailure",
                "Тест завершился с ошибкой",
                "Во время проверки кода возникла ошибка выполнения.",
                "Откройте детали упавшего теста ниже и проверьте указанную в нём строку кода.",
            )
        )

    return results[:_MAX_EXPLANATIONS]
