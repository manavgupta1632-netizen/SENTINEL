from pathlib import Path
import json
import logging
from typing import Literal
from pydantic import BaseModel, Field, field_validator

ROOT = Path(__file__).resolve().parents[3]
logging.basicConfig(level=logging.INFO)


class Config(BaseModel):
    model: str
    focus_mode: Literal["off", "adaptive", "crop", "both"] = "off"
    focus_region: tuple[float, float, float, float] = (0.25, 0, 0.75, 0.8)

    @field_validator("focus_region")
    @classmethod
    def check_region(cls, value):
        x, y, r, b = value
        if not (
            0 <= x < r <= 1 and 0 <= y < b <= 1 and min(r - x, b - y) >= 0.05 - 1e-12
        ):
            raise ValueError(
                "Use ordered coordinates in 0–1 with at least 5% width and height"
            )
        return value

    track_overlap: float = Field(default=0.15, gt=0, le=1)
    track_buffer: int = Field(default=21, ge=1, le=30, strict=True)
    dwell_coverage: float = Field(default=0.8, ge=0, le=1)
    zone_resize_guard: bool = Field(default=False, strict=True)
    inference_threads: int = Field(default=2, ge=1, le=4, strict=True)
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
