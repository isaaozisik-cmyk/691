"""Compatibility shim for `astrogate.legacy.gate_scanner_app`.

This file keeps old imports and `uvicorn portal_app:APP` working while the
actual implementation lives in the modular `astrogate` package.
"""
from __future__ import annotations

import importlib as _importlib
import sys as _sys

_module = _importlib.import_module("astrogate.legacy.gate_scanner_app")
_sys.modules[__name__] = _module
