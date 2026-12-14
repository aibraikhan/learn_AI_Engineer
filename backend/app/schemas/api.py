from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class LoginPayload(BaseModel):
    password: str = Field(..., min_length=1, max_length=256)
    email: Optional[str] = Field(default=None, max_length=256)


class CodePayload(BaseModel):
    code: str = Field(..., max_length=65536)


class HintPayload(BaseModel):
    level: int = Field(..., ge=1, le=3)


class NotebookPayload(BaseModel):
    completed: bool = True
    notebook_page: str = Field(default="", max_length=64)
    personal_summary: str = Field(default="", max_length=4000)


class ReviewCompletePayload(BaseModel):
    rating: Literal["again", "hard", "good", "easy"]


class AiSettingsPayload(BaseModel):
    mode: Optional[Literal["mock", "gemini", "local_gguf"]] = None
    gemini_api_key: Optional[str] = Field(default=None, max_length=512)
    clear_gemini_key: bool = False
    gemini_model: Optional[str] = Field(default=None, max_length=128)
    local_base_url: Optional[str] = Field(default=None, max_length=512)
    local_model: Optional[str] = Field(default=None, max_length=128)


class PlaygroundPayload(BaseModel):
    system_prompt: str = Field(default="", max_length=8000)
    user_prompt: str = Field(..., max_length=16000)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)


class CreateUserPayload(BaseModel):
    email: str = Field(..., min_length=3, max_length=256)
    display_name: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=8, max_length=256)
    roles: list[Literal["guest", "student", "mentor", "content_author", "admin"]] = Field(
        default_factory=lambda: ["student"],
        min_length=1,
    )


class AssignRolesPayload(BaseModel):
    roles: list[Literal["guest", "student", "mentor", "content_author", "admin"]] = Field(
        ..., min_length=1
    )


class CreateCohortPayload(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    mentor_user_id: str = Field(..., min_length=1, max_length=64)
    student_user_ids: list[str] = Field(default_factory=list)


class BossFileSavePayload(BaseModel):
    filename: str = Field(..., min_length=1, max_length=128)
    content: str = Field(..., max_length=65536)
