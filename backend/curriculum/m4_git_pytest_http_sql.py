"""Module 4: Engineering Essentials — Git DAG & 3-Way Merge, Pytest & Mocks, Basic SQL & HTTP Contracts."""

from __future__ import annotations

MODULE: dict = {
    "id": "m4-git-pytest-http-sql",
    "order": 4,
    "code": "M4",
    "tier": "junior",
    "title": "Инженерная база: Git, Pytest (моки) и основы SQL + HTTP",
    "subtitle": "Ежедневные инструменты Junior-инженера: граф коммитов и конфликты слияния Git, самостоятельное написание тестов и моков, базовый SQL и контракты HTTP.",
    "grade_unlocked": "L2: Junior: CS, DSA & Testing",
    "skills": [
        "Git DAG и 3-Way Merge",
        "Pytest и граничные тесты",
        "unittest.mock изоляция",
        "Базовый SQL SELECT/WHERE",
        "HTTP методы и статус-коды",
    ],
    "ai_setup_required": "none",
    "boss": {
        "id": "boss-m4",
        "title": "Boss M4: Резолвер конфликтов Git 3-Way Merge и HTTP-клиент квот",
        "workspace_dir": "student_workspace/foundations_m4_git_pytest",
        "xp_reward": 300,
        "deliverables": ["merge_and_client.py"],
        "description_markdown": (
            "### Финальный проект M4 — Резолвер конфликтов Git и устойчивый HTTP-клиент квот\n\n"
            "В командной разработке Junior-инженер каждый день решает две практические задачи: "
            "аккуратно вливает ветки в Git без потери чужих правок и пишет тестируемые HTTP-клиенты с моками, "
            "ретраями на `429` и защитой от двойного списания (`Idempotency-Key`).\n\n"
            "#### Что нужно реализовать в `student_workspace/foundations_m4_git_pytest/merge_and_client.py`:\n"
            "1. **Класс `ConflictResolver`**:\n"
            "   - `find_merge_base(commits, head_a, head_b) -> str | None` — находит ближайшего общего предка "
            "двух коммитов в графе `commits: dict[str, list[str]]` по минимуму `(dist_a[c] + dist_b[c], dist_a[c], c)` "
            "(или `None`, если коммит неизвестен или общей истории нет).\n"
            "   - `merge_configs(base_lines, ours_lines, theirs_lines, strategy=\"manual\") -> tuple[list[str], int]` — "
            "выполняет построчный 3-way merge и возвращает `(merged_lines, conflict_count)` со стратегиями "
            "`\"manual\"` (маркеры `<<<<<<< OURS` / `=======` / `>>>>>>> THEIRS`), `\"ours\"` или `\"theirs\"` "
            "(при неверной стратегии — `ValueError`).\n"
            "2. **Класс `QuotaApiClient(transport, token, max_attempts=3)`**:\n"
            "   - Проверяет непустой `token.strip()` и `max_attempts >= 1` (`ValueError`).\n"
            "   - `get_quota(user_id) -> dict` — вызывает `transport.request(\"GET\", f\"/quotas/{user_id}\", headers={\"Authorization\": f\"Bearer {token}\"}, body=None)`. "
            "Повторяет запрос только на `429` (до `max_attempts`), возвращает `resp[\"json\"]` на `200`, "
            "мгновенно выбрасывает `PermissionError` на `401`, `LookupError` на `404` и `RuntimeError` на остальных ошибках.\n"
            "   - `reserve_tokens(user_id, amount, idempotency_key) -> dict` — проверяет `amount > 0` и непустой `idempotency_key` (`ValueError` до вызова сети!), "
            "отправляет `POST /quotas/{user_id}/reserve` с заголовками `Authorization` и `Idempotency-Key`, "
            "повторяет на `429` с тем же ключом идемпотентности и обрабатывает `200/201`, `401` (`PermissionError`), `404` (`LookupError`), `422` (`ValueError`)."
        ),
        "notebook_blueprint": (
            "Нарисуй 2 блока архитектуры Boss M4:\n"
            "1) Git 3-Way Merge: [head_a, head_b] --(BFS find_merge_base)--> [base] --(merge_configs: manual | ours | theirs)--> (lines, conflicts)\n"
            "2) QuotaApiClient -> Mock Transport: 429 -> retry с тем же Idempotency-Key; 401/404/422 -> fail-fast без повторов."
        ),
        "test_code": """from unittest.mock import Mock
import pytest

from merge_and_client import ConflictResolver, QuotaApiClient


def test_conflict_resolver_merge_base_and_strategies():
    resolver = ConflictResolver()
    dag = {
        "c1": [],
        "c2": ["c1"],
        "a1": ["c2"],
        "a2": ["a1"],
        "b1": ["c2"],
    }
    assert resolver.find_merge_base(dag, "a2", "b1") == "c2"
    assert resolver.find_merge_base(dag, "c2", "a2") == "c2"
    assert resolver.find_merge_base(dag, "a2", "missing") is None

    base = ["host=0.0.0.0", "workers=2", "timeout=10"]
    ours = ["host=0.0.0.0", "workers=4", "timeout=20"]
    theirs = ["host=127.0.0.1", "workers=2", "timeout=60"]

    manual_lines, conflicts = resolver.merge_configs(base, ours, theirs, strategy="manual")
    assert conflicts == 1
    assert manual_lines == [
        "host=127.0.0.1",
        "workers=4",
        "<<<<<<< OURS",
        "timeout=20",
        "=======",
        "timeout=60",
        ">>>>>>> THEIRS",
    ]

    ours_lines, c_ours = resolver.merge_configs(base, ours, theirs, strategy="ours")
    assert c_ours == 1
    assert ours_lines == ["host=127.0.0.1", "workers=4", "timeout=20"]

    theirs_lines, c_theirs = resolver.merge_configs(base, ours, theirs, strategy="theirs")
    assert c_theirs == 1
    assert theirs_lines == ["host=127.0.0.1", "workers=4", "timeout=60"]

    with pytest.raises(ValueError):
        resolver.merge_configs(base, ours, theirs, strategy="invalid")


def test_quota_client_get_retries_429_and_fails_fast_on_404_401():
    transport = Mock()
    transport.request.side_effect = [
        {"status": 429, "json": {"error": "rate_limited"}},
        {"status": 200, "json": {"user_id": "u-7", "remaining": 1500}},
    ]
    client = QuotaApiClient(transport, token="  tok-secret  ", max_attempts=3)
    res = client.get_quota("u-7")
    assert res == {"user_id": "u-7", "remaining": 1500}
    assert transport.request.call_count == 2
    transport.request.assert_called_with(
        "GET",
        "/quotas/u-7",
        headers={"Authorization": "Bearer tok-secret"},
        body=None,
    )

    not_found_transport = Mock()
    not_found_transport.request.return_value = {"status": 404, "json": {}}
    client_404 = QuotaApiClient(not_found_transport, token="tok")
    with pytest.raises(LookupError):
        client_404.get_quota("ghost")
    assert not_found_transport.request.call_count == 1

    unauth_transport = Mock()
    unauth_transport.request.return_value = {"status": 401, "json": {}}
    client_401 = QuotaApiClient(unauth_transport, token="bad")
    with pytest.raises(PermissionError):
        client_401.get_quota("u-7")
    assert unauth_transport.request.call_count == 1


def test_quota_client_reserve_tokens_idempotency_and_validation():
    transport = Mock()
    transport.request.side_effect = [
        {"status": 429, "json": {"error": "busy"}},
        {"status": 201, "json": {"reservation_id": "r-99", "reserved": 500}},
    ]
    client = QuotaApiClient(transport, token="tok-123", max_attempts=3)

    with pytest.raises(ValueError):
        client.reserve_tokens("u-1", 0, "idem-1")
    with pytest.raises(ValueError):
        client.reserve_tokens("u-1", 100, "   ")
    assert transport.request.call_count == 0

    booked = client.reserve_tokens("u-1", 500, "  idem-abc ")
    assert booked == {"reservation_id": "r-99", "reserved": 500}
    assert transport.request.call_count == 2
    transport.request.assert_called_with(
        "POST",
        "/quotas/u-1/reserve",
        headers={
            "Authorization": "Bearer tok-123",
            "Idempotency-Key": "idem-abc",
        },
        body={"amount": 500},
    )
""",
    },
    "lessons": [
        {
            "id": "m4-l1-git-dag-three-way-merge",
            "order": 1,
            "title": "Как работает Git под капотом: граф коммитов (DAG) и 3-Way Merge",
            "lesson_type": "python",
            "xp": 110,
            "estimated_minutes": 18,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Почему Git — это не «список файлов», а ориентированный граф без циклов (DAG)\n\n"
                "Каждый коммит в Git хранит снимок дерева файлов и **ссылки на родительские коммиты** (`parents`):\n"
                "- Первый коммит репозитория не имеет родителей: `\"c1\": []`.\n"
                "- Обычный коммит ссылается на одного родителя: `\"c2\": [\"c1\"]`.\n"
                "- Merge-коммит объединяет две ветки и ссылается на двух родителей: `\"m1\": [\"a2\", \"b1\"]`.\n"
                "Ветка (`main`, `feature/auth`) — это просто лёгкий указатель на хэш последнего коммита (`HEAD`).\n\n"
                "#### Как `git merge` понимает, кто что поменял? (3-Way Merge)\n"
                "Если просто сравнить два файла из веток `OURS` и `THEIRS` (2-way diff) и увидеть, что в `OURS` есть строка `timeout=30`, "
                "а в `THEIRS` её нет — **невозможно понять**: это `OURS` добавил строку или `THEIRS` её удалил?\n\n"
                "Поэтому Git делает **3-Way Merge**:\n"
                "1. Ищет в графе предков ближайшего общего предка **`BASE` (`merge-base`)** с помощью BFS от `head_a` и `head_b`.\n"
                "2. Сравнивает каждую позицию сразу в трёх версиях (`base`, `ours`, `theirs`):\n"
                "   - `ours == theirs` → обе ветки согласны (ничего не меняли или сделали **одинаковую** правку) → берём `ours` без конфликта.\n"
                "   - `ours == base` и `theirs != base` → меняла только чужая ветка → берём `theirs`.\n"
                "   - `theirs == base` и `ours != base` → меняла только наша ветка → берём `ours`.\n"
                "   - `ours != base`, `theirs != base` и `ours != theirs` → **конфликт слияния!** Git вставляет маркеры `<<<<<<< OURS`, `=======`, `>>>>>>> THEIRS`."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: построчное 3-стороннее слияние конфига\n\n"
                "**Общий предок `base`** (`merge-base = \"c2\"`):\n"
                "`[\"port=8000\", \"workers=2\", \"debug=false\"]`\n\n"
                "- Ветка **`ours`** поменяла `workers` и `debug`: `[\"port=8000\", \"workers=4\", \"debug=true\"]`\n"
                "- Ветка **`theirs`** поменяла `port` и `debug`: `[\"port=9000\", \"workers=2\", \"debug=staging\"]`\n\n"
                "**Трассировка по строкам:**\n"
                "1. Индекс `0`: `base=\"port=8000\"`, `ours=\"port=8000\"`, `theirs=\"port=9000\"` → `ours == base`, поменял только `theirs` → берём `\"port=9000\"`.\n"
                "2. Индекс `1`: `base=\"workers=2\"`, `ours=\"workers=4\"`, `theirs=\"workers=2\"` → `theirs == base`, поменял только `ours` → берём `\"workers=4\"`.\n"
                "3. Индекс `2`: `base=\"debug=false\"`, `ours=\"debug=true\"`, `theirs=\"debug=staging\"` → обе ветки изменили строку по-разному → **конфликт**:\n"
                "```text\n"
                "<<<<<<< OURS\n"
                "debug=true\n"
                "=======\n"
                "debug=staging\n"
                ">>>>>>> THEIRS\n"
                "```\n"
                "Функция возвращает `(merged_lines, True)`."
            ),
            "official_docs": {
                "title": "Git Official Documentation — git-merge-base & 3-Way Merge",
                "url": "https://git-scm.com/docs/git-merge-base",
                "signature": "git merge-base <commit-a> <commit-b>",
                "ru_explanation": (
                    "`git merge-base` находит лучшего общего предка двух коммитов в графе истории для выполнения трёхстороннего слияния."
                ),
            },
            "notebook_prompt": {
                "note_number": "M4-01",
                "title": "Таблица истинности 3-Way Merge (Base vs Ours vs Theirs)",
                "what_to_draw": (
                    "Нарисуй разветвление коммитов `c1 <- c2 <- a1` и `c2 <- b1` (стрелки к родителям!), обведи `c2` как `merge-base` "
                    "и выпиши 4 правила сравнения `(B, O, T)`."
                ),
                "why_it_matters": (
                    "Понимание того, что стрелки в Git направлены ОТ потомка К родителю и что конфликты зависят от `merge-base`, спасает при `git merge`, `git rebase` и `cherry-pick`."
                ),
            },
            "interview_trap": {
                "question": "Будет ли конфликт в Git при `git merge`, если две ветки независимо изменили одну и ту же строку на абсолютно одинаковый текст?",
                "ideal_answer": (
                    "Нет! В 3-way merge при условии `ours == theirs` обе ветки пришли к одинаковому результату, "
                    "поэтому Git автоматически принимает эту строку без маркеров конфликта."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две функции в `solution.py`:\n\n"
                "1. **`find_merge_base(commits: dict[str, list[str]], head_a: str, head_b: str) -> str | None`**:\n"
                "   - Если `head_a` или `head_b` нет в ключах `commits` — верни `None`.\n"
                "   - С помощью BFS найди расстояния `dist_a: dict[str, int]` от `head_a` до всех его предков (включая `dist_a[head_a] = 0`) "
                "и аналогично `dist_b` от `head_b`.\n"
                "   - Если общих предков нет — верни `None`.\n"
                "   - Иначе верни общего предка `c` с минимальным значением кортежа `(dist_a[c] + dist_b[c], dist_a[c], c)`.\n\n"
                "2. **`merge_lines(base: list[str], ours: list[str], theirs: list[str]) -> tuple[list[str], bool]`**:\n"
                "   - Выполни построчный 3-way merge от `0` до `max(len(base), len(ours), len(theirs)) - 1` (если индекс выходит за длину списка, считай значение `None`).\n"
                "   - Если конфликта на позиции нет — добавь итоговую строку (если она не `None`).\n"
                "   - Если обе ветки изменили позицию по-разному (`o != b`, `t != b`, `o != t`) — отметь `has_conflict = True` и добавь блок:\n"
                "     `\"<<<<<<< OURS\"`, строку `o` (если не `None`), `\"=======\"`, строку `t` (если не `None`), `\">>>>>>> THEIRS\"`.\n"
                "   - Верни `(merged, has_conflict)`."
            ),
            "starter_code": '''from collections import deque


def find_merge_base(
    commits: dict[str, list[str]],
    head_a: str,
    head_b: str,
) -> str | None:
    # Шаг 1: если head_a not in commits или head_b not in commits — верни None
    # Шаг 2: напиши вспомогательный BFS ancestors_dist(start) -> dict[str, int] по родителям commits.get(curr, [])
    # Шаг 3: найди общие коммиты в dist_a и dist_b; если пусто — верни None
    # Шаг 4: верни min(common, key=lambda c: (dist_a[c] + dist_b[c], dist_a[c], c))
    pass


def merge_lines(
    base: list[str],
    ours: list[str],
    theirs: list[str],
) -> tuple[list[str], bool]:
    # shortcut: line-aligned 3-way merge for deterministic offline sandbox, upgrade to Myers diff for full git merge
    # Шаг 1: создай merged: list[str] = [], has_conflict = False и вычисли max_len из длин трёх списков
    # Шаг 2: на каждом индексе i получи b, o, t (или None, если i >= len(...))
    # Шаг 3: проверь случаи o == t, o == b, t == b; иначе установи has_conflict = True и запиши маркеры конфликта
    # Шаг 4: верни (merged, has_conflict)
    pass
''',
            "reference_solution": '''from collections import deque


def find_merge_base(
    commits: dict[str, list[str]],
    head_a: str,
    head_b: str,
) -> str | None:
    if head_a not in commits or head_b not in commits:
        return None

    def _bfs_distances(start: str) -> dict[str, int]:
        dist: dict[str, int] = {start: 0}
        queue: deque[str] = deque([start])
        while queue:
            curr = queue.popleft()
            for parent in commits.get(curr, []):
                if parent not in dist:
                    dist[parent] = dist[curr] + 1
                    queue.append(parent)
        return dist

    dist_a = _bfs_distances(head_a)
    dist_b = _bfs_distances(head_b)
    common = [c for c in dist_a if c in dist_b]
    if not common:
        return None
    return min(common, key=lambda c: (dist_a[c] + dist_b[c], dist_a[c], c))


def merge_lines(
    base: list[str],
    ours: list[str],
    theirs: list[str],
) -> tuple[list[str], bool]:
    # shortcut: line-aligned 3-way merge for deterministic offline sandbox, upgrade to Myers diff for full git merge
    merged: list[str] = []
    has_conflict = False
    max_len = max(len(base), len(ours), len(theirs))

    for idx in range(max_len):
        b = base[idx] if idx < len(base) else None
        o = ours[idx] if idx < len(ours) else None
        t = theirs[idx] if idx < len(theirs) else None

        if o == t:
            if o is not None:
                merged.append(o)
        elif o == b:
            if t is not None:
                merged.append(t)
        elif t == b:
            if o is not None:
                merged.append(o)
        else:
            has_conflict = True
            merged.append("<<<<<<< OURS")
            if o is not None:
                merged.append(o)
            merged.append("=======")
            if t is not None:
                merged.append(t)
            merged.append(">>>>>>> THEIRS")

    return (merged, has_conflict)
''',
            "test_code": '''from solution import find_merge_base, merge_lines


def test_find_merge_base_branching_and_fast_forward():
    commits = {
        "root": [],
        "c1": ["root"],
        "c2": ["c1"],
        "feat_1": ["c2"],
        "feat_2": ["feat_1"],
        "hotfix": ["c2"],
        "orphan": [],
    }
    assert find_merge_base(commits, "feat_2", "hotfix") == "c2"
    assert find_merge_base(commits, "c1", "feat_2") == "c1"
    assert find_merge_base(commits, "feat_1", "feat_1") == "feat_1"
    assert find_merge_base(commits, "feat_2", "orphan") is None
    assert find_merge_base(commits, "unknown", "c1") is None


def test_merge_lines_clean_and_identical_edits():
    base = ["line1", "line2", "line3"]
    ours = ["line1_ours", "same_edit", "line3"]
    theirs = ["line1", "same_edit", "line3_theirs"]
    merged, conflict = merge_lines(base, ours, theirs)
    assert conflict is False
    assert merged == ["line1_ours", "same_edit", "line3_theirs"]


def test_merge_lines_emits_conflict_markers():
    base = ["a=1", "b=2"]
    ours = ["a=1", "b=10"]
    theirs = ["a=1", "b=20"]
    merged, conflict = merge_lines(base, ours, theirs)
    assert conflict is True
    assert merged == [
        "a=1",
        "<<<<<<< OURS",
        "b=10",
        "=======",
        "b=20",
        ">>>>>>> THEIRS",
    ]
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Сам коммит тоже является своим предком на расстоянии 0",
                    "content": "В BFS начинай со словаря `dist = {start: 0}`. Тогда для fast-forward случая (`c1` и потомок `feat_2`) `c1` попадёт и в `dist_a`, и в `dist_b`, и станет `merge-base`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Проверяй o == t первым делом в merge_lines",
                    "content": "Если проверить `if o == t:` самым первым условием, ты сразу закроешь и неизменённые строки (`b == o == t`), и одинаковые правки в обеих ветках.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Точный формат маркеров конфликта",
                    "content": "При конфликте добавляй строго 5 элементов (если `o` и `t` не `None`): `'<<<<<<< OURS'`, `o`, `'======='`, `t`, `'>>>>>>> THEIRS'` (ровно 7 символов `<`, `=`, `>`).",
                },
            ],
        },
        {
            "id": "m4-l2-pytest-assertions-boundary",
            "order": 2,
            "title": "Pytest и граничные значения: пишем тесты, которые ловят скрытые баги",
            "lesson_type": "python",
            "xp": 110,
            "estimated_minutes": 16,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Почему одного теста «на счастливый путь» (`happy path`) никогда не хватает\n\n"
                "Новички часто пишут один тест `assert calc_discount(100, 10, False) == 90.0`, видят зелёную галочку "
                "и катят баг в продакшн: функция ломается на промокоде `50%`, разрешает отрицательную цену `-100` "
                "или даёт скидку `60%` вместо потолка `50%`!\n\n"
                "Инженер тестирует по методике **Boundary Value Analysis (анализ граничных значений)**:\n"
                "1. **Точно на границах допустимого диапазона:** если промокод разрешён в `[0, 50]`, обязательно проверяем "
                "`0`, `50`, а также `price = 0.0` (ловит ошибку `< 50` вместо `<= 50`!).\n"
                "2. **На шаг за границей (негативные тесты на `ValueError`):** проверяем `-1` и `51` для промокода и `-0.01` для цены. "
                "В `pytest` для этого используется `with pytest.raises(ValueError):`, а в чистом верификаторе — `try / except ValueError`.\n"
                "3. **Бизнес-инварианты и округление копеек:** проверяем потолок суммарной скидки (`VIP +10%`, но не выше `50%` суммарно) "
                "и дробные цены вроде `19.99` с округлением до 2 знаков (`round(..., 2)`).\n\n"
                "В этом уроке **ты сам выступаешь автором тест-сьюта**: твоя функция `verify_discount_impl(fn)` "
                "должна пропустить эталонную реализацию (`True`) и поймать **все 4 забагованных мутанта** (`False`)!"
            ),
            "worked_example_markdown": (
                "### Разобранный пример: как проверить, что функция выбрасывает `ValueError`\n\n"
                "Допустим, спецификация функции `parse_age(age: int) -> int` требует `0 <= age <= 130`, иначе `ValueError`.\n\n"
                "```python\n"
                "def _assert_raises_value_error(fn, *args) -> bool:\n"
                "    try:\n"
                "        fn(*args)\n"
                "    except ValueError:\n"
                "        return True   # Отлично: невалидный вход отклонён с ValueError!\n"
                "    except Exception:\n"
                "        return False  # Выброшено чужое исключение (например, TypeError/ZeroDivisionError)\n"
                "    return False      # БАГ: функция молча вернула ответ без ValueError!\n"
                "```\n\n"
                "**Трассировка:**\n"
                "- Если мутант забыл `if age < 0: raise ValueError`, вызов `fn(-5)` не попадёт в `except ValueError`, "
                "дойдёт до последней строки и вернёт `False` — мутант пойман!\n"
                "- Если мутант написал `if age <= 0: raise ValueError` (ошибка на границе `0`), вызов `fn(0)` выбросит `ValueError` "
                "на позитивной проверке и тест-верификатор тоже вернёт `False`."
            ),
            "official_docs": {
                "title": "Pytest Documentation — Assertions about expected exceptions",
                "url": "https://docs.pytest.org/en/stable/how-to/assert.html#assertions-about-expected-exceptions",
                "signature": "assert actual == expected | with pytest.raises(ValueError): ...",
                "ru_explanation": (
                    "Pytest перезаписывает стандартный оператор `assert` для подробного вывода расхождений, а `pytest.raises(Exc)` проверяет обязательный выброс исключения на невалидных входах."
                ),
            },
            "notebook_prompt": {
                "note_number": "M4-02",
                "title": "Линейка граничных значений (BVA) для диапазона [0..50]",
                "what_to_draw": (
                    "Нарисуй числовую ось промокода с 5 точками проверки: `-1 (ValueError)` | `0 (OK)` ... `50 (OK)` | `51 (ValueError)` "
                    "и отдельно пересечение `45% + VIP 10% -> cap 50%`."
                ),
                "why_it_matters": (
                    "Ошибки off-by-one (`<` вместо `<=`) живут именно на стыках интервалов и никогда не ловятся случайными числами из середины диапазона."
                ),
            },
            "interview_trap": {
                "question": "Что такое мутационное тестирование (Mutation Testing) и почему 100% line coverage не гарантирует хороших тестов?",
                "ideal_answer": (
                    "Строковое покрытие (line coverage) проверяет лишь то, что строка кода *выполнилась*, но не проверяет строгость `assert`. "
                    "Мутационное тестирование вносит в код мелкие баги-мутанты (меняет `<=` на `<`, убирает `min(50, ...)`): "
                    "если тесты при этом остаются зелёными, значит тестовый набор слабый и мутант «выжил»."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Дана строгая спецификация функции расчёта цены со скидкой `fn(price: float, promo_percent: int, is_vip: bool) -> float`:\n"
                "1. Если `price < 0` — обязана выбросить `ValueError` (`price == 0.0` допустимо и даёт `0.0`).\n"
                "2. Если `promo_percent < 0` или `promo_percent > 50` — обязана выбросить `ValueError` (`0` и `50` допустимы!).\n"
                "3. Итоговый процент скидки равен `min(50, promo_percent + (10 if is_vip else 0))` (VIP добавляет `10%`, но потолок скидки — **`50%`**).\n"
                "4. Итоговая цена равна `round(price * (100 - effective_pct) / 100.0, 2)`.\n\n"
                "Реализуй в `solution.py` функцию-верификатор **`verify_discount_impl(fn) -> bool`**, которая:\n"
                "- прогоняет набор позитивных, граничных и негативных проверок на переданной функции `fn`;\n"
                "- возвращает `True` **только** если `fn` полностью соблюдает все 4 пункта спецификации;\n"
                "- возвращает `False` (не падая сама с необработанным исключением!), если `fn` нарушает хотя бы одно правило."
            ),
            "starter_code": '''from collections.abc import Callable


def verify_discount_impl(fn: Callable[[float, int, bool], float]) -> bool:
    # Шаг 1: оберни позитивные и граничные assert-проверки в try/except Exception -> return False:
    #        - обычный расчёт и дробное округление до 2 знаков (например, 19.99 с 15% -> 16.99)
    #        - границы price == 0.0, promo_percent == 0 и promo_percent == 50
    #        - VIP-бонус без потолка (20% + VIP -> 30%) и VIP-потолок 50% (45% + VIP -> ровно 50%, а не 55%!)
    # Шаг 2: проверь, что на невалидных входах (price < 0, promo_percent < 0, promo_percent > 50)
    #        вызов fn(...) ОБЯЗАТЕЛЬНО выбрасывает именно ValueError (иначе верни False)
    # Шаг 3: если все проверки пройдены — верни True
    pass
''',
            "reference_solution": '''from collections.abc import Callable


def _must_raise_value_error(fn: Callable[[float, int, bool], float], price: float, promo: int, vip: bool) -> bool:
    try:
        fn(price, promo, vip)
    except ValueError:
        return True
    except Exception:
        return False
    return False


def verify_discount_impl(fn: Callable[[float, int, bool], float]) -> bool:
    try:
        # Обычные и дробные случаи (проверка float-деления и round(..., 2))
        assert fn(100.0, 10, False) == 90.0
        assert fn(19.99, 15, False) == 16.99

        # Точные границы допустимых значений: price=0, promo=0, promo=50
        assert fn(0.0, 25, True) == 0.0
        assert fn(120.0, 0, False) == 120.0
        assert fn(200.0, 50, False) == 100.0

        # Логика VIP +10% и потолок суммарной скидки 50%
        assert fn(100.0, 20, True) == 70.0
        assert fn(100.0, 45, True) == 50.0
        assert fn(100.0, 50, True) == 50.0
    except Exception:
        return False

    # Негативные граничные случаи: обязаны выбрасывать ValueError
    invalid_cases = [
        (-0.01, 10, False),
        (-50.0, 0, True),
        (100.0, -1, False),
        (100.0, 51, False),
    ]
    for price, promo, vip in invalid_cases:
        if not _must_raise_value_error(fn, price, promo, vip):
            return False

    return True
''',
            "test_code": '''from solution import verify_discount_impl


def _valid_discount(price: float, promo_percent: int, is_vip: bool) -> float:
    if price < 0 or promo_percent < 0 or promo_percent > 50:
        raise ValueError("Invalid discount parameters")
    eff = min(50, promo_percent + (10 if is_vip else 0))
    return round(price * (100 - eff) / 100.0, 2)


def _buggy_off_by_one_boundary(price: float, promo_percent: int, is_vip: bool) -> float:
    # Баг 1: строгое <= 0 / >= 50 отвергает валидные границы price=0 или promo=50
    if price <= 0 or promo_percent < 0 or promo_percent >= 50:
        raise ValueError("Off by one")
    eff = min(50, promo_percent + (10 if is_vip else 0))
    return round(price * (100 - eff) / 100.0, 2)


def _buggy_missing_validation(price: float, promo_percent: int, is_vip: bool) -> float:
    # Баг 2: забыта валидация отрицательной цены и promo_percent > 50
    eff = min(50, promo_percent + (10 if is_vip else 0))
    return round(price * (100 - eff) / 100.0, 2)


def _buggy_no_vip_cap(price: float, promo_percent: int, is_vip: bool) -> float:
    # Баг 3: VIP пробивает потолок скидки 50% (45% + 10% = 55%)
    if price < 0 or promo_percent < 0 or promo_percent > 50:
        raise ValueError("Invalid")
    eff = promo_percent + (10 if is_vip else 0)
    return round(price * (100 - eff) / 100.0, 2)


def _buggy_unrounded_integer_math(price: float, promo_percent: int, is_vip: bool) -> float:
    # Баг 4: целочисленное деление // режет копейки на дробных ценах вроде 19.99
    if price < 0 or promo_percent < 0 or promo_percent > 50:
        raise ValueError("Invalid")
    eff = min(50, promo_percent + (10 if is_vip else 0))
    return float(int(price * (100 - eff)) // 100)


def test_verify_discount_accepts_valid_implementation():
    assert verify_discount_impl(_valid_discount) is True


def test_verify_discount_catches_all_four_buggy_mutants():
    assert verify_discount_impl(_buggy_off_by_one_boundary) is False
    assert verify_discount_impl(_buggy_missing_validation) is False
    assert verify_discount_impl(_buggy_no_vip_cap) is False
    assert verify_discount_impl(_buggy_unrounded_integer_math) is False
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Перехватывай исключения внутри verify_discount_impl",
                    "content": "Забагованная функция может выбросить `ValueError` на валидном `promo_percent = 50`! Обязательно оберни блок `assert`-проверок в `try: ... except Exception: return False`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Все 4 ловушки, которые нужно проверить",
                    "content": "Проверь: 1) `fn(200.0, 50, False) == 100.0` и `fn(0.0, 10, False) == 0.0`; 2) `fn(100.0, 45, True) == 50.0` (потолок 50%); 3) `fn(19.99, 15, False) == 16.99` (дробное округление); 4) `ValueError` на `price = -1`, `promo = -1`, `promo = 51`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Хелпер проверки ValueError",
                    "content": "Напиши цикл по невалидным входам `[(-1.0, 10, False), (100.0, -1, False), (100.0, 51, False)]`: если вызов `fn(*case)` НЕ попал в `except ValueError:`, сразу возвращай `False`.",
                },
            ],
        },
        {
            "id": "m4-l3-mocking-http-dependencies",
            "order": 3,
            "title": "Изоляция внешних сервисов: Dependency Injection и unittest.mock",
            "lesson_type": "python",
            "xp": 120,
            "estimated_minutes": 18,
            "difficulty": "intermediate",
            "theory_markdown": (
                "### Почему unit-тесты НЕ должны ходить в живую сеть\n\n"
                "Если тест платёжного или LLM-клиента делает реальный HTTP-запрос во внешний API:\n"
                "1. В CI/CD без интернета или при моргании сети тесты становятся **flaky** (падают случайно).\n"
                "2. Невозможно по заказу заставить чужой сервер вернуть два раза подряд `429 Too Many Requests`, а на третий — `200 OK`.\n"
                "3. Каждый прогон тестов тратит реальные деньги и квоты API.\n\n"
                "#### Два столпа тестируемого кода: DI + `unittest.mock.Mock`\n"
                "- **Dependency Injection (внедрение зависимости):** функция `fetch_user_quota_with_retry(transport, user_id)` "
                "не создаёт HTTP-клиент зашитым внутри себя, а принимает объект `transport` аргументом.\n"
                "- **`unittest.mock.Mock`:** стандартный имитатор из Python stdlib:\n"
                "  - `transport.get.return_value = {\"status\": 200, ...}` — всегда возвращает один ответ;\n"
                "  - `transport.get.side_effect = [resp_1, resp_2, resp_3]` — возвращает цепочку разных ответов на последовательные вызовы!\n"
                "  - `transport.get.call_count` и `transport.get.assert_called_with(...)` — проверяют, **сколько раз** и **с каким URL** наш код реально дёргал сеть (например, что на `404 Not Found` клиент НЕ делал бесполезных ретраев!)."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: `Mock(side_effect=...)` для проверки ретрая\n\n"
                "```python\n"
                "from unittest.mock import Mock\n\n"
                "transport = Mock()\n"
                "transport.get.side_effect = [\n"
                "    {\"status\": 429, \"json\": {\"error\": \"rate_limited\"}},\n"
                "    {\"status\": 200, \"json\": {\"remaining_tokens\": 4000}},\n"
                "]\n\n"
                "# 1-й вызов transport.get('/api/v1/quotas/u1') -> вернёт 429\n"
                "# 2-й вызов transport.get('/api/v1/quotas/u1') -> вернёт 200 (4000)\n"
                "quota = fetch_user_quota_with_retry(transport, \"u1\")\n"
                "assert quota == 4000\n"
                "assert transport.get.call_count == 2\n"
                "```\n\n"
                "**Ключевое инженерное правило ретраев:**\n"
                "- Временная перегрузка (`429 Too Many Requests`) → **повторяем** до `max_attempts` раз.\n"
                "- Клиентская ошибка «ресурс не существует» (`404 Not Found`) → **НЕ повторяем** (`call_count == 1`), сразу выбрасываем `LookupError`!"
            ),
            "official_docs": {
                "title": "Python Docs — unittest.mock (Mock & side_effect)",
                "url": "https://docs.python.org/3/library/unittest.mock.html#unittest.mock.Mock",
                "signature": "Mock(return_value=..., side_effect=[...]) | mock.call_count | mock.assert_called_with(*args)",
                "ru_explanation": (
                    "`Mock` записывает все входящие вызовы (`call_count`, `call_args_list`), а атрибут `side_effect` со списком позволяет детерминированно воспроизводить временные сетевые сбои."
                ),
            },
            "notebook_prompt": {
                "note_number": "M4-03",
                "title": "Матрица ретраев: 429 Retry vs 404 Fail-Fast",
                "what_to_draw": (
                    "Нарисуй схему `Client -> Mock Transport (side_effect=[429, 429, 200])` и раздели коды на 2 колонки: "
                    "`Retryable (429)` vs `Non-Retryable (404 -> LookupError за 1 вызов)`."
                ),
                "why_it_matters": (
                    "Бесконечные ретраи на невосстановимых `4xx` ошибках (`400`, `401`, `404`) устраивают retry-шторм (DDoS) на собственный бэкенд."
                ),
            },
            "interview_trap": {
                "question": "Что произойдёт в `unittest.mock.Mock`, если в `side_effect` передать список из 2 ответов, а тестируемый код вызовет мок в 3-й раз (или если элемент списка — экземпляр `Exception`)?",
                "ideal_answer": (
                    "Если список ответов в `side_effect` закончился, 3-й вызов выбросит `StopIteration`. "
                    "А если элементом списка является класс или объект исключения (например, `TimeoutError('boom')`), "
                    "`Mock` автоматически выбросит (`raise`) это исключение вместо его возврата!"
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй две функции в `solution.py` без реальных сетевых запросов:\n\n"
                "1. **`fetch_user_quota_with_retry(transport, user_id: str, max_attempts: int = 3) -> int`**:\n"
                "   - Если `max_attempts < 1` — выброси `ValueError`.\n"
                "   - Запрашивай `transport.get(f\"/api/v1/quotas/{user_id}\")` (возвращает словарь `{\"status\": int, \"json\": dict}`).\n"
                "   - При `status == 200` верни `int(resp[\"json\"][\"remaining_tokens\"])`.\n"
                "   - При `status == 429` повторяй попытку, но не более `max_attempts` вызовов суммарно; если все попытки вернули `429`, выброси `RuntimeError(\"Rate limit exceeded\")`.\n"
                "   - При `status == 404` **немедленно без повторов** выброси `LookupError(f\"User {user_id} not found\")`.\n"
                "   - При любом другом статусе **немедленно без повторов** выброси `RuntimeError(f\"HTTP {status}\")`.\n\n"
                "2. **`build_rate_limit_recovery_mock(final_tokens: int) -> Mock`**:\n"
                "   - Создай и верни объект `transport = Mock()`, у которого метод `transport.get` настроен через `side_effect` так, "
                "чтобы первые **два** вызова возвращали `{\"status\": 429, \"json\": {\"error\": \"rate_limited\"}}`, "
                "а **третий** вызов возвращал `{\"status\": 200, \"json\": {\"remaining_tokens\": final_tokens}}`."
            ),
            "starter_code": '''from typing import Any
from unittest.mock import Mock


def fetch_user_quota_with_retry(
    transport: Any,
    user_id: str,
    max_attempts: int = 3,
) -> int:
    # Шаг 1: если max_attempts < 1 — выброси ValueError
    # Шаг 2: в цикле range(max_attempts) вызывай transport.get(f"/api/v1/quotas/{user_id}")
    # Шаг 3: обработай 200 (return int(...)), 429 (следующая попытка), 404 (raise LookupError без ретрая) и прочие коды (raise RuntimeError)
    # Шаг 4: если цикл исчерпан на 429 — выброси RuntimeError
    pass


def build_rate_limit_recovery_mock(final_tokens: int) -> Mock:
    # Шаг 1: создай transport = Mock()
    # Шаг 2: настрой transport.get.side_effect из двух ответов 429 и третьего ответа 200 с remaining_tokens=final_tokens
    # Шаг 3: верни transport
    pass
''',
            "reference_solution": '''from typing import Any
from unittest.mock import Mock


def fetch_user_quota_with_retry(
    transport: Any,
    user_id: str,
    max_attempts: int = 3,
) -> int:
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")

    url = f"/api/v1/quotas/{user_id}"
    for _ in range(max_attempts):
        resp = transport.get(url)
        status = resp["status"]
        if status == 200:
            return int(resp["json"]["remaining_tokens"])
        if status == 404:
            raise LookupError(f"User {user_id} not found")
        if status != 429:
            raise RuntimeError(f"HTTP {status}")

    raise RuntimeError("Rate limit exceeded")


def build_rate_limit_recovery_mock(final_tokens: int) -> Mock:
    transport = Mock()
    transport.get.side_effect = [
        {"status": 429, "json": {"error": "rate_limited"}},
        {"status": 429, "json": {"error": "rate_limited"}},
        {"status": 200, "json": {"remaining_tokens": final_tokens}},
    ]
    return transport
''',
            "test_code": '''from unittest.mock import Mock
import pytest

from solution import build_rate_limit_recovery_mock, fetch_user_quota_with_retry


def test_recovery_after_two_429_responses():
    transport = build_rate_limit_recovery_mock(8500)
    assert isinstance(transport, Mock)
    result = fetch_user_quota_with_retry(transport, "user-42", max_attempts=3)
    assert result == 8500
    assert transport.get.call_count == 3
    transport.get.assert_called_with("/api/v1/quotas/user-42")


def test_exhausted_429_raises_runtime_error():
    transport = build_rate_limit_recovery_mock(8500)
    with pytest.raises(RuntimeError):
        fetch_user_quota_with_retry(transport, "user-42", max_attempts=2)
    assert transport.get.call_count == 2


def test_404_and_500_do_not_retry():
    t404 = Mock()
    t404.get.return_value = {"status": 404, "json": {"error": "missing"}}
    with pytest.raises(LookupError):
        fetch_user_quota_with_retry(t404, "ghost", max_attempts=3)
    assert t404.get.call_count == 1

    t500 = Mock()
    t500.get.return_value = {"status": 500, "json": {"error": "crash"}}
    with pytest.raises(RuntimeError):
        fetch_user_quota_with_retry(t500, "u1", max_attempts=3)
    assert t500.get.call_count == 1

    with pytest.raises(ValueError):
        fetch_user_quota_with_retry(t500, "u1", max_attempts=0)
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Не делай ретрай на 404 и 500",
                    "content": "Внутри цикла `for _ in range(max_attempts):` оставайся в цикле ТОЛЬКО при `status == 429`. При `404` сразу делай `raise LookupError(...)`, а при других кодах `!= 200` — `raise RuntimeError(...)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Как устроен side_effect на методе transport.get",
                    "content": "Присваивай список словарей именно `transport.get.side_effect = [...]` (методу `.get`, а не самому `transport.side_effect`!).",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Скелет build_rate_limit_recovery_mock",
                    "content": "`transport = Mock()`, затем `transport.get.side_effect = [{'status': 429, 'json': {'error': 'rate_limited'}}, {'status': 429, 'json': {'error': 'rate_limited'}}, {'status': 200, 'json': {'remaining_tokens': final_tokens}}]`, `return transport`.",
                },
            ],
        },
        {
            "id": "m4-l4-sql-basics-select-where",
            "order": 4,
            "title": "Знакомство с SQL: SELECT, WHERE, AND, ORDER BY и LIMIT",
            "lesson_type": "sql",
            "xp": 100,
            "estimated_minutes": 14,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Первая встреча с SQL: ты описываешь *что* нужно получить, а не *как* крутить цикл\n\n"
                "В реляционной базе данных (PostgreSQL, SQLite) данные хранятся в **таблицах** со строгими колонками, "
                "где каждая строка — отдельная запись (например, задача в трекере `tasks`). "
                "Вместо того чтобы выгружать миллион строк в Python и фильтровать их циклом `for`, "
                "мы отправляем БД декларативный запрос **`SELECT`**.\n\n"
                "#### Базовый скелет запроса из 5 ключевых слов:\n"
                "```sql\n"
                "SELECT id, title, priority          -- 1. Какие колонки выбрать (никогда не тащи лишние через SELECT *)\n"
                "FROM tasks                          -- 2. Из какой таблицы\n"
                "WHERE status != 'done'              -- 3. Фильтр строк (строки в SQL пишутся в ОДИНАРНЫХ кавычках '...')\n"
                "  AND priority >= 8                 --    объединение условий через AND / OR / IN (...)\n"
                "ORDER BY priority DESC, id ASC      -- 4. Сортировка: DESC (по убыванию), ASC (по возрастанию)\n"
                "LIMIT 3;                            -- 5. Взять только первые N строк после сортировки\n"
                "```\n\n"
                "> **Запомни разницу с Python:**\n"
                "> - Равенство в SQL пишется одним знаком **`=`** (`WHERE status = 'open'`), а не `==`.\n"
                "> - Проверка вхождения в набор значений: `status IN ('open', 'in_progress')`.\n"
                "> - Строковые литералы заключаются в одинарные кавычки `'open'` (двойные кавычки в стандартном SQL означают имена таблиц/колонок!)."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: как БД выполняет запрос шаг за шагом\n\n"
                "Пусть в таблице `tasks` лежат 4 строки:\n\n"
                "| id | title | assignee | status | priority |\n"
                "| :--- | :--- | :--- | :--- | :--- |\n"
                "| 1 | `Настроить CI` | `alina` | `open` | 9 |\n"
                "| 2 | `Поправить опечатку` | `boris` | `done` | 10 |\n"
                "| 3 | `Починить ретраи` | `alina` | `in_progress` | 10 |\n"
                "| 4 | `Очистить кэш` | `boris` | `open` | 5 |\n\n"
                "**Запрос:**\n"
                "```sql\n"
                "SELECT id, title, priority\n"
                "FROM tasks\n"
                "WHERE status IN ('open', 'in_progress')\n"
                "  AND priority >= 8\n"
                "ORDER BY priority DESC, id ASC\n"
                "LIMIT 2;\n"
                "```\n\n"
                "1. **`FROM tasks` → `WHERE ...`:**\n"
                "   - строка `id=2` отброшена (`status = 'done'`);\n"
                "   - строка `id=4` отброшена (`priority = 5 < 8`);\n"
                "   - остаются `id=1` (priority `9`) и `id=3` (priority `10`).\n"
                "2. **`ORDER BY priority DESC, id ASC`:** сначала `id=3` (`10`), затем `id=1` (`9`).\n"
                "3. **`SELECT` + `LIMIT 2`:** возвращает 2 строки из 3 запрошенных колонок `(3, 'Починить ретраи', 10)` и `(1, 'Настроить CI', 9)`."
            ),
            "official_docs": {
                "title": "PostgreSQL Documentation — SELECT, WHERE, ORDER BY, LIMIT",
                "url": "https://www.postgresql.org/docs/current/queries-order.html",
                "signature": "SELECT col1, col2 FROM table WHERE cond1 AND cond2 ORDER BY col1 DESC, col2 ASC LIMIT n;",
                "ru_explanation": (
                    "Без явного предложения `ORDER BY` реляционная БД не гарантирует порядок строк при `LIMIT` — всегда добавляй детерминированный tie-breaker (например, `id ASC`)."
                ),
            },
            "notebook_prompt": {
                "note_number": "M4-04",
                "title": "Порядок чтения vs порядок выполнения простого SQL",
                "what_to_draw": (
                    "Выпиши цепочку исполнения в БД: `1. FROM tasks -> 2. WHERE (фильтр) -> 3. SELECT (колонки) -> 4. ORDER BY -> 5. LIMIT`."
                ),
                "why_it_matters": (
                    "Использование `LIMIT` без `ORDER BY` делает пагинацию в API недетерминированной: одни и те же записи могут дублироваться или пропадать."
                ),
            },
            "interview_trap": {
                "question": "Почему в продакшн-коде считается плохой практикой писать `SELECT * FROM tasks`?",
                "ideal_answer": (
                    "`SELECT *` тянет по сети тяжёлые текстовые/JSON-поля, которые не нужны клиенту, мешает покрывающим индексам (Index-Only Scan) "
                    "и может сломать код приложения при добавлении или перестановке колонок в таблице."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Из таблицы `tasks(id, title, assignee, status, priority, estimate_hours)` выбери **топ-3 самых приоритетных активных задачи** для спринта:\n\n"
                "1. Выбери ровно 4 колонки в таком порядке: `id`, `title`, `assignee`, `priority`.\n"
                "2. Оставь только строки, где статус равен `'open'` или `'in_progress'` (`status IN ('open', 'in_progress')`) "
                "**И** приоритет не ниже 8 (`priority >= 8`).\n"
                "3. Отсортируй результат по убыванию приоритета (`priority DESC`), а при равном приоритете — по возрастанию `id` (`id ASC`).\n"
                "4. Ограничь выборку первыми `3` строками (`LIMIT 3`)."
            ),
            "starter_code": """-- Шаг 1: Выбери ровно 4 колонки: id, title, assignee, priority
SELECT
    id,
    title
FROM tasks
-- Шаг 2: Отфильтруй в WHERE: status IN ('open', 'in_progress') И priority >= 8
-- Шаг 3: Отсортируй через ORDER BY priority DESC, id ASC
-- Шаг 4: Ограничь выдачу первыми 3 записями через LIMIT 3
;
""",
            "reference_solution": """SELECT
    id,
    title,
    assignee,
    priority
FROM tasks
WHERE status IN ('open', 'in_progress')
  AND priority >= 8
ORDER BY priority DESC, id ASC
LIMIT 3;
""",
            "test_code": "",
            "sql_setup": {
                "schema_sql": """
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    assignee TEXT NOT NULL,
    status TEXT NOT NULL,
    priority INTEGER NOT NULL,
    estimate_hours INTEGER NOT NULL
);
INSERT INTO tasks VALUES
    (1, 'Настроить pytest в CI', 'alina', 'open', 9, 3),
    (2, 'Обновить README', 'boris', 'done', 10, 1),
    (3, 'Исправить 429 retry в клиенте', 'alina', 'in_progress', 10, 4),
    (4, 'Добавить индекс по email', 'dmitry', 'open', 8, 2),
    (5, 'Удалить старые логи', 'boris', 'open', 3, 2),
    (6, 'Закрыть уязвимость токена', 'alina', 'open', 10, 5),
    (7, 'Проверить миграцию БД', 'dmitry', 'done', 9, 3),
    (8, 'Написать моки для биллинга', 'boris', 'in_progress', 7, 4);
""",
                "expected_query": """SELECT
    id,
    title,
    assignee,
    priority
FROM tasks
WHERE status IN ('open', 'in_progress')
  AND priority >= 8
ORDER BY priority DESC, id ASC
LIMIT 3;""",
                "order_matters": True,
                "tables_hint": "tasks(id, title, assignee, status, priority, estimate_hours)",
            },
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Проверь список колонок в SELECT",
                    "content": "В стартовом шаблоне выбраны только `id, title`. Добавь недостающие `assignee, priority`, чтобы получилось ровно 4 колонки.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Объединение условий в WHERE",
                    "content": "Напиши `WHERE status IN ('open', 'in_progress') AND priority >= 8` (обрати внимание на одинарные кавычки и один знак `=`).",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Финальная сортировка и срез",
                    "content": "После `WHERE` добавь `ORDER BY priority DESC, id ASC` и следующей строкой `LIMIT 3;`.",
                },
            ],
        },
        {
            "id": "m4-l5-http-rest-status-contracts",
            "order": 5,
            "title": "Контракты HTTP и REST: статус-коды 200/201/400/401/404/422 и Idempotency-Key",
            "lesson_type": "python",
            "xp": 115,
            "estimated_minutes": 18,
            "difficulty": "beginner",
            "theory_markdown": (
                "### Прежде чем писать на FastAPI — пойми чистый контракт HTTP\n\n"
                "Любой HTTP-запрос состоит из **метода** (`GET`, `POST`, `PUT`, `DELETE`), **пути** (`/items/42`), "
                "**заголовков** (`headers`: регистронезависимые пары ключ-значение) и опционального **тела** (`body`). "
                "Ответ сервера — это пара **`(status_code, payload)`**, по которой клиент понимает, что произошло:\n\n"
                "- **`200 OK`** — успешное чтение (`GET /items`, `GET /items/1`).\n"
                "- **`201 Created`** — успешно создан новый ресурс (`POST /items`).\n"
                "- **`400 Bad Request`** — синтаксически битый запрос: `body` не является JSON-словарём (`None`) или ID в пути не число (`/items/abc`).\n"
                "- **`401 Unauthorized`** — отсутствует или некорректен заголовок аутентификации `Authorization: Bearer <token>`.\n"
                "- **`404 Not Found`** — неизвестный маршрут или ресурс с таким числовым `id` не найден.\n"
                "- **`422 Unprocessable Entity`** — JSON синтаксически корректен (`dict`), но данные нарушают бизнес-правила "
                "(например, пустое имя товара `\"\"` или `price <= 0`; стандарт FastAPI и Pydantic!).\n\n"
                "#### Зачем нужен `Idempotency-Key` в `POST`?\n"
                "`GET` идемпотентен по природе, а повторный `POST /items` из-за обрыва мобильной сети создаст **дубликат заказа**! "
                "Если клиент присылает заголовок `Idempotency-Key: req-123`, сервер при первом создании сохраняет ответ в кэш по этому ключу, "
                "а при любом повторе с тем же ключом возвращает сохранённый `(201, created_item)` **без создания второй записи**."
            ),
            "worked_example_markdown": (
                "### Разобранный пример: повторный `POST /items` с `Idempotency-Key`\n\n"
                "Пусть `store = {}`, заголовки `headers = {\"Authorization\": \"Bearer dev-tok\", \"Idempotency-Key\": \"k-1\"}`, "
                "`body = {\"name\": \"GPU Hour\", \"price\": 2.5}`.\n\n"
                "1. **Первый вызов `POST /items`:**\n"
                "   - Заголовок `Authorization` начинается с `\"Bearer \"` и токен `\"dev-tok\"` не пуст → `401` пройден.\n"
                "   - Ключа `\"k-1\"` ещё нет в `store[\"idempotency\"]`.\n"
                "   - `body` — словарь, `name = \"GPU Hour\"` непустая строка, `price = 2.5 > 0`.\n"
                "   - Создаётся запись `item = {\"id\": 1, \"name\": \"GPU Hour\", \"price\": 2.5}`, сохраняется в `store[\"items\"][1]` "
                "и в `store[\"idempotency\"][\"k-1\"] = item`. Возвращается `(201, item)`.\n"
                "2. **Повторный вызов `POST /items` с тем же `Idempotency-Key: k-1`:**\n"
                "   - Сервер находит `\"k-1\"` в `store[\"idempotency\"]` и сразу возвращает `(201, store[\"idempotency\"][\"k-1\"])`.\n"
                "   - В `store[\"items\"]` по-прежнему ровно **1 элемент** с `id = 1`!"
            ),
            "official_docs": {
                "title": "MDN Web Docs — HTTP Response Status Codes",
                "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status",
                "signature": "200 OK | 201 Created | 400 Bad Request | 401 Unauthorized | 404 Not Found | 422 Unprocessable Content",
                "ru_explanation": (
                    "Точное разделение кодов 400/401/404/422 позволяет фронтенду и HTTP-клиентам однозначно отличать истёкший токен от ошибки валидации формы или отсутствующей записи."
                ),
            },
            "notebook_prompt": {
                "note_number": "M4-05",
                "title": "Дерево решений HTTP-обработчика (401 -> Route -> 400 -> 422 -> 201)",
                "what_to_draw": (
                    "Нарисуй воронку проверок входящего запроса сверху вниз: `Auth (401)` -> `Route (404)` -> `Idempotency Cache (201)` -> "
                    "`Syntax/Param (400)` -> `Domain Schema (422)` -> `Store & Return (200/201)`."
                ),
                "why_it_matters": (
                    "Возвращать `200 OK` с телом `{\"error\": \"...\"}` — антипаттерн, который ломает мониторинг, балансировщики и клиентские ретраи."
                ),
            },
            "interview_trap": {
                "question": "В чём разница между `401 Unauthorized` и `403 Forbidden`, а также между `400 Bad Request` и `422 Unprocessable Entity`?",
                "ideal_answer": (
                    "`401` означает «кто ты?» (нет валидного токена аутентификации), а `403` — «я знаю, кто ты, но прав на это действие у тебя нет» (авторизация). "
                    "`400` означает битый синтаксис запроса/параметра (невалидный JSON, текст вместо числа в URL), а `422` — синтаксически корректный JSON, нарушающий бизнес-схему поля (например, отрицательная цена)."
                ),
            },
            "task_markdown": (
                "### Задание\n\n"
                "Реализуй чистый обработчик HTTP-контракта **`handle_items_request(method, path, body, headers, store) -> tuple[int, dict]`** в `solution.py`:\n\n"
                "1. **Заголовки (регистронезависимо!) и `401`:**\n"
                "   - Приведи ключи `headers` к нижнему регистру (`k.lower()`).\n"
                "   - Проверь `authorization`: значение должно начинаться с `\"Bearer \"` и содержать непустой токен после пробела. Иначе верни `(401, {\"error\": \"unauthorized\"})`.\n"
                "2. **Маршрутизация (`method = method.strip().upper()`):**\n"
                "   - **`GET /items`** → верни `(200, {\"items\": list(items.values())})`.\n"
                "   - **`GET /items/<raw_id>`** (когда `path.startswith(\"/items/\")`): если `raw_id` не состоит только из цифр (`not raw_id.isdigit()`), "
                "верни `(400, {\"error\": \"invalid_item_id\"})`. Если `int(raw_id)` нет в `items`, верни `(404, {\"error\": \"not_found\"})`. Иначе `(200, items[item_id])`.\n"
                "   - **`POST /items`**:\n"
                "     * Если передан непустой заголовок `Idempotency-Key` и он уже есть в `store[\"idempotency\"]` — сразу верни `(201, store[\"idempotency\"][idem_key])`.\n"
                "     * Если `body is None` или `not isinstance(body, dict)` — верни `(400, {\"error\": \"invalid_json_body\"})`.\n"
                "     * Проверь поля: `name` должна быть непустой `str` после `.strip()`, а `price` — `int` или `float` (но **не `bool`!**) строго `> 0`. Иначе верни `(422, {\"error\": \"validation_error\"})`.\n"
                "     * Создай запись `{\"id\": next_id, \"name\": name.strip(), \"price\": float(price)}` (нумерация `next_id` в `store` с `1`), сохрани в `items[next_id]` (и в `store[\"idempotency\"][idem_key]`, если ключ задан) и верни `(201, created)`.\n"
                "   - **Любой другой путь или метод** → верни `(404, {\"error\": \"not_found\"})`."
            ),
            "starter_code": '''from typing import Any


def handle_items_request(
    method: str,
    path: str,
    body: dict[str, Any] | None,
    headers: dict[str, str] | None,
    store: dict[str, Any],
) -> tuple[int, dict[str, Any]]:
    # Шаг 1: инициализируй items = store.setdefault("items", {}) и idem = store.setdefault("idempotency", {})
    # Шаг 2: нормализуй ключи headers к lower() и проверь Authorization: Bearer <непустой_токен> -> иначе 401
    # Шаг 3: обработай GET /items (200) и GET /items/<id> (400 на нечисловой id, 404 если нет, 200 если найден)
    # Шаг 4: обработай POST /items: сначала проверь кэш Idempotency-Key (201), затем body dict (400),
    #        затем валидацию name и price > 0 (422, исключая bool!), сохрани товар и верни (201, created)
    # Шаг 5: для неизвестных маршрутов/методов верни (404, {"error": "not_found"})
    pass
''',
            "reference_solution": '''from typing import Any


def handle_items_request(
    method: str,
    path: str,
    body: dict[str, Any] | None,
    headers: dict[str, str] | None,
    store: dict[str, Any],
) -> tuple[int, dict[str, Any]]:
    items: dict[int, dict[str, Any]] = store.setdefault("items", {})
    idem: dict[str, dict[str, Any]] = store.setdefault("idempotency", {})

    norm_headers = {k.lower(): v for k, v in (headers or {}).items()}
    auth = norm_headers.get("authorization", "").strip()
    if not auth.startswith("Bearer ") or not auth[7:].strip():
        return (401, {"error": "unauthorized"})

    verb = method.strip().upper()

    if verb == "GET" and path == "/items":
        return (200, {"items": list(items.values())})

    if verb == "GET" and path.startswith("/items/"):
        raw_id = path[len("/items/") :]
        if not raw_id.isdigit():
            return (400, {"error": "invalid_item_id"})
        item_id = int(raw_id)
        if item_id not in items:
            return (404, {"error": "not_found"})
        return (200, items[item_id])

    if verb == "POST" and path == "/items":
        idem_key = norm_headers.get("idempotency-key", "").strip()
        if idem_key and idem_key in idem:
            return (201, idem[idem_key])

        if body is None or not isinstance(body, dict):
            return (400, {"error": "invalid_json_body"})

        name = body.get("name")
        price = body.get("price")
        valid_name = isinstance(name, str) and len(name.strip()) > 0
        valid_price = (
            isinstance(price, (int, float))
            and not isinstance(price, bool)
            and price > 0
        )
        if not (valid_name and valid_price):
            return (422, {"error": "validation_error"})

        item_id = int(store.get("next_id", 1))
        store["next_id"] = item_id + 1
        created = {"id": item_id, "name": name.strip(), "price": float(price)}
        items[item_id] = created
        if idem_key:
            idem[idem_key] = created
        return (201, created)

    return (404, {"error": "not_found"})
''',
            "test_code": '''from solution import handle_items_request


def test_auth_401_missing_or_invalid_bearer():
    store = {}
    assert handle_items_request("GET", "/items", None, {}, store)[0] == 401
    assert handle_items_request("GET", "/items", None, {"Authorization": "Basic abc"}, store)[0] == 401
    assert handle_items_request("GET", "/items", None, {"authorization": "Bearer    "}, store)[0] == 401


def test_post_201_get_200_and_idempotency_dedup():
    store = {}
    hdrs = {"authorization": "Bearer secret-1", "Idempotency-Key": "req-001"}

    code1, item1 = handle_items_request("POST", "/items", {"name": "  A100 Slot ", "price": 4}, hdrs, store)
    assert code1 == 201
    assert item1 == {"id": 1, "name": "A100 Slot", "price": 4.0}

    # Повтор с тем же Idempotency-Key не создаёт дубликат!
    code2, item2 = handle_items_request("POST", "/items", {"name": "  A100 Slot ", "price": 4}, hdrs, store)
    assert code2 == 201
    assert item2 == item1

    list_code, listing = handle_items_request("GET", "/items", None, {"Authorization": "Bearer secret-1"}, store)
    assert list_code == 200
    assert len(listing["items"]) == 1

    get_code, fetched = handle_items_request("GET", "/items/1", None, {"Authorization": "Bearer secret-1"}, store)
    assert get_code == 200
    assert fetched == item1


def test_400_404_and_422_error_contracts():
    store = {}
    auth = {"Authorization": "Bearer valid"}

    assert handle_items_request("POST", "/items", None, auth, store)[0] == 400
    assert handle_items_request("GET", "/items/not-an-int", None, auth, store)[0] == 400
    assert handle_items_request("GET", "/items/999", None, auth, store)[0] == 404
    assert handle_items_request("GET", "/unknown", None, auth, store)[0] == 404

    assert handle_items_request("POST", "/items", {"name": "   ", "price": 10}, auth, store)[0] == 422
    assert handle_items_request("POST", "/items", {"name": "GPU", "price": 0}, auth, store)[0] == 422
    assert handle_items_request("POST", "/items", {"name": "GPU", "price": True}, auth, store)[0] == 422
''',
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "В Python bool является подклассом int!",
                    "content": "`isinstance(True, int)` в Python возвращает `True`! Поэтому при валидации `price` обязательно добавь `not isinstance(price, bool)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Регистронезависимые заголовки",
                    "content": "Клиент может прислать `'authorization'` или `'Authorization'`, `'idempotency-key'` или `'Idempotency-Key'`. Сразу сделай `norm_headers = {k.lower(): v for k, v in (headers or {}).items()}`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Порядок проверок в POST /items",
                    "content": "Сначала проверь `if idem_key and idem_key in idem: return (201, idem[idem_key])`, затем `if body is None or not isinstance(body, dict): return (400, ...)`, затем поля `name` и `price` на `422`.",
                },
            ],
        },
    ],
}
