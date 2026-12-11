"""main"""

from .compiler import all_packages, register_package
from .compiler_packages.cube import CubePackage
from .interactive import CheckSession


def main():
    """Register the "cube check" package, then start the checking flow."""
    register_package(CubePackage())
    packages = {}
    for package in all_packages():
        packages[package.name] = package
    CheckSession(packages).run()


if __name__ == "__main__":
    main()
