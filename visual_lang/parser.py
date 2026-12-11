"""Parsing: assemble the token sequence into a syntax tree following the grammar rules.

On an error the parser stores it in self.diagnostic and stops parsing;
a method returning None means "parsing failed".
"""

import math

from .diagnostics import Diagnostic, SourceSpan
from .lexer import BINARY_OPERATORS, TokenKind, tokenize
from .presets import LinePreset, RectanglePreset, TrianglePreset
from .syntax_tree import CoordinatePair, Element, Group, GroupItem, ParseResult, Reference

# Maximum nesting depth of composition groups.
MAX_DEPTH = 100

# Presets.
PRESETS = {
    "line": LinePreset(),  # R13: line
    "rectangle": RectanglePreset(),  # R14: rectangle
    "equilateral_triangle": TrianglePreset(),  # R15: equilateral triangle
}


class Parser:
    """The parser: which token is current, the elements defined so far, and the error so far."""

    def __init__(self):
        self.tokens = []
        self.index = 0
        self.bindings = {}
        self.depth = 0
        self.diagnostic = None

    def parse(self, tokens):
        """Parse a sequence of tokens: return the root node on success, None on failure."""
        self.tokens = tokens
        self.index = 0
        self.bindings = {}
        self.depth = 0
        self.diagnostic = None
        figure = self.parse_figure()  # R01
        if self.diagnostic is not None:
            return None
        self.take(TokenKind.EOF, "end of input", "R01")
        if self.diagnostic is not None:
            return None
        return figure

    def current(self):
        """The token currently being looked at."""
        return self.tokens[self.index]

    def error(self, token, message, rule):
        """Record a syntax error."""
        if self.diagnostic is None:
            self.diagnostic = Diagnostic("syntax", message, token.span, rule)
        return token.span

    def expected(self, token, description, rule):
        """Record a "what should be here" error, e.g. Expected a number, got 'x'."""
        if token.kind == TokenKind.EOF:
            actual = "end of input"
        else:
            actual = repr(token.text)
        self.error(token, "Expected " + description + ", got " + actual + ".", rule)
        return token.span

    def take(self, kind, description, rule):
        """Consume the current token and return (token, span); on a wrong kind, record the error and return (None, span)."""
        token = self.current()
        if token.kind != kind:
            return None, self.expected(token, description, rule)
        self.index = self.index + 1
        return token, token.span

    def parse_figure(self):
        """Parse an element, a composition group, or a reference, depending on the first token (R02)."""
        kind = self.current().kind
        if kind == TokenKind.LEFT_PAREN:
            return self.parse_element()
        if kind == TokenKind.OPERATOR:
            return self.parse_group()
        if kind == TokenKind.IDENTIFIER:
            return self.parse_reference()
        self.expected(self.current(), "a figure", "R02")
        return None

    def parse_limited_figure(self):
        """Parse a figure inside a composition group and track nesting depth; error out when nested too deeply."""
        self.depth = self.depth + 1
        if self.depth > MAX_DEPTH:
            self.error(self.current(), "Composition groups are nested too deeply.", "R03")
            return None
        figure = self.parse_figure()
        self.depth = self.depth - 1
        return figure

    def parse_reference(self):
        """Parse a reference to an element defined earlier (R16); report a semantic error if it was never defined."""
        token, span = self.take(TokenKind.IDENTIFIER, "an element name", "R16")
        if token is None:
            return None
        if token.text not in self.bindings:
            message = "Define element " + repr(token.text) + " before referencing it."
            self.diagnostic = Diagnostic("semantic", message, token.span, "R16")
            return None
        return Reference(span, token.text)

    def parse_group(self):
        """Parse a composition group (R03): operator "(" figure later-items* ")"."""
        operator, operator_span = self.expect_binary_operator()
        if operator is None:
            return None
        self.take(TokenKind.LEFT_PAREN, "an opening parenthesis for the composition group", "R03")
        if self.diagnostic is not None:
            return None
        first = self.parse_limited_figure()
        if self.diagnostic is not None:
            return None
        items = []
        if operator.text == "~":
            second = self.parse_limited_figure()
            if second is None:
                return None
            items.append(GroupItem(second, None, second.span))
            closing_description = "a closing parenthesis after two interpolation figures"
        else:
            while self.current().kind != TokenKind.RIGHT_PAREN and self.current().kind != TokenKind.EOF:
                item = self.parse_item()
                if item is None:
                    return None
                items.append(item)
            closing_description = "a closing parenthesis for the composition group"
        closing, closing_span = self.take(TokenKind.RIGHT_PAREN, closing_description, "R03")
        if closing is None:
            return None
        span = SourceSpan(
            operator_span.start_line,
            operator_span.start_column,
            closing_span.end_line,
            closing_span.end_column,
        )
        return Group(span, operator.text, first, tuple(items))

    def parse_item(self):
        """Parse one later item of a composition group (R04): either an explicit item (op figure) (R05) or just a figure."""
        start = self.current()
        second = self.tokens[self.index + 1]
        if start.kind == TokenKind.LEFT_PAREN and second.kind == TokenKind.OPERATOR:
            self.take(TokenKind.LEFT_PAREN, "an opening parenthesis for the explicit item", "R05")
            if self.diagnostic is not None:
                return None
            operator, _ = self.expect_binary_operator()
            if operator is None:
                return None
            figure = self.parse_limited_figure()
            if figure is None:
                return None
            closing, closing_span = self.take(
                TokenKind.RIGHT_PAREN, "a closing parenthesis for the explicit item", "R05"
            )
            if closing is None:
                return None
            span = SourceSpan(
                start.span.start_line,
                start.span.start_column,
                closing_span.end_line,
                closing_span.end_column,
            )
            return GroupItem(figure, operator.text, span)

        figure = self.parse_figure()
        if figure is None:
            return None
        return GroupItem(figure, None, figure.span)

    def parse_element(self):
        """Parse an element (R06): name, shape parameters, color, and opacity, then record it in the element table."""
        start, _ = self.take(TokenKind.LEFT_PAREN, "an opening parenthesis for the element", "R06")
        if start is None:
            return None
        name, _ = self.take(TokenKind.IDENTIFIER, "an element name", "R17")
        if name is None:
            return None

        if self.current().kind == TokenKind.IDENTIFIER:
            # If another identifier follows the name, a preset such as line/rectangle is being used.
            center, offsets, endpoints = self.parse_preset()
        else:
            # Otherwise it is the "midpoint + vertex sequence" polygon form.
            center = self.parse_coordinate_pair("the center")
            offsets = self.parse_vertex_offsets()
            endpoints = None
        if self.diagnostic is not None:
            return None

        color, _ = self.take(TokenKind.COLOR, "a color", "R19")  # R19: color
        if color is None:
            return None
        opacity = self.parse_number("opacity", "R20")  # R20: opacity
        if self.diagnostic is not None:
            return None
        closing, closing_span = self.take(TokenKind.RIGHT_PAREN, "a closing parenthesis for the element", "R06")
        if closing is None:
            return None
        # Make sure each name is defined only once.
        if name.text in self.bindings:
            message = "Element " + repr(name.text) + " is already defined."
            self.diagnostic = Diagnostic("semantic", message, name.span)
            return None

        span = SourceSpan(
            start.span.start_line,
            start.span.start_column,
            closing_span.end_line,
            closing_span.end_column,
        )
        element = Element(span, name.text, center, tuple(offsets), color.text, opacity, endpoints)
        self.bindings[name.text] = element
        return element

    def parse_preset(self):
        """Parse the shape parameters.

        Read the coordinates and sizes the user gave, hand them to the
        corresponding preset class to compute the vertices, and return
        (center, vertex offsets, endpoints); endpoints is None for presets
        other than line.
        """
        preset, preset_span = self.take(TokenKind.IDENTIFIER, "a shape preset name", "R07")
        if preset is None:
            return None, None, None
        if preset.text not in PRESETS:
            self.diagnostic = Diagnostic(
                "syntax", "A shape preset must be line, rectangle, or equilateral_triangle.", preset.span, "R07"
            )
            return None, None, None

        points = []
        if preset.text == "line":
            start = self.parse_coordinate_pair("the start point")
            if start is None:
                return None, None, None
            end = self.parse_coordinate_pair("the end point")
            if end is None:
                return None, None, None
            points = [start, end]
            sizes = [self.parse_size("line width", "R13")]
        elif preset.text == "rectangle":
            center = self.parse_coordinate_pair("the center")
            if center is None:
                return None, None, None
            points = [center]
            width = self.parse_size("width", "R14")
            height = self.parse_size("height", "R14")
            sizes = [width, height]
        else:
            centroid = self.parse_coordinate_pair("the centroid")
            if centroid is None:
                return None, None, None
            points = [centroid]
            sizes = [self.parse_size("side length", "R15")]
        if self.diagnostic is not None:
            return None, None, None

        center, offsets, endpoints, message = PRESETS[preset.text].build(points, sizes)
        if message is not None:
            self.error(preset, message, "R13")
            return None, None, None

        corners = []
        for offset in offsets:
            corners.append((center.x + offset.x, center.y + offset.y))
        distinct = True
        first = 0
        while first < len(corners):
            second = first + 1
            while second < len(corners):
                if corners[first] == corners[second]:
                    distinct = False
                second = second + 1
            first = first + 1
        finite = True
        for corner in corners:
            if not math.isfinite(corner[0]) or not math.isfinite(corner[1]):
                finite = False
        if len(corners) != len(offsets) or not distinct or not finite:
            self.error(preset, "The preset dimensions or coordinates are outside the supported range.", "R07")
            return None, None, None
        return center, offsets, endpoints

    def parse_size(self, name, rule):
        """Read a size value; widths, heights, line widths, and side lengths must all be positive."""
        token = self.current()
        size = self.parse_number(name, rule)
        if size is None:
            return None
        if size <= 0:
            self.error(token, "The value for " + name + " must be greater than zero.", rule)
            return None
        return size

    def parse_vertex_offsets(self):
        """Parse a vertex sequence (R09)."""
        self.take(TokenKind.LEFT_PAREN, "an opening parenthesis for the vertex list", "R09")
        if self.diagnostic is not None:
            return None
        first = self.parse_coordinate_pair("a vertex offset")  # R12: every vertex is a coordinate pair
        if first is None:
            return None
        offsets = [first]
        while self.current().kind == TokenKind.LEFT_PAREN:
            offset = self.parse_coordinate_pair("a vertex offset")
            if offset is None:
                return None
            offsets.append(offset)
        self.take(TokenKind.RIGHT_PAREN, "a closing parenthesis for the vertex list", "R09")
        if self.diagnostic is not None:
            return None
        return tuple(offsets)

    def parse_coordinate_pair(self, name):
        """Parse a coordinate pair (x y) (R12)."""
        rule = "R12"
        self.take(TokenKind.LEFT_PAREN, "an opening parenthesis for " + name, rule)
        if self.diagnostic is not None:
            return None
        x = self.parse_number("the horizontal component of " + name, rule)
        if x is None:
            return None
        y = self.parse_number("the vertical component of " + name, rule)
        if y is None:
            return None
        self.take(TokenKind.RIGHT_PAREN, "a closing parenthesis for " + name, rule)
        if self.diagnostic is not None:
            return None
        return CoordinatePair(x, y)

    def parse_number(self, name, rule):
        """Read a number and require it to be finite; returns a float."""
        token, _ = self.take(TokenKind.NUMBER, "a number for " + name, rule)
        if token is None:
            return None
        value = float(token.text)
        if not math.isfinite(value):
            self.error(token, "The value for " + name + " is outside the supported numeric range.", rule)
            return None
        return value

    def expect_binary_operator(self):
        """Read a binary operator (R18)."""
        token, span = self.take(TokenKind.OPERATOR, "a binary operator", "R18")
        if token is None:
            return None, None
        for operator in BINARY_OPERATORS:
            if token.text == operator:
                return token, span
        self.expected(token, "a binary operator", "R18")
        return None, None


def parse_source(source):
    """The public entry point: tokenize, then parse, and return a ParseResult (R01)."""
    tokens, diagnostic = tokenize(source)
    if diagnostic is not None:
        return ParseResult(diagnostic=diagnostic)
    parser = Parser()
    root = parser.parse(tokens)
    if parser.diagnostic is not None:
        return ParseResult(diagnostic=parser.diagnostic)
    return ParseResult(root=root, bindings=parser.bindings.copy())
