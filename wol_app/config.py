"""Wake-on-LAN configuration constants.

Version is read from ``pyproject.toml`` at runtime to ensure a single
source of truth.
"""

import os

_APP_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PYPROJECT = os.path.join(_APP_ROOT, "pyproject.toml")

VERSION: str

try:
    with open(_PYPROJECT, encoding="utf-8") as f:
        content = f.read()
    import tomllib
    data = tomllib.loads(content)
    VERSION = data["project"]["version"]
except Exception:
    VERSION = "0.2.0"
