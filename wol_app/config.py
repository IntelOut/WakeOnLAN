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

# Replace with a permanent hosted URL before store publication.
PRIVACY_POLICY_URL = "https://github.com/IntelOut/WakeOnLAN/blob/main/PRIVACY_POLICY.md"

VERSION: str

try:
    with open(_PYPROJECT, encoding="utf-8") as f:
        content = f.read()
    data = tomllib.loads(content)
    VERSION = data["project"]["version"]
except (FileNotFoundError, PermissionError, tomllib.TOMLDecodeError) as exc:
    logger.warning("Failed to read version from pyproject.toml: %s", exc)
    VERSION = "0.7.0"
except Exception as exc:
    logger.exception("Unexpected error reading version: %s", exc)
    VERSION = "0.7.0"
