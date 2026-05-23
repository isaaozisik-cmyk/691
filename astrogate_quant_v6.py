"""Compatibility shim for `astrogate.legacy.astrogate_quant_v6`.

This file keeps old imports and `uvicorn portal_app:APP` working while the
actual implementation lives in the modular `astrogate` package.
"""
from __future__ import annotations

import importlib as _importlib
import sys as _sys

_module = _importlib.import_module("astrogate.legacy.astrogate_quant_v6")
_sys.modules[__name__] = _module
