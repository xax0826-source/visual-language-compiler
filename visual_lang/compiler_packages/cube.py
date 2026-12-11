"""The cube check package: decide whether a wireframe of nine line segments is a cube in correct perspective.

Checking steps (all written inside validate):
  1. collect all line segments from the syntax tree (each must be drawn with the line preset, combined with any operator);
  2. merge segments that share endpoint coordinates into vertices and check how vertices are connected;
  3. split the nine edges into three groups, one per direction;
  4. decide for each group whether its edges are parallel or meet at one vanishing point, then use the number of vanishing points to tell two-point from three-point perspective.
"""

import math

from ..compiler import CompilerPackage
from ..syntax_tree import Group, Reference

def distance(x1, y1, x2, y2):
    """Straight-line distance between two points."""
    dx = x2 - x1
    dy = y2 - y1
    return math.sqrt(dx * dx + dy * dy)


class CubePackage(CompilerPackage):
    """The cube check package: check whether a wireframe is a cube in two-point or three-point perspective."""

    name = "cube"

    def __init__(self, tolerance=1e-5):
        self.tolerance = tolerance

    def validate(self, program):
        """Check a syntax tree with the four steps above and return (passed, reason)."""
        tolerance = self.tolerance

        #  Step 1: collect the nine line segments.
        if program.root is None:
            return False, "Cube validation requires a successfully parsed source."

        pending = [program.root]
        lines = []
        while len(pending) > 0:
            node = pending.pop()
            if isinstance(node, Group):
                position = len(node.items) - 1
                while position >= 0:
                    pending.append(node.items[position].figure)
                    position = position - 1
                pending.append(node.first)
                continue

            if isinstance(node, Reference):
                element = program.bindings[node.name]
            else:
                element = node
            # A cube edge must be drawn with the line preset.
            if element.endpoints is None:
                return False, "The cube package accepts only elements created with the line preset."
            if not 0 < element.opacity <= 1:
                return False, "Each cube edge must have opacity greater than 0 and at most 1."
            a = element.endpoints[0]
            b = element.endpoints[1]
            lines.append(((a.x, a.y), (b.x, b.y)))
        if len(lines) != 9:
            return False, "Use nine line elements to draw one cube."

        # Step 2: check how the vertices are connected.
        points = []
        neighbors = []
        index_of = {}
        for line in lines:
            endpoints = []
            for end in line:
                if end in index_of:
                    index = index_of[end]
                else:
                    index = len(points)
                    index_of[end] = index
                    points.append(end)
                    neighbors.append(set())
                endpoints.append(index)
            a = endpoints[0]
            b = endpoints[1]
            if a == b or b in neighbors[a]:
                return False, "The wireframe must have nine distinct, nondegenerate edges."
            neighbors[a].add(b)
            neighbors[b].add(a)

        # Four corners touch 3 edges each and three corners touch 2 edges each.
        sizes = []
        for around in neighbors:
            sizes.append(len(around))
        if sorted(sizes) != [2, 2, 2, 3, 3, 3, 3]:
            return False, "The wireframe must have four vertices connected to three edges each and three vertices connected to two edges each."

        """
        Step 3,  finds the vertex connected to the other three vertices of
        degree 3 and starts a group with each of its three edges. For each
        pair of edges from that vertex, the code finds the fourth vertex
        of their face and adds the two remaining edges to the groups of
        their opposite edges. Each group contains three edges.
        """
        junctions = set()
        for index in range(len(neighbors)):
            if len(neighbors[index]) == 3:
                junctions.add(index)
        roots = []
        for index in junctions:
            around = set(junctions)
            around.discard(index)
            if neighbors[index] == around:
                roots.append(index)
        if len(roots) != 1:
            return False, "The nine edges must form three quadrilaterals that share a corner."
        origin = roots[0]
        tips = list(neighbors[origin])

        # Store each pair of vertex indices in ascending order.
        diagonals = {}
        for index in range(len(neighbors)):
            if len(neighbors[index]) == 2:
                diagonals[tuple(sorted(neighbors[index]))] = index

        expected = set()
        for first in range(len(tips)):
            for second in range(first + 1, len(tips)):
                pair = tuple(sorted((tips[first], tips[second])))
                expected.add(pair)
        if set(diagonals) != expected:
            return False, "The nine edges must form three quadrilaterals that share a corner."

        # Each group first takes the edge leaving the shared corner, then the other two are added around the three faces.
        families = {}
        for tip in tips:
            families[tip] = [(points[origin], points[tip])]
        ordered = sorted(tips)
        for step in range(3):
            a = ordered[step]
            b = ordered[(step + 1) % 3]
            first = points[a]
            last = points[b]
            pair = tuple(sorted((a, b)))
            corner = points[diagonals[pair]]
            families[a].append((last, corner))
            families[b].append((first, corner))

        """
        Step 4 classifies the perspective using the finite vanishing points.

        Write each edge's supporting line as a*x + b*y + c = 0 with a unit normal.
        For each direction group, compare the first line with the other two.
        If both determinants are within the tolerance of zero, treat the group
        as parallel. Otherwise, intersect the pair with the larger absolute
        determinant and check that all three lines pass near that point and
        that the point lies outside the three edge segments.

        Two finite vanishing points and one parallel group give two-point
        perspective when the line joining the vanishing points is perpendicular
        to the parallel edges. Three finite vanishing points give three-point
        perspective when the points form an acute triangle.
        """
        vanishing_points = []
        parallel_edge = None
        for family in list(families.values()):

            lines_of_family = []
            for segment in family:
                x1, y1 = segment[0]
                x2, y2 = segment[1]
                length = distance(x1, y1, x2, y2)
                a = (y1 - y2) / length
                b = (x2 - x1) / length
                lines_of_family.append((a, b, -a * x1 - b * y1))

            a, b, c = lines_of_family[0]
            best = 0.0
            d, e, f = lines_of_family[1]
            for line in lines_of_family[1:]:
                spread = abs(a * line[1] - b * line[0])
                if spread > best:
                    best = spread
                    d, e, f = line

            det = a * e - b * d
            if abs(det) <= tolerance:
                parallel_edge = family[0]
                continue

            x = (b * f - c * e) / det
            y = (c * d - a * f) / det
            limit = tolerance * math.sqrt(x * x + y * y)
            for la, lb, lc in lines_of_family:
                if abs(la * x + lb * y + lc) > limit:
                    return False, "The three edges in each direction must be parallel or converge at a common vanishing point."
            for segment in family:
                x1, y1 = segment[0]
                x2, y2 = segment[1]
                dx = x2 - x1
                dy = y2 - y1
                where = ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)
                if where <= 1 and where >= 0:
                    return False, "The three edges in each direction must be parallel or converge at a common vanishing point."
            vanishing_points.append((x, y))

        # Check two-point perspective when the third group is parallel.
        if len(vanishing_points) == 2 and parallel_edge is not None:
            a, b = vanishing_points[0], vanishing_points[1]
            start = parallel_edge[0]
            end = parallel_edge[1]
            dx = end[0] - start[0]
            dy = end[1] - start[1]
            dot = (b[0] - a[0]) * dx + (b[1] - a[1]) * dy
            lengths = distance(a[0], a[1], b[0], b[1]) * math.sqrt(dx * dx + dy * dy)
            if lengths == 0 or abs(dot) > tolerance * lengths:
                return False, "In two-point perspective, the line joining the vanishing points must be perpendicular to the parallel edges."
            return True, "The wireframe satisfies the cube rules for two-point perspective."

        # Check that the three vanishing points form an acute triangle.
        if len(vanishing_points) == 3:
            a, b, c = vanishing_points
            first = (b[0] - a[0]) * (c[0] - a[0]) + (b[1] - a[1]) * (c[1] - a[1])
            second = (a[0] - b[0]) * (c[0] - b[0]) + (a[1] - b[1]) * (c[1] - b[1])
            third = (a[0] - c[0]) * (b[0] - c[0]) + (a[1] - c[1]) * (b[1] - c[1])
            if min(first, second, third) <= 0:
                return False, "The three vanishing points must form an acute triangle."
            return True, "The wireframe satisfies the cube rules for three-point perspective."

        return False, "The cube package accepts only two-point or three-point perspective."
