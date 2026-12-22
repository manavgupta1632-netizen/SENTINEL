"""Benchmark-only interface. Candidate data deliberately has no person reference."""

from typing import Protocol, Literal
from pydantic import BaseModel, Field
from backend.app.core.settings import ROOT


class Manifest(BaseModel):
    enabled: Literal[False]
    weights: str | None
    classes: list[str]
    license: str | None
    source: str | None
    dataset: str | None


class Candidate(BaseModel):
    label: str
    score: float = Field(ge=0, le=1)
    box: tuple[float, float, float, float]
    status: Literal["pending"] = "pending"


class Assessor(Protocol):
    manifest: Manifest

    def assess(self, image) -> list[Candidate]: ...


class Unavailable:
    manifest = Manifest.model_validate_json((ROOT / "configs/objects.json").read_text())

    def assess(self, image):
        raise RuntimeError("No validated specialist model")


def confusion(negatives: dict[str, list[Candidate]]):
    """Count candidate alerts per authorized negative-control image."""
    return {name: len(predictions) for name, predictions in negatives.items()}
