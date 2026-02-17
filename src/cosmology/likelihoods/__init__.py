"""
Cobaya likelihoods for DESI DR2 data.

This package provides Cobaya Likelihood implementations for fitting
DESI DR2 cosmological data.
"""

from .desi_dr2_bao import DesiDR2BAO

__all__ = ['DesiDR2BAO']