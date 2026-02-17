"""
Cosmology inference pipeline for DESI DR2 data using Cobaya.

This package provides:
- DESI DR2 data fetching and I/O utilities
- Cobaya likelihoods for DESI DR2 BAO measurements
- FLRW cosmology with parametric metric fluctuation extensions
- Theory wrappers for CAMB/CLASS integration
- CLI entrypoint for running inferences
"""

from .desi_dr2_fetch import (
    fetch_all,
    DESI_DR2_VERSION,
    DEFAULT_CACHE_DIR,
)
from .desi_dr2_io import (
    DataVector,
    Covariance,
    Binning,
    load_desi_bao_data,
    load_desi_covariance,
)
from .run_cobaya import main as run_cobaya_main

__all__ = [
    # Data fetching
    "fetch_all",
    "DESI_DR2_VERSION",
    "DEFAULT_CACHE_DIR",
    # Data I/O
    "DataVector",
    "Covariance",
    "Binning",
    "load_desi_bao_data",
    "load_desi_covariance",
    # CLI
    "run_cobaya_main",
]

__version__ = "0.1.0"