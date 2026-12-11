"""Syntax tree nodes.
"""

from dataclasses import dataclass, field

from .diagnostics import Diagnostic, SourceSpan


@dataclass
class CoordinatePair:
    """A coordinate pair (x y), R12."""

    x: float
    y: float

    def __hash__(self):
        return hash((self.x, self.y))


@dataclass
class Element:
    """An element (R06): name, center, shape, color, and opacity.
    """

    span: SourceSpan
    name: str  # element variable name, R17
    center: CoordinatePair  # center of the shape, R10
    vertex_offsets: tuple  # vertex offsets from the center, which define the shape, R09
    color: str  # color #RRGGBB, R19
    opacity: float  # opacity, R20
    endpoints: tuple = None


@dataclass
class Reference:
    """A reference to an element defined earlier (R16)."""

    span: SourceSpan
    name: str


@dataclass
class GroupItem:
    """One later item of a composition group (R04)."""

    figure: Element
    explicit_operator: str
    span: SourceSpan


@dataclass
class Group:
    """A composition group (R03)."""

    span: SourceSpan
    default_operator: str
    first: Element
    items: tuple


@dataclass
class ParseResult:
    """The complete result of parsing (R01)."""

    root: Element = None
    bindings: dict = field(default_factory=dict)
    diagnostic: Diagnostic = None
