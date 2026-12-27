"""Wake-on-LAN configuration constants.

Version resolution chain (in order):
  1. ``wol_app._version.__version__`` (build-time injected)
  2. ``importlib.metadata.version("wol_app")`` (installed package)
  3. ``0.8.1`` (hardcoded fallback)
"""

import logging
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _pkg_version

logger = logging.getLogger(__name__)

_FALLBACK_VERSION = "0.8.1"

VERSION: str

try:
    from wol_app._version import __version__ as _build_version

    VERSION = _build_version
except (ImportError, AttributeError):
    try:
        VERSION = _pkg_version("wol_app")
    except PackageNotFoundError:
        logger.warning(
            "Version not found in _version.py or installed package, "
            "using fallback %s",
            _FALLBACK_VERSION,
        )
        VERSION = _FALLBACK_VERSION
