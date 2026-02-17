"""
Cobaya likelihood for DESI DR2 BAO measurements.

This implements a Cobaya Likelihood class for fitting DESI DR2 BAO data,
including support for metric fluctuation extensions to FLRW.
"""

import numpy as np
from typing import Optional, Dict, Any
from pathlib import Path
import sys

# Ensure the parent cosmology package is importable
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from cobaya.likelihood import Likelihood
    HAS_COBAYA = True
except ImportError:
    HAS_COBAYA = False
    Likelihood = object

from ..desi_dr2_io import (
    DataVector,
    Covariance,
    load_desi_bao_dataset,
    validate_consistency,
)


class DesiDR2BAO(Likelihood if HAS_COBAYA else object):
    """
    Cobaya likelihood for DESI DR2 BAO measurements (single tracer).

    This likelihood computes:
    - DM_RD(z) = D_M(z) / r_d  (comoving angular diameter distance / sound horizon)
    - DH_RD(z) = c * H(z)^-1 / r_d  (Hubble distance / sound horizon)

    With optional parametric metric fluctuation extensions.
    """

    # Configuration options
    data_dir: Optional[str] = None
    use_mock: bool = False
    cache_dir: Optional[str] = None

    # Metric fluctuation parameters (optional extensions)
    enable_metric_fluctuations: bool = False
    epsilon_dm: float = 0.0  # Distance fluctuation amplitude
    epsilon_dh: float = 0.0  # Hubble fluctuation amplitude
    power_dm: int = 0  # redshift power for distance fluctuations (0=const, 1=linear)
    power_dh: int = 0  # redshift power for Hubble fluctuations (0=const, 1=linear)

    def __init__(self, *args, **kwargs):
        """Initialize the DESI DR2 BAO likelihood."""
        if not HAS_COBAYA:
            raise ImportError(
                "Cobaya is required: pip install cobaya. "
                "Alternatively, use this module standalone for data loading."
            )

        if hasattr(super(), "__init__"):
            super().__init__(*args, **kwargs)

        self.data: Optional[DataVector] = None
        self.cov: Optional[Covariance] = None
        self.metadata: Optional[Dict[str, Any]] = None
        self.cholesky: Optional[np.ndarray] = None
        self.inv_cov: Optional[np.ndarray] = None

        self._load_data()

    def _load_data(self):
        """Load DESI DR2 BAO data and precompute covariance decomposition."""
        if self.data_dir is None:
            raise ValueError("data_dir must be specified in likelihood config")

        data_path = Path(self.data_dir)

        if self.use_mock:
            self.log.info("Using mock DESI DR2 data")
        else:
            self.log.info(f"Loading DESI DR2 data from {data_path}")

        try:
            self.data, self.cov, self.metadata = load_desi_bao_dataset(
                data_path, use_mock=self.use_mock
            )
        except FileNotFoundError as e:
            self.log.error(f"Failed to load DESI data: {e}")
            raise

        validate_consistency(self.data, self.cov)

        # Precompute Cholesky decomposition for efficient likelihood evaluation
        self.cholesky = self.cov.cholesky()
        self.inv_cov = self.cov.inverse()

        self.log.info(f"Loaded {len(self.data.z_eff)} redshift bins")
        self.log.info(f"Observables: {self.data.observables}")
        self.log.info(f"Data dimension: {len(self.data.values)}")
        self.log.info(f"Metric fluctuations enabled: {self.enable_metric_fluctuations}")

    def get_requirements(self):
        """Return requirements from the theory provider."""
        # We need derived quantities from the theory code
        reqs = {
            'DM_rd': {'z': self.data.z_eff},  # D_M(z) / r_d
            'DH_rd': {'z': self.data.z_eff},  # Hubble distance / r_d
        }
        return reqs

    def _apply_metric_fluctuations(
        self,
        dm_rd_pred: np.ndarray,
        dh_rd_pred: np.ndarray,
    ) -> tuple[np.ndarray, np.ndarray]:
        """
        Apply parametric metric fluctuations to FLRW predictions.

        We model:
        - DM_RD(z) -> DM_RD(z) * (1 + epsilon_dm * f(z))
        - DH_RD(z) -> DH_RD(z) * (1 + epsilon_dh * g(z))

        where f(z) and g(z) are simple redshift-dependent basis functions.

        Args:
            dm_rd_pred: Predicted D_M / r_d values
            dh_rd_pred: Predicted Hubble distance / r_d values

        Returns:
            Modified predictions with metric fluctuations
        """
        if not self.enable_metric_fluctuations:
            return dm_rd_pred, dh_rd_pred

        # Get parameter values (these come from Cobaya's sampling)
        eps_dm = self.params.get('epsilon_dm', 0.0)
        eps_dh = self.params.get('epsilon_dh', 0.0)

        # Redshift-dependent basis functions
        # For power=0: f(z) = 1 (constant modulation)
        # For power=1: f(z) = (z - z0) / z0 (linear modulation around mean)
        z0 = np.mean(self.data.z_eff)

        if self.power_dm == 0:
            f_z = np.ones_like(self.data.z_eff)
        elif self.power_dm == 1:
            f_z = (self.data.z_eff - z0) / z0
        else:
            # General power law: ((z/z0) - 1)^p
            f_z = ((self.data.z_eff / z0) - 1) ** self.power_dm

        if self.power_dh == 0:
            g_z = np.ones_like(self.data.z_eff)
        elif self.power_dh == 1:
            g_z = (self.data.z_eff - z0) / z0
        else:
            g_z = ((self.data.z_eff / z0) - 1) ** self.power_dh

        # Apply modulations
        dm_rd_mod = dm_rd_pred * (1.0 + eps_dm * f_z)
        dh_rd_mod = dh_rd_pred * (1.0 + eps_dh * g_z)

        return dm_rd_mod, dh_rd_mod

    def logp(self, **params_values):
        """
        Compute log-likelihood for given parameters.

        Args:
            **params_values: Dictionary of parameter values from sampler

        Returns:
            Log-likelihood value
        """
        # Store current parameter values for use in _apply_metric_fluctuations
        self.params = params_values

        # Get theory predictions from the theory provider
        # The provider computes DM_rd and DH_rd at our redshift bins
        theory = self.provider.get_DM_rd()
        dm_rd_pred = theory['DM_rd']

        theory = self.provider.get_DH_rd()
        dh_rd_pred = theory['DH_rd']

        # Apply metric fluctuations if enabled
        dm_rd_pred, dh_rd_pred = self._apply_metric_fluctuations(dm_rd_pred, dh_rd_pred)

        # Interleave predictions to match data layout: [DM(z1), DH(z1), DM(z2), DH(z2), ...]
        pred = np.stack([dm_rd_pred, dh_rd_pred], axis=1).flatten()

        # Compute residuals
        residual = self.data.values - pred

        # Compute log-likelihood: -0.5 * (d - th)^T C^{-1} (d - th)
        # Use Cholesky for numerical stability
        # Solve L x = residual, then loglike = -0.5 * ||x||^2
        x = np.linalg.solve(self.cholesky, residual)
        loglike = -0.5 * np.dot(x, x)

        return loglike


