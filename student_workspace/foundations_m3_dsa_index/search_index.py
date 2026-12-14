"""Boss M3: In-Memory движок индексации и планирования задач.

Объедини ключевые структуры данных и алгоритмы из M3:
1. Инвертированный индекс на dict + set для O(1) поиска задач по тегам.
2. Отсортированный список + bisect для быстрого поиска по диапазону приоритетов.
3. 3-цветный DFS (топологическая сортировка) для построения плана выполнения зависимостей с детекцией циклов.
"""

from __future__ import annotations

from bisect import bisect_left, insort
from dataclasses import dataclass


@dataclass(frozen=True)
class TaskRecord:
    task_id: str
    priority: int
    tags: tuple[str, ...]
    depends_on: tuple[str, ...]


class InMemoryTaskIndex:
    """In-memory индекс задач с O(1) поиском по тегам, bisect-диапазонами и проверкой циклов DAG."""

    def __init__(self) -> None:
        self._tasks: dict[str, TaskRecord] = {}
        self._tag_index: dict[str, set[str]] = {}
        self._priority_entries: list[tuple[int, str]] = []

    def add_task(
        self,
        task_id: str,
        priority: int,
        tags: list[str] | set[str] | tuple[str, ...] = (),
        depends_on: list[str] | set[str] | tuple[str, ...] = (),
    ) -> None:
        """Зарегистрировать задачу в индексе.

        Правила:
        - Очисти task_id через .strip(). Если пустой или уже существует в self._tasks — выброси ValueError.
        - Нормализуй каждый тег (tag.strip().lower()), пропусти пустые и сохрани отсортированный tuple уникальных тегов.
        - Очисти элементы depends_on (.strip()), пропусти пустые и сохрани отсортированный tuple уникальных ID.
        - Обнови self._tasks, инвертированный индекс self._tag_index и отсортированный список self._priority_entries через insort.
        """
        # Шаг 1: проверь валидность и уникальность task_id
        # Шаг 2: нормализуй tags и depends_on в отсортированные кортежи уникальных строк
        # Шаг 3: сохрани TaskRecord в self._tasks
        # Шаг 4: добавь task_id в множества self._tag_index[tag]
        # Шаг 5: вставь (priority, clean_id) в self._priority_entries через insort
        raise NotImplementedError

    def search_by_all_tags(self, required_tags: list[str] | set[str] | tuple[str, ...]) -> list[str]:
        """Вернуть отсортированный список task_id, содержащих ВСЕ указанные теги.

        Правила:
        - Нормализуй теги (.strip().lower()), игнорируя пустые строки.
        - Если после нормализации список тегов пуст — верни [].
        - Если хотя бы одного тега нет в self._tag_index — сразу верни [].
        - Пересеки множества (начиная с самого маленького по len для скорости) и верни sorted(...).
        """
        # Шаг 1: нормализуй required_tags; если пусто — верни []
        # Шаг 2: собери множества из self._tag_index (если тега нет — верни [])
        # Шаг 3: пересеки множества в порядке возрастания размера и верни sorted(result)
        raise NotImplementedError

    def query_priority_range(self, min_priority: int, max_priority: int) -> list[str]:
        """Вернуть task_id всех задач с min_priority <= priority <= max_priority в порядке (priority, task_id).

        Правила:
        - Если min_priority > max_priority — верни [].
        - Используй bisect_left по self._priority_entries для левой границы (min_priority, "")
          и правой границы (max_priority + 1, ""), чтобы не сканировать весь список за O(n).
        """
        # Шаг 1: если min_priority > max_priority — верни []
        # Шаг 2: найди lo и hi через bisect_left
        # Шаг 3: верни [task_id for _, task_id in self._priority_entries[lo:hi]]
        raise NotImplementedError

    def build_execution_plan(self, target_task_id: str) -> list[str]:
        """Построить топологический порядок запуска для target_task_id и всех его транзитивных зависимостей.

        Правила:
        - Если target_task_id (или любая задача из его цепочки depends_on) не зарегистрирована в self._tasks — выброси KeyError.
        - Если обнаружен цикл зависимостей (включая самозависимость A -> A) — выброси ValueError.
        - Все зависимости задачи должны идти в списке РАНЬШЕ самой задачи, а target_task_id — последним.
        - Для детерминированного порядка обходи task.depends_on в отсортированном порядке (3-цветный пост-ордер DFS).
        """
        # Шаг 1: заведи словарь state: dict[str, int] = {} (0/нет = white, 1 = gray/в стеке, 2 = black/готово) и список plan = []
        # Шаг 2: напиши рекурсивный dfs(node_id): проверь наличие в self._tasks (иначе KeyError),
        #        проверь state == 1 (цикл -> ValueError), при state == 2 выходи
        # Шаг 3: пометь state[node_id] = 1, обойди все dep_id из self._tasks[node_id].depends_on,
        #        пометь state[node_id] = 2 и добавь node_id в plan
        # Шаг 4: вызови dfs(target_task_id.strip()) и верни plan
        raise NotImplementedError
