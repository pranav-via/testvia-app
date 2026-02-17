"""
DESI DR2 data I/O module.

This module handles loading and parsing DESI DR2 data products
(FITS tables, ASCII, JSON) into standardized in-memory data structures.
"""

import numpy as np
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, List, Dict, Any
import warnings

try:
    from astropy.io import fits
    HAS_ASTROPY = True
except ImportError:
    HAS_ASTROPY = False


@dataclass
class DataVector:
    """Standardized data vector container."""
    z_eff: np.ndarray  # Effective redshift for each bin
    values: np.ndarray  # Measured values
    errors: np.ndarray  # Statistical errors
    observables: List[str]  # Names of observables (e.g., ['DM_RD', 'DH_RD'])

    def __post_init__(self):
        """Validate dimensions."""
        n_bins = len(self.z_eff)
        if len(self.observables) * n_bins != len(self.values):
            raise ValueError(
                f"Dimension mismatch: {len(self.observables)} observables "
                f"× {n_bins} bins = {len(self.observables) * n_bins} expected, "
                f"got {len(self.values)} values"
            )


@dataclass
class Covariance:
    """Covariance matrix container."""
    matrix: np.ndarray
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate covariance matrix."""
        if not np.allclose(self.matrix, self.matrix.T):
            warnings.warn("Covariance matrix is not symmetric", RuntimeWarning)

        # Check for negative eigenvalues (small ones OK due to numerical noise)
        eigvals = np.linalg.eigvalsh(self.matrix)
        if np.any(eigvals < -1e-10):
            warnings.warn(
                f"Covariance has negative eigenvalues: min={eigvals.min():.3e}",
                RuntimeWarning
            )

    def inverse(self) -> np.ndarray:
        """Return inverse covariance matrix with caching."""
        return np.linalg.inv(self.matrix)

    def cholesky(self) -> np.ndarray:
        """Return Cholesky decomposition L where C = L L^T."""
        # Add small regularization if needed
        C_reg = self.matrix.copy()
        n_reg = 0
        while True:
            try:
                L = np.linalg.cholesky(C_reg)
                if n_reg > 0:
                    warnings.warn(
                        f"Added {n_reg} regularization to covariance", RuntimeWarning
                    )
                return L
            except np.linalg.LinAlgError:
                n_reg += 1
                C_reg += np.eye(len(C_reg)) * (10 ** (-n_reg) * np.trace(C_reg))


@dataclass
class Binning:
    """Binning information for data vector."""
    z_min: np.ndarray
    z_max: np.ndarray
    z_eff: np.ndarray
    n_bins: int = field(init=False)

    def __post_init__(self):
        self.n_bins = len(self.z_eff)


def load_desi_bao_data(filepath: Path) -> DataVector:
    """
    Load DESI DR2 BAO data vector from FITS file.

    Expected FITS structure:
    - Extension 'BAO_DATA' with columns: Z, DM_RD, DH_RD, DM_RD_ERR, DH_RD_ERR

    Args:
        filepath: Path to FITS file

    Returns:
        DataVector object
    """
    if not HAS_ASTROPY:
        raise ImportError("astropy is required: pip install astropy")

    if not filepath.exists():
        raise FileNotFoundError(f"Data file not found: {filepath}")

    with fits.open(filepath) as hdul:
        data_ext = hdul['BAO_DATA'].data

        z_eff = data_ext['Z']
        dm_rd = data_ext['DM_RD']
        dh_rd = data_ext['DH_RD']
        dm_rd_err = data_ext['DM_RD_ERR']
        dh_rd_err = data_ext['DH_RD_ERR']

        # Concatenate observables: [DM_rd(z1), DH_rd(z1), DM_rd(z2), DH_rd(z2), ...]
        values = np.stack([dm_rd, dh_rd], axis=1).flatten()
        errors = np.stack([dm_rd_err, dh_rd_err], axis=1).flatten()

    return DataVector(
        z_eff=z_eff,
        values=values,
        errors=errors,
        observables=['DM_RD', 'DH_RD'],
    )


def load_desi_covariance(filepath: Path) -> Covariance:
    """
    Load DESI DR2 covariance matrix from FITS file.

    Expected FITS structure:
    - Extension 'COVARIANCE' with a 2D image (covariance matrix)

    Args:
        filepath: Path to FITS file

    Returns:
        Covariance object
    """
    if not HAS_ASTROPY:
        raise ImportError("astropy is required: pip install astropy")

    if not filepath.exists():
        raise FileNotFoundError(f"Covariance file not found: {filepath}")

    with fits.open(filepath) as hdul:
        cov_matrix = hdul['COVARIANCE'].data

    return Covariance(matrix=cov_matrix)


def load_desi_metadata(filepath: Path) -> Dict[str, Any]:
    """
    Load DESI DR2 metadata from YAML file.

    Args:
        filepath: Path to YAML file

    Returns:
        Dictionary with metadata
    """
    try:
        import yaml
    except ImportError:
        raise ImportError("PyYAML is required: pip install pyyaml")

    if not filepath.exists():
        raise FileNotFoundError(f"Metadata file not found: {filepath}")

    with open(filepath, 'r') as f:
        metadata = yaml.safe_load(f)

    return metadata


def load_desi_window_function(filepath: Path) -> Optional[np.ndarray]:
    """
    Load DESI DR2 window function from FITS file.

    This is used for full-shape likelihoods.

    Args:
        filepath: Path to FITS file

    Returns:
        Window function array (or None if not available)
    """
    if not HAS_ASTROPY:
        raise ImportError("astropy is required: pip install astropy")

    if not filepath.exists():
        warnings.warn(f"Window function file not found: {filepath}", RuntimeWarning)
        return None

    with fits.open(filepath) as hdul:
        # Assume window function is in first extension
        window = hdul[1].data

    return window


def validate_consistency(
    data: DataVector,
    cov: Covariance,
) -> None:
    """
    Validate that data vector and covariance are consistent.

    Args:
        data: DataVector object
        cov: Covariance object

    Raises:
        ValueError: If dimensions don't match
    """
    expected_dim = len(data.observables) * len(data.z_eff)
    actual_dim = cov.matrix.shape[0]

    if expected_dim != actual_dim:
        raise ValueError(
            f"Dimension mismatch between data ({expected_dim}) "
            f"and covariance ({actual_dim})"
        )

    if cov.matrix.shape[0] != cov.matrix.shape[1]:
        raise ValueError("Covariance matrix must be square")


# Convenience function to load complete DESI DR2 BAO dataset
def load_desi_bao_dataset(
    data_dir: Path,
    use_mock: bool = False,
) -> tuple[DataVector, Covariance, Dict[str, Any]]:
    """
    Load complete DESI DR2 BAO dataset.

    Args:
        data_dir: Directory containing DESI DR2 files
        use_mock: Use mock data files for testing

    Returns:
        Tuple of (data_vector, covariance, metadata)
    """
    if use_mock:
        data_file = data_dir / "desi_dr2_lrg_bao_datavector.fits"
        cov_file = data_dir / "desi_dr2_lrg_bao_covariance.fits"
        meta_file = data_dir / "desi_dr2_bao_metadata.yaml"
    else:
        # Standard file names
        data_file = data_dir / "desi_dr2_lrg_bao_datavector.fits"
        cov_file = data_dir / "desi_dr2_lrg_bao_covariance.fits"
        meta_file = data_dir / "desi_dr2_bao_metadata.yaml"

    data = load_desi_bao_data(data_file)
    cov = load_desi_covariance(cov_file)
    metadata = load_desi_metadata(meta_file)

    validate_consistency(data, cov)

    return data, cov, metadata


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Load and inspect DESI DR2 data")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path.home() / ".cache" / "desi_dr2",
        help="Directory containing DESI DR2 files",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Load mock data files",
    )

    args = parser.parse_args()

    try:
        data, cov, metadata = load_desi_bao_dataset(args.data_dir, args.mock)

        print("=" * 60)
        print("DESI DR2 BAO Data Summary")
        print("=" * 60)
        print(f"\nRedshift bins: {len(data.z_eff)}")
        print(f"  z_eff = {data.z_eff}")
        print(f"\nObservables: {data.observables}")
        print(f"Data points: {len(data.values)}")
        print(f"\nCovariance shape: {cov.matrix.shape}")
        print(f"Covariance condition number: {np.linalg.cond(cov.matrix):.2e}")

        # Print measurements
        print("\n" + "-" * 60)
        print("Measurements:")
        print("-" * 60)
        n_obs = len(data.observables)
        for i, z in enumerate(data.z_eff):
            for j, obs in enumerate(data.observables):
                idx = i * n_obs + j
                print(f"  {obs}(z={z:.2f}) = {data.values[idx]:.3f} ± {data.errors[idx]:.3f}")

    except Exception as e:
        print(f"Error loading data: {e}")
        print("\nHint: Run 'python -m src.cosmology.desi_dr2_fetch --mock' to create mock data")