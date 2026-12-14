from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator

CurriculumTier = Literal["junior", "strong_junior", "middle", "senior"]


class OfficialDocsSpec(BaseModel):
    title: str
    url: str
    signature: str
    ru_explanation: str


class NotebookPromptSpec(BaseModel):
    note_number: str
    title: str
    what_to_draw: str
    why_it_matters: str


class InterviewTrapSpec(BaseModel):
    question: str
    ideal_answer: str


class SqlSetupSpec(BaseModel):
    schema_sql: str
    expected_query: str
    order_matters: bool = False
    tables_hint: str = ""


class HintSpec(BaseModel):
    level: int = Field(..., ge=1, le=3)
    penalty_pct: int = Field(..., ge=0, le=100)
    title: str
    content: str


class LessonSpec(BaseModel):
    id: str
    order: int = Field(..., ge=1)
    title: str
    lesson_type: Literal["python", "sql"]
    xp: int = Field(..., ge=10)
    estimated_minutes: int = Field(..., ge=1)
    difficulty: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    theory_markdown: str
    worked_example_markdown: str = ""
    official_docs: OfficialDocsSpec
    notebook_prompt: NotebookPromptSpec
    interview_trap: InterviewTrapSpec
    task_markdown: str
    starter_code: str
    reference_solution: str
    test_code: str = ""
    sql_setup: Optional[SqlSetupSpec] = None
    hints: list[HintSpec] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_lesson_type_fields(self) -> "LessonSpec":
        if self.lesson_type == "sql":
            if self.sql_setup is None:
                raise ValueError(f"SQL lesson '{self.id}' must define sql_setup")
        else:
            if not self.test_code.strip():
                raise ValueError(f"Python lesson '{self.id}' must define non-empty test_code")
        return self


class BossSpec(BaseModel):
    id: str
    title: str
    workspace_dir: str
    xp_reward: int = Field(..., ge=50)
    description_markdown: str
    deliverables: list[str] = Field(..., min_length=1)
    notebook_blueprint: str
    test_code: str = Field(..., min_length=1)


class ModuleSpec(BaseModel):
    id: str
    order: int = Field(..., ge=1, le=25)
    code: str
    tier: CurriculumTier = "middle"
    title: str
    subtitle: str
    grade_unlocked: str
    skills: list[str] = Field(..., min_length=1)
    ai_setup_required: str
    boss: BossSpec
    lessons: list[LessonSpec] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_unique_lesson_ids(self) -> "ModuleSpec":
        ids = [lesson.id for lesson in self.lessons]
        if len(ids) != len(set(ids)):
            raise ValueError(f"Duplicate lesson IDs in module '{self.id}'")
        return self
