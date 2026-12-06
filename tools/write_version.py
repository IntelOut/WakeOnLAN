"""Update ``wol_app/_version.py`` with the current version from ``pyproject.toml``.

Run this during CI or as a pre-build step to inject the version:

    python tools/write_version.py
"""

import os
import tomllib


def get_project_root() -> str:
    """Return the absolute path to the project root directory."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_version() -> str:
    """Read the version string from pyproject.toml."""
    pyproject = os.path.join(get_project_root(), "pyproject.toml")
    with open(pyproject, "rb") as f:
        data = tomllib.load(f)
    return data["project"]["version"]


def write_version(version: str) -> None:
    """Write the version string into wol_app/_version.py."""
    version_path = os.path.join(get_project_root(), "wol_app", "_version.py")
    with open(version_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            f'"""Build-time version stamp (auto-generated, do not edit manually).\n'
            f'"""\n'
            f'\n'
            f'__version__ = "{version}"\n'
        )
    print(f"Version {version} written to {version_path}")


if __name__ == "__main__":
    write_version(read_version())
