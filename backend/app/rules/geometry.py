from shapely.geometry import Point, Polygon, LineString
from ..schemas.zone import Zone


class Geometry:
    def __init__(self, z: Zone):
        self.line = z.kind == "line"
        self.shape = (LineString if self.line else Polygon)(z.points)

    def side(self, p):
        q = Point(p)
        if self.line:
            (x, y), (a, b) = self.shape.coords
            d = ((a - x) * (q.y - y) - (b - y) * (q.x - x)) / self.shape.length
            return None if abs(d) < 0.004 else d > 0
        return (
            None if self.shape.boundary.distance(q) < 0.004 else self.shape.contains(q)
        )

    def edge_distance(self, p):
        return self.shape.boundary.distance(Point(p))

    def crosses(self, p, q):
        return LineString([p, q]).crosses(self.shape)
