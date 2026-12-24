from shapely.geometry import Point, Polygon, LineString
from ..schemas.zone import Zone


class Geometry:
    def __init__(self, z: Zone, *, frame_edge=True):
        self.line = z.kind == "line"
        self.shape = (LineString if self.line else Polygon)(z.points)
        self.boundary = self.shape.boundary
        self.clipped = frame_edge and z.kind == "zone" and self.shape.bounds[3] == 1
        if self.clipped:
            # A box cannot extend below the image. Only remove coincident
            # bottom segments, retaining the dead band at sides and corners.
            self.boundary = self.boundary.difference(LineString([(0, 1), (1, 1)]))

    def side(self, p):
        q = Point(p)
        if self.line:
            (x, y), (a, b) = self.shape.coords
            d = ((a - x) * (q.y - y) - (b - y) * (q.x - x)) / self.shape.length
            return None if abs(d) < 0.004 else d > 0
        if self.boundary.distance(q) < 0.004:
            return None
        return self.shape.covers(q) if self.clipped else self.shape.contains(q)

    def edge_distance(self, p):
        return self.boundary.distance(Point(p))

    def strictly_inside(self, p):
        return self.shape.contains(Point(p))

    def crosses(self, p, q):
        return LineString([p, q]).crosses(self.shape)
