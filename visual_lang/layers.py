"""Split the source into layers by braces (R21).

The outermost text is layer 0; every pair of braces {} moves the content
inside one layer deeper. To keep line and column numbers unchanged, braces
are replaced by spaces, so the text length stays the same.
"""

from dataclasses import dataclass

from .diagnostics import Diagnostic, SourceSpan


@dataclass
class LayeredSource:
    """The result of splitting: original text, brace-free text, and the text range of each layer."""

    original: str
    plain: str
    ranges: dict

    def text_at(self, level):
        """Take the source text of one layer, for printing when the user selects a layer."""
        pieces = []
        cursor = 0
        for start, end in self.ranges[level]:
            # Replace the parts that do not belong to this layer with spaces.
            pieces.append(hidden_spaces(self.original[cursor:start]))
            pieces.append(self.original[start:end])
            cursor = end
        # Drop empty lines and trailing spaces.
        kept = []
        for line in "".join(pieces).splitlines():
            if line.strip():
                kept.append(line.rstrip())
        return "\n".join(kept)


def hidden_spaces(text):
    """Replace every visible character with a space, keeping whitespace such as newlines and tabs."""
    result = ""
    for char in text:
        if char == "\n" or char == "\r" or char == "\t" or char == " ":
            result = result + char
        else:
            result = result + " "
    return result


def only_space(text):
    """True if the text contains only whitespace."""
    for char in text:
        if char != " " and char != "\t" and char != "\n" and char != "\r":
            return False
    return True


def first_brace(source, start):
    """Find the first brace at or after start; return -1 when there is none."""
    index = start
    while index < len(source):
        if source[index] == "{" or source[index] == "}":
            return index
        index = index + 1
    return -1


def line_and_column(source, index):
    """Compute the line and column (both starting at 1) of position index."""
    line = 1
    column = 1
    position = 0
    while position < index:
        if source[position] == "\n":
            line = line + 1
            column = 1
        else:
            column = column + 1
        position = position + 1
    return line, column


def split_layers(source):
    """Scan the source and put the content into layers by brace depth (R21).

    Returns (LayeredSource, None) on success.
    """
    openings = []  # opening braces that are not closed yet
    ranges = {}  # text range of each layer: {layer number: [(start, end), ...]}
    cursor = 0
    index = first_brace(source, 0)
    while index >= 0:
        depth = len(openings)  
        if not only_space(source[cursor:index]):
            if depth not in ranges:
                ranges[depth] = []
            ranges[depth].append((cursor, index))
        if source[index] == "{":
            openings.append(index)
        else:
            if openings:
                openings.pop()
            else:
                # More closing braces than opening braces.
                line, column = line_and_column(source, index)
                span = SourceSpan(line, column, line, column + 1)
                return None, Diagnostic("syntax", "Closing brace } has no matching opening brace.", span, "R21")
        cursor = index + 1
        index = first_brace(source, cursor)

    # More opening braces than closing braces.
    if openings:
        line, column = line_and_column(source, openings[-1])
        span = SourceSpan(line, column, line, column + 1)
        return None, Diagnostic("syntax", "Opening brace { has no matching closing brace.", span, "R21")

    if not only_space(source[cursor:]):
        if 0 not in ranges:
            ranges[0] = []
        ranges[0].append((cursor, len(source)))

    # The text handed to the lexer.
    plain = source.replace("{", " ").replace("}", " ")
    return LayeredSource(source, plain, ranges), None
