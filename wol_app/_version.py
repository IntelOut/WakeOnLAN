"""Build-time version stamp (auto-generated, do not edit manually).

This file is automatically updated during ``flet build`` or CI builds
via the ``tools/write_version.py`` script.

Fallback chain used at runtime:
  wol_app._version.__version__
  → importlib.metadata.version("wol_app")
  → "0.7.3" (hardcoded fallback)
"""

__version__ = "0.7.3"
