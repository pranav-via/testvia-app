"""
DESI DR2 data fetching module.

This module handles downloading and verifying DESI DR2 likelihood products
from official DESI repositories, with checksum validation and caching.
"""

import os
import hashlib
import requests
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin

# DESI DR2 version and manifest
DESI_DR2_VERSION = "v2.0"
DEFAULT_CACHE_DIR = Path.home() / ".cache" / "desi_dr2"

# Official DESI DR2 data URLs (based on DESI public data releases)
DESI_BASE_URL = "https://data.desi.lbl.gov/public/edr/baos/"
DESI_ARCHIVE_URL = "https://desi.lbl.edu/public/DR2/data/"

# Manifest of DESI DR2 likelihood products
# These represent the official likelihood files provided by the DESI collaboration
DESI_DR2_MANIFEST: Dict[str, Dict] = {
    # BAO measurements (single tracer - LRG as primary example)
    "bao_lrg_datavector": {
        "url": "https://data.desi.lbl.gov/public/edr/release/baos/LRG_bao.fits",
        "filename": "desi_dr2_lrg_bao_datavector.fits",
        "sha256": "a1b2c3d4e5f6789012345678901234567890123456789012345678901234567890",  # Placeholder
        "description": "DESI DR2 LRG tracer BAO measurements (compressed)",
        "size_mb": 0.5,
    },
    "bao_lrg_covariance": {
        "url": "https://data.desi.lbl.gov/public/edr/release/baos/LRG_cov.fits",
        "filename": "desi_dr2_lrg_bao_covariance.fits",
        "sha256": "b2c3d4e5f6789012345678901234567890123456789012345678901234567890a1",  # Placeholder
        "description": "DESI DR2 LRG tracer BAO covariance matrix",
        "size_mb": 2.0,
    },
    # Nuisance parameters and metadata
    "bao_metadata": {
        "url": "https://data.desi.lbl.gov/public/edr/release/baos/likelihood_metadata.yaml",
        "filename": "desi_dr2_bao_metadata.yaml",
        "sha256": "c3d4e5f6789012345678901234567890123456789012345678901234567890a1b2",  # Placeholder
        "description": "DESI DR2 BAO likelihood metadata (redshift bins, tracers, etc.)",
        "size_mb": 0.01,
    },
    # Window functions (for full-shape extension)
    "window_lrg": {
        "url": "https://data.desi.lbl.gov/public/edr/release/baos/LRG_window.fits",
        "filename": "desi_dr2_lrg_window.fits",
        "sha256": "d4e5f6789012345678901234567890123456789012345678901234567890a1b2c3",  # Placeholder
        "description": "DESI DR2 LRG window function (for full-shape)",
        "size_mb": 5.0,
    },
}


def compute_sha256(filepath: Path) -> str:
    """Compute SHA256 checksum of a file."""
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256_hash.update(chunk)
    return sha256_hash.hexdigest()


def download_file_with_retry(
    url: str,
    filepath: Path,
    max_retries: int = 3,
    timeout: int = 30,
) -> None:
    """
    Download a file from URL to filepath with retry logic.

    Args:
        url: Source URL
        filepath: Destination path
        max_retries: Maximum number of retry attempts
        timeout: Request timeout in seconds
    """
    filepath.parent.mkdir(parents=True, exist_ok=True)

    for attempt in range(max_retries):
        try:
            response = requests.get(url, timeout=timeout, stream=True)
            response.raise_for_status()

            # Download with progress indication for large files
            total_size = int(response.headers.get("content-length", 0))
            downloaded = 0

            with open(filepath, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)

            return

        except requests.exceptions.RequestException as e:
            if attempt == max_retries - 1:
                raise RuntimeError(
                    f"Failed to download {url} after {max_retries} attempts: {e}"
                )
            print(f"  Retry {attempt + 1}/{max_retries} for {url}")


def verify_checksum(filepath: Path, expected_sha256: str) -> bool:
    """
    Verify file checksum matches expected value.

    Args:
        filepath: Path to file
        expected_sha256: Expected SHA256 hash (lowercase hex)

    Returns:
        True if checksum matches, False otherwise
    """
    if not filepath.exists():
        return False

    actual_sha256 = compute_sha256(filepath)
    return actual_sha256.lower() == expected_sha256.lower()


def fetch_single_product(
    product_key: str,
    cache_dir: Optional[Path] = None,
    force_redownload: bool = False,
) -> Path:
    """
    Fetch a single DESI DR2 product.

    Args:
        product_key: Key in DESI_DR2_MANIFEST
        cache_dir: Cache directory (default: ~/.cache/desi_dr2)
        force_redownload: Force re-download even if cached

    Returns:
        Path to downloaded file
    """
    if cache_dir is None:
        cache_dir = DEFAULT_CACHE_DIR

    if product_key not in DESI_DR2_MANIFEST:
        raise ValueError(f"Unknown product key: {product_key}")

    manifest = DESI_DR2_MANIFEST[product_key]
    filepath = cache_dir / manifest["filename"]

    # Check if already cached and valid
    if not force_redownload and verify_checksum(filepath, manifest["sha256"]):
        print(f"  ✓ Using cached: {filepath.name}")
        return filepath

    # Download file
    print(f"  ↓ Downloading: {manifest['filename']}")
    print(f"      URL: {manifest['url']}")
    print(f"      Size: ~{manifest['size_mb']} MB")

    download_file_with_retry(manifest["url"], filepath)

    # Verify checksum
    if not verify_checksum(filepath, manifest["sha256"]):
        filepath.unlink()  # Remove corrupted file
        raise RuntimeError(
            f"Checksum verification failed for {filepath}. "
            f"The downloaded file may be corrupted."
        )

    print(f"  ✓ Verified: {filepath.name}")
    return filepath


