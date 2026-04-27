#!/usr/bin/env python
"""
Deprecated compatibility shim for the 2007 TIC shortwave radiative-bias plots.

Use ``plot_tic_swrf_bias_2007_figures.py`` for the canonical implementation.
"""

from __future__ import annotations

import warnings

warnings.warn(
    "plot_irfaci_demo_2007_figures.py is deprecated; use plot_tic_swrf_bias_2007_figures.py instead.",
    DeprecationWarning,
    stacklevel=2,
)

from plot_tic_swrf_bias_2007_figures import *  # noqa: F401,F403
from plot_tic_swrf_bias_2007_figures import main


if __name__ == "__main__":
    raise SystemExit(main())
