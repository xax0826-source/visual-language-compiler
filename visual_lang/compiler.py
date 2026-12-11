"""The compiler: parse the source, then hand the syntax tree to the selected compiler package for checking."""

from dataclasses import dataclass

from .parser import parse_source
from .syntax_tree import ParseResult


@dataclass
class CompilationResult:
    """The result of one check: which package, whether it passed, the reason, and the parse result."""

    package: str
    passed: bool
    reason: str
    parsed: ParseResult


class CompilerPackage:
    """Base class of a compiler package."""

    name = "unnamed"

    def validate(self, program):
        """Check a syntax tree and return (passed, reason for failure)."""
        return False, "This package has no validation."


_COMPILER_PACKAGES = []


def register_package(package):
    """Register a compiler package."""
    _COMPILER_PACKAGES.append(package)


def all_packages():
    """Return all registered compiler packages."""
    return _COMPILER_PACKAGES


def compile_source(source, package):
    """Check a piece of source (R01); once parsing succeeds, hand it to the compiler package."""
    program = parse_source(source)
    if program.diagnostic is not None:
        return CompilationResult(package.name, False, program.diagnostic.message, program)

    passed, reason = package.validate(program)
    return CompilationResult(package.name, passed, reason, program)