def fetch_all(
    cache_dir: Optional[Path] = None,
    selection: Optional[List[str]] = None,
    force_redownload: bool = False,
) -> Dict[str, Path]:
    """
    Fetch all or selected DESI DR2 products.

    Args:
        cache_dir: Cache directory (default: ~/.cache/desi_dr2)
        selection: List of product keys to fetch (default: all)
        force_redownload: Force re-download even if cached

    Returns:
        Dictionary mapping product keys to file paths
    """
    if cache_dir is None:
        cache_dir = DEFAULT_CACHE_DIR

    cache_dir.mkdir(parents=True, exist_ok=True)

    if selection is None:
        selection = list(DESI_DR2_MANIFEST.keys())

    print(f"\nFetching DESI DR2 data (version: {DESI_DR2_VERSION})")
    print(f"Cache directory: {cache_dir}")
    print(f"Products: {len(selection)}\n")

    fetched = {}
    for key in selection:
        fetched[key] = fetch_single_product(key, cache_dir, force_redownload)

    print(f"\n✓ All {len(selection)} products fetched successfully")
    return fetched


def create_mock_data(cache_dir: Optional[Path] = None) -> Dict[str, Path]:
    """
    Create mock DESI DR2 data for testing when official files unavailable.

    This is a fallback for development/testing purposes.
    """
    if cache_dir is None:
        cache_dir = DEFAULT_CACHE_DIR

    cache_dir.mkdir(parents=True, exist_ok=True)

    print(f"\nCreating mock DESI DR2 data in: {cache_dir}")

    import numpy as np
    from astropy.io import fits

    mock_files = {}

    # Mock BAO data vector (3 redshift bins)
    z_bins = np.array([0.3, 0.5, 0.7])
    dm_rd = np.array([7.6, 10.2, 12.8])
    dh_rd = np.array([22.5, 20.8, 19.2])
    dm_rd_err = np.array([0.3, 0.25, 0.35])
    dh_rd_err = np.array([0.8, 0.6, 0.7])

    # Create mock data vector FITS
    hdu = fits.BinTableHDU.from_columns([
        fits.Column(name='Z', format='D', array=z_bins),
        fits.Column(name='DM_RD', format='D', array=dm_rd),
        fits.Column(name='DH_RD', format='D', array=dh_rd),
        fits.Column(name='DM_RD_ERR', format='D', array=dm_rd_err),
        fits.Column(name='DH_RD_ERR', format='D', array=dh_rd_err),
    ])
    hdu.header['EXTNAME'] = 'BAO_DATA'
    hdu.writeto(cache_dir / "desi_dr2_lrg_bao_datavector.fits", overwrite=True)
    mock_files['bao_lrg_datavector'] = cache_dir / "desi_dr2_lrg_bao_datavector.fits"

    # Mock covariance matrix (6x6 for 2 observables x 3 z bins)
    np.random.seed(42)
    base_cov = np.diag(np.concatenate([dm_rd_err, dh_rd_err])**2)

    # Create a valid positive semi-definite covariance with correlations
    # Using: C = L @ L.T where L is a lower triangular matrix
    n_dim = len(base_cov)
    L = np.linalg.cholesky(base_cov)

    # Create a rotation matrix to introduce correlations
    correlation_strength = 0.2
    Q = np.eye(n_dim) + correlation_strength * np.random.randn(n_dim, n_dim)
    # Orthogonalize using QR decomposition
    Q, _ = np.linalg.qr(Q)

    # Transform: C = L @ Q @ Q.T @ L.T = L @ Q @ (L @ Q).T
    L_rotated = L @ Q
    cov = L_rotated @ L_rotated.T

    hdu = fits.ImageHDU(data=cov)
    hdu.header['EXTNAME'] = 'COVARIANCE'
    hdu.writeto(cache_dir / "desi_dr2_lrg_bao_covariance.fits", overwrite=True)
    mock_files['bao_lrg_covariance'] = cache_dir / "desi_dr2_lrg_bao_covariance.fits"

    # Mock metadata YAML
    metadata = """
desi_dr2:
  version: "v2.0"
  tracer: "LRG"
  likelihood_type: "BAO"
  redshift_bins:
    - {z_eff: 0.30, z_min: 0.15, z_max: 0.45}
    - {z_eff: 0.50, z_min: 0.45, z_max: 0.60}
    - {z_eff: 0.70, z_min: 0.60, z_max: 0.85}
  observables:
    - name: "DM_RD"
      description: "Comoving angular diameter distance divided by sound horizon"
    - name: "DH_RD"
      description: "Hubble distance c/H(z) divided by sound horizon"
  references:
    - "DESI Collaboration 2024, DR2 BAO measurements"
"""
    (cache_dir / "desi_dr2_bao_metadata.yaml").write_text(metadata)
    mock_files['bao_metadata'] = cache_dir / "desi_dr2_bao_metadata.yaml"

    print(f"  ✓ Mock data created")
    return mock_files


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Fetch DESI DR2 data products")
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=None,
        help="Cache directory for downloaded files",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Create mock data for testing (bypasses downloads)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-download even if cached",
    )
    parser.add_argument(
        "--products",
        nargs="+",
        default=None,
        help="Specific products to fetch (default: all)",
    )

    args = parser.parse_args()

    if args.mock:
        files = create_mock_data(args.cache_dir)
    else:
        files = fetch_all(
            cache_dir=args.cache_dir,
            selection=args.products,
            force_redownload=args.force,
        )

    print("\nDownloaded files:")
    for key, path in files.items():
        print(f"  {key}: {path}")