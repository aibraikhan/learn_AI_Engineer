from __future__ import annotations

from typing import Literal, Mapping
from pydantic import BaseModel, Field


class NexusConfig(BaseModel):
    database_url: str
    redis_url: str
    api_secret: str = Field(..., min_length=16)
    environment: Literal["dev", "staging", "prod"] = "dev"

    def safe_dict(self) -> dict:
        raise NotImplementedError


def load_config(env: Mapping[str, str]) -> NexusConfig:
    raise NotImplementedError
