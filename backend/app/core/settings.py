from pathlib import Path
import json
import logging
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[3]
logging.basicConfig(level=logging.INFO)


class Config(BaseModel):
    model: str
    confidence: float = Field(ge=0.1, le=1)
    resolution: int = Field(ge=160, le=640)
    retention_days: int = Field(ge=1, le=3650)
    clips: bool
    mask: bool
    movement: bool
    knife_review: bool = False


def defaults():
    return Config.model_validate(
        json.loads((ROOT / "configs/default.json").read_text())
    )
