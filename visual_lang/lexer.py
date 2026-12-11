"""Lexing: split the source into typed words (tokens) and remember where each one is."""

from dataclasses import dataclass

from .diagnostics import Diagnostic, SourceSpan

# Binary operators (R18).
BINARY_OPERATORS = ["+", "-", "*", "/", ">", "&", "\\", "^", "~"]

HEX_DIGITS = "0123456789abcdefABCDEF"
DIGITS = "0123456789"


def is_space(char):
    """True if the character is whitespace (space, tab, newline, and so on)."""
    return char in " \t\n\r\f\v"


def is_word_start(char):
    """True if a word may start with this character."""
    return char.isalpha() or char == "_"


def is_word_part(char):
    """True if a word may contain this character: a letter, a digit, or an underscore."""
    return char.isalnum() or char == "_"


def is_number(text):
    """True if the whole text is a valid number such as -1, .5, 2., or 1e-3 (optional sign).

    Checks character by character: integer part, decimal point, fraction part,
    exponent part. Returns False if any part is invalid.
    """
    position = 0
    if position < len(text):
        if text[position] == "+" or text[position] == "-":
            position = position + 1
    integer_digits = 0
    while position < len(text) and text[position] in DIGITS:
        position = position + 1
        integer_digits = integer_digits + 1
    fraction_digits = 0
    if position < len(text) and text[position] == ".":
        position = position + 1
        while position < len(text) and text[position] in DIGITS:
            position = position + 1
            fraction_digits = fraction_digits + 1
    if integer_digits == 0 and fraction_digits == 0:
        return False
    if position < len(text):
        if text[position] == "e" or text[position] == "E":
            position = position + 1
            if position < len(text):
                if text[position] == "+" or text[position] == "-":
                    position = position + 1
            exponent_digits = 0
            while position < len(text) and text[position] in DIGITS:
                position = position + 1
                exponent_digits = exponent_digits + 1
            if exponent_digits == 0:
                return False
    return position == len(text)


def is_identifier(text):
    """True if the whole text is a valid identifier."""
    if len(text) == 0:
        return False
    if not is_word_start(text[0]):
        return False
    for char in text[1:]:
        if not is_word_part(char):
            return False
    return True


def is_color(text):
    """True if the whole text is a valid color (R19): # followed by exactly 6 hexadecimal digits."""
    if len(text) != 7 or text[0] != "#":
        return False
    for char in text[1:]:
        if char not in HEX_DIGITS:
            return False
    return True


@dataclass
class Token:
    """A token: category (kind), original text (text), and position in the source (span)."""

    kind: str
    text: str
    span: SourceSpan


class TokenKind:
    """The values Token.kind can take."""

    LEFT_PAREN = "("
    RIGHT_PAREN = ")"
    OPERATOR = "operator"
    IDENTIFIER = "identifier"
    NUMBER = "number"
    COLOR = "color"
    EOF = "eof"


def classify(text, span):
    """Decide which kind of token a piece of text is.

    Returns (kind, None) on success; returns (None, error) if it is not recognized.
    """
    if text == "(":
        return TokenKind.LEFT_PAREN, None
    if text == ")":
        return TokenKind.RIGHT_PAREN, None
    for operator in BINARY_OPERATORS:
        if text == operator:
            return TokenKind.OPERATOR, None
    if is_number(text):
        return TokenKind.NUMBER, None
    if is_color(text):
        return TokenKind.COLOR, None
    if is_identifier(text):
        return TokenKind.IDENTIFIER, None

    message = "Unrecognized token " + repr(text) + "."
    return None, Diagnostic("lexical", message, span)


class BaseLexer:
    """Wrap a piece of text into a Token."""

    def token(self, text, span):
        """Create the Token produced by this lexer."""
        return Token(self.kind, text, span)


class WordLexer(BaseLexer):
    """Treat a run of non-whitespace, non-parenthesis characters as one word, then classify it."""

    kind = "word"

    def next_length(self, source, index):
        """How many characters the word starting at index takes up."""
        end = index + 1
        while end < len(source):
            char = source[end]
            if is_space(char) or char == "(" or char == ")":
                break
            end = end + 1
        return end - index


class ParenLexer(BaseLexer):
    """A parenthesis is a word by itself and is always 1 character long."""

    def next_length(self, source, index):
        """A parenthesis is always exactly one character."""
        return 1


def tokenize(source):
    """Split the whole source into a list of tokens.
    """
    lexer = WordLexer()
    tokens = []
    line = 1
    column = 1
    index = 0
    while index < len(source):
        char = source[index]

        # Newline: line number goes up by one and the column resets to 1.
        if char == "\r" or char == "\n":
            if char == "\r" and index + 1 < len(source) and source[index + 1] == "\n":
                index = index + 1
            line = line + 1
            column = 1
            index = index + 1
            continue

        # Skip spaces and tabs.
        if char == " " or char == "\t":
            index = index + 1
            column = column + 1
            continue

        if char == "(" or char == ")":
            lexer = ParenLexer()
            length = lexer.next_length(source, index)
        else:
            lexer = WordLexer()
            length = lexer.next_length(source, index)

        text = source[index:index + length]
        span = SourceSpan(line, column, line, column + length)
        column = span.end_column
        index = index + length

        if char == "(":
            tokens.append(Token(TokenKind.LEFT_PAREN, text, span))
            continue
        if char == ")":
            tokens.append(Token(TokenKind.RIGHT_PAREN, text, span))
            continue

        # Other words are passed to classify to decide number, color, identifier, or operator.
        kind, diagnostic = classify(text, span)
        if diagnostic is not None:
            return None, diagnostic
        tokens.append(Token(kind, text, span))

    # End-of-input marker.
    tokens.append(Token(TokenKind.EOF, "", SourceSpan(line, column, line, column)))
    return tokens, None
