"""The interactive flow: choose a compiler package, enter source, check it, then choose a layer and print it."""

import sys

from .compiler import compile_source
from .parser import parse_source
from .layers import split_layers


class CheckSession:
    """One complete checking session."""

    def __init__(self, packages):
        self.packages = packages

    def choose_package(self):
        """Ask the user which compiler package to use; entering "0" checks syntax only."""
        choices = ", ".join(list(self.packages) + ["0 for syntax only"])
        while True:
            prompt = "Please select a compiler package to use (" + choices + "):\n"
            selected = input_or_none(prompt)
            if selected is None:
                return None
            selected = selected.strip()
            # Ask again if the choice is wrong.
            if selected == "0" or selected in self.packages:
                return selected
            print("Error: Choose a listed compiler package or enter 0.")

    def choose_layer(self, layered):
        """Ask the user to choose a layer, then print that layer's source."""
        levels = {}
        for level in sorted(layered.ranges):
            levels[str(level)] = level
        layer_choices = ", ".join(levels)
        while True:
            choice = input_or_none("Please select a layer (" + layer_choices + "):\n")
            if choice is None:
                return False
            choice = choice.strip()
            if choice in levels:
                print(layered.text_at(levels[choice]))  
                return True
            print("Error: Enter one of the listed layer numbers.")

    def read_source(self):
        """Read source line by line until the user types end on a line by itself."""
        print("Please enter the source text to check (type end on a line by itself when finished):")
        lines = []
        while True:
            line = input_or_none("")
            if line is None:
                return None
            if line.strip() == "end":
                return lines
            lines.append(line)



    def check(self, selected, layered):
        """Check with the selected package; on success let the user choose a layer, otherwise print the error reason."""
        if selected == "0":
            parsed = parse_source(layered.plain)
            if parsed.diagnostic is not None:
                print_error(parsed.diagnostic)
                return
        else:
            result = compile_source(layered.plain, self.packages[selected])
            if not result.passed:
                diagnostic = result.parsed.diagnostic
                if diagnostic is not None:
                    print_error(diagnostic)
                else:
                    print("Error: " + result.reason)
                return

        if self.choose_layer(layered) is False:
            print("\nError: Input ended.")

    def run(self):
        """Start one check."""
        selected = self.choose_package()
        if selected is None:
            print("\nError: Input ended.")
            return
        lines = self.read_source()
        if lines is None:
            print("\nError: Input ended.")
            return
        # First split into layers by {}; report an error if {} are not paired.
        layered, diagnostic = split_layers("\n".join(lines))
        if layered is None:
            print_error(diagnostic)
            return
        self.check(selected, layered)


def print_error(diagnostic):
    """Print an error: Error: rule number - reason (line, column)."""
    print("Error: " + diagnostic.describe())


def input_or_none(prompt):
    """Check whether the input has ended."""
    print(prompt, end="", flush=True)
    line = sys.stdin.readline()
    if line == "":
        return None
    return line.rstrip("\n").rstrip("\r")
