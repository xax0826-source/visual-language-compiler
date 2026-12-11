"""How error information is recorded.

Records where the error is located in the text,
the error's phase (lexical / syntax / semantic),
and which grammar rule was violated.
"""

from dataclasses import dataclass


@dataclass
class SourceSpan:
    """A range of positions in the source.

    Line and column numbers start at 1; a single-character span runs from
    (line, col) to (line, col + 1).
    """

    start_line: int
    start_column: int
    end_line: int
    end_column: int


@dataclass
class Diagnostic:
    """An error message: phase, explanation, error location, and the violated rule number."""

    phase: str
    message: str
    span: SourceSpan
    rule: str = None

    def describe(self):
        """text for print"""
        text = self.message
        if self.rule is not None:
            text = self.rule + " - " + text
        return text + " (line " + str(self.span.start_line) + ", column " + str(self.span.start_column) + ")"
