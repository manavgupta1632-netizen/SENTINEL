from typing import Annotated, Literal
from pydantic import BaseModel, Field, model_validator
from shapely.geometry import Polygon, LineString

Unit = Annotated[float, Field(ge=0, le=1)]


class Zone(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    kind: Literal["zone", "line", "fence"]
    points: list[tuple[Unit, Unit]] = Field(min_length=2, max_length=100)
    dwell: float = Field(default=5, ge=0.1, le=86400)

    @model_validator(mode="after")
    def valid(self):
        if self.kind == "line":
            if len(self.points) != 2 or LineString(self.points).length < 0.005:
                raise ValueError("Select two distinct endpoints")
        elif (
            len(self.points) < 3
            or not Polygon(self.points).is_valid
            or Polygon(self.points).area < 0.00001
        ):
            raise ValueError("Draw a simple polygon with area")
        return self
