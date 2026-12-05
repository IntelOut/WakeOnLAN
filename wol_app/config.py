"""Wake-on-LAN configuration constants.

Version is read from ``pyproject.toml`` at runtime to ensure a single
source of truth.
"""

import logging
import os
import tomllib

logger = logging.getLogger(__name__)

_APP_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PYPROJECT = os.path.join(_APP_ROOT, "pyproject.toml")

#: Version used when ``pyproject.toml`` cannot be read (keep in sync with it).
_FALLBACK_VERSION = "0.6.1"

VERSION: str

try:
    with open(_PYPROJECT, encoding="utf-8") as f:
        content = f.read()
    data = tomllib.loads(content)
    VERSION = data["project"]["version"]
except (FileNotFoundError, PermissionError, tomllib.TOMLDecodeError) as exc:
    logger.warning("Failed to read version from pyproject.toml: %s", exc)
    VERSION = _FALLBACK_VERSION
except Exception as exc:
    logger.exception("Unexpected error reading version: %s", exc)
    VERSION = _FALLBACK_VERSION