# Standalone usage for testing (without Cobaya)
def evaluate_likelihood_standalone(
    params: Dict[str, float],
    data: DataVector,
    cov: Covariance,
    dm_rd_pred: np.ndarray,
    dh_rd_pred: np.ndarray,
    enable_metric_fluctuations: bool = False,
    power_dm: int = 0,
    power_dh: int = 0,
) -> float:
    """
    Evaluate DESI BAO likelihood without Cobaya (useful for testing).

    Args:
        params: Dictionary of parameter values
        data: DataVector with measurements
        cov: Covariance matrix
        dm_rd_pred: Predicted D_M / r_d values
        dh_rd_pred: Predicted Hubble distance / r_d values
        enable_metric_fluctuations: Apply metric fluctuation modulations
        power_dm: Power for distance fluctuation redshift dependence
        power_dh: Power for Hubble fluctuation redshift dependence

    Returns:
        Log-likelihood value
    """
    # Apply metric fluctuations if enabled
    if enable_metric_fluctuations:
        eps_dm = params.get('epsilon_dm', 0.0)
        eps_dh = params.get('epsilon_dh', 0.0)

        z0 = np.mean(data.z_eff)

        if power_dm == 0:
            f_z = np.ones_like(data.z_eff)
        elif power_dm == 1:
            f_z = (data.z_eff - z0) / z0
        else:
            f_z = ((data.z_eff / z0) - 1) ** power_dm

        if power_dh == 0:
            g_z = np.ones_like(data.z_eff)
        elif power_dh == 1:
            g_z = (data.z_eff - z0) / z0
        else:
            g_z = ((data.z_eff / z0) - 1) ** power_dh

        dm_rd_pred = dm_rd_pred * (1.0 + eps_dm * f_z)
        dh_rd_pred = dh_rd_pred * (1.0 + eps_dh * g_z)

    # Interleave predictions
    pred = np.stack([dm_rd_pred, dh_rd_pred], axis=1).flatten()

    # Compute log-likelihood
    residual = data.values - pred
    cholesky = cov.cholesky()
    x = np.linalg.solve(cholesky, residual)
    loglike = -0.5 * np.dot(x, x)

    return loglike


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test DESI DR2 BAO likelihood")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path.home() / ".cache" / "desi_dr2",
        help="Directory containing DESI DR2 files",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use mock data",
    )

    args = parser.parse_args()

    try:
        # Load data
        data, cov, metadata = load_desi_bao_dataset(args.data_dir, args.mock)

        print("=" * 60)
        print("Standalone Likelihood Test")
        print("=" * 60)

        # Test with some mock predictions
        n_bins = len(data.z_eff)
        dm_pred = np.ones(n_bins) * 10.0
        dh_pred = np.ones(n_bins) * 20.0

        # Test 1: Basic FLRW model (no metric fluctuations)
        params = {}
        loglike_basic = evaluate_likelihood_standalone(
            params, data, cov, dm_pred, dh_pred,
            enable_metric_fluctuations=False
        )
        print(f"\nBasic FLRW log-likelihood: {loglike_basic:.3f}")

        # Test 2: With metric fluctuations (constant modulation)
        params = {'epsilon_dm': 0.05, 'epsilon_dh': -0.03}
        loglike_fluct = evaluate_likelihood_standalone(
            params, data, cov, dm_pred, dh_pred,
            enable_metric_fluctuations=True,
            power_dm=0,
            power_dh=0
        )
        print(f"With metric fluctuations log-likelihood: {loglike_fluct:.3f}")

        # Test 3: With metric fluctuations (linear redshift dependence)
        params = {'epsilon_dm': 0.1, 'epsilon_dh': -0.05}
        loglike_linear = evaluate_likelihood_standalone(
            params, data, cov, dm_pred, dh_pred,
            enable_metric_fluctuations=True,
            power_dm=1,
            power_dh=1
        )
        print(f"With redshift-dependent fluctuations log-likelihood: {loglike_linear:.3f}")

        print("\n✓ Standalone test passed")

    except Exception as e:
        print(f"Error: {e}")
        print("\nHint: Run 'python -m src.cosmology.desi_dr2_fetch --mock' to create mock data")