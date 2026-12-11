"""Convert the parameters of the three shape presets (line / rectangle / equilateral_triangle) into vertices.

"""

import math

from .syntax_tree import CoordinatePair


def distance(x1, y1, x2, y2):
    """Straight-line distance between two points (Pythagorean theorem)."""
    dx = x2 - x1
    dy = y2 - y1
    return math.sqrt(dx * dx + dy * dy)


class LinePreset:
    """The line preset (R13)."""

    def build(self, points, sizes):
        """Return (center, vertex offsets, endpoints, error message).
        """
        start = points[0]
        end = points[1]
        width = sizes[0]
        dx = end.x - start.x
        dy = end.y - start.y
        length = distance(start.x, start.y, end.x, end.y)
        # Check whether the two points coincide or the length is not finite.
        if not math.isfinite(length) or length == 0:
            return None, None, None, "A line requires distinct endpoints and a finite, positive length."

        hx = dx / 2
        hy = dy / 2
        center = CoordinatePair(start.x + hx, start.y + hy)
        # Direction perpendicular to the line with length half the line width; offset to both sides.
        nx = (-dy / length) * (width / 2)
        ny = (dx / length) * (width / 2)
        offsets = [
            CoordinatePair(-hx - nx, -hy - ny),
            CoordinatePair(hx - nx, hy - ny),
            CoordinatePair(hx + nx, hy + ny),
            CoordinatePair(-hx + nx, -hy + ny),
        ]
        return center, offsets, (start, end), None


class RectanglePreset:
    """The rectangle preset (R14)."""

    def build(self, points, sizes):
        """Return (center, vertex offsets, None, None)."""
        center = points[0]
        x = sizes[0] / 2
        y = sizes[1] / 2
        offsets = [
            CoordinatePair(-x, -y),
            CoordinatePair(x, -y),
            CoordinatePair(x, y),
            CoordinatePair(-x, y),
        ]
        return center, offsets, None, None


class TrianglePreset:
    """The equilateral triangle preset (R15)."""

    def build(self, points, sizes):
        """Return (centroid, vertex offsets, None, None)."""
        center = points[0]
        half = sizes[0] / 2
        height = half * math.sqrt(3)
        offsets = [
            CoordinatePair(0, -height * (2 / 3)),
            CoordinatePair(half, height / 3),
            CoordinatePair(-half, height / 3),
        ]
        return center, offsets, None, None
