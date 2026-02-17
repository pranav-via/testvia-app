"""
Plotting package for multi-type Matplotlib dashboards.
"""

from .dashboard import render_dashboard
from .input_adapters import load_data

__all__ = ["render_dashboard", "load_data"]