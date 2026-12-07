from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from typing import Optional

from .schema import BossSpec, LessonSpec, ModuleSpec

CURRICULUM_DIR = Path(__file__).resolve().parent
_MODULE_FILE_PATTERN = re.compile(r"^m(\d+)_[a-z0-9_]+\.py$")

# Cache entries keyed by filename -> (mtime_ns, ModuleSpec)
_MODULE_CACHE: dict[str, tuple[int, ModuleSpec]] = {}


def _load_module_file(path: Path) -> ModuleSpec:
    stat = path.stat()
    cached = _MODULE_CACHE.get(path.name)
    if cached is not None and cached[0] == stat.st_mtime_ns:
        return cached[1]

    module_name = f"curriculum_dynamic_{path.stem}"
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load curriculum module spec from {path}")

    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    raw_module = getattr(mod, "MODULE", None)
    if raw_module is None:
        raise ValueError(f"Curriculum file {path.name} does not define top-level MODULE dict")

    validated = ModuleSpec.model_validate(raw_module)
    validated.lessons.sort(key=lambda l: l.order)
    _MODULE_CACHE[path.name] = (stat.st_mtime_ns, validated)
    return validated


def get_all_modules() -> list[ModuleSpec]:
    if not CURRICULUM_DIR.exists():
        return []

    files = sorted(
        p for p in CURRICULUM_DIR.iterdir()
        if p.is_file() and _MODULE_FILE_PATTERN.match(p.name)
    )
    modules: list[ModuleSpec] = []
    for path in files:
        modules.append(_load_module_file(path))

    modules.sort(key=lambda m: m.order)
    return modules


def get_lesson_by_id(lesson_id: str) -> Optional[tuple[ModuleSpec, LessonSpec]]:
    for module in get_all_modules():
        for lesson in module.lessons:
            if lesson.id == lesson_id:
                return module, lesson
    return None


def get_boss_by_id(boss_id: str) -> Optional[tuple[ModuleSpec, BossSpec]]:
    for module in get_all_modules():
        if module.boss.id == boss_id:
            return module, module.boss
    return None


def clear_cache() -> None:
    _MODULE_CACHE.clear()
