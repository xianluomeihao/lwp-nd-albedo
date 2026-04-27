#!/usr/bin/env python
"""
Deprecated compatibility shim for the TIC shortwave radiative-bias demo.

Use ``compute_tic_swrf_bias.py`` for the canonical implementation.
"""

from __future__ import annotations

import warnings

warnings.warn(
    "compute_irfaci.py is deprecated; use compute_tic_swrf_bias.py instead.",
    DeprecationWarning,
    stacklevel=2,
)

from compute_tic_swrf_bias import *  # noqa: F401,F403
from compute_tic_swrf_bias import main


if __name__ == "__main__":
    raise SystemExit(main())
