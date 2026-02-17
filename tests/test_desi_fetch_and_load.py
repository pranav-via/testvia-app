"""
Unit tests for DESI DR2 data fetching and loading.

Tests cover:
- Mock data creation
- Data parsing and validation
- Covariance matrix properties
- Data-consistency checks
"""

import unittest
import tempfile
import shutil
from pathlib import Path
import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.cosmology.desi_dr2_fetch import (
    create_mock_data,
    DESI_DR2_VERSION,
    DEFAULT_CACHE_DIR,
)
from src.cosmology.desi_dr2_io import (
    DataVector,
    Covariance,
    load_desi_bao_data,
    load_desi_covariance,
    load_desi_metadata,
    load_desi_bao_dataset,
    validate_consistency,
)


class TestDESIDR2Fetch(unittest.TestCase):
    """Test DESI DR2 data fetching functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        """Clean up test fixtures."""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_create_mock_data(self):
        """Test mock data creation."""
        files = create_mock_data(self.test_dir)

        # Check that expected files were created
        self.assertIn('bao_lrg_datavector', files)
        self.assertIn('bao_lrg_covariance', files)
        self.assertIn('bao_metadata', files)

        # Check files exist
        for filepath in files.values():
            self.assertTrue(filepath.exists(), f"Mock file not created: {filepath}")

    def test_version_constant(self):
        """Test DESI DR2 version constant."""
        self.assertIsInstance(DESI_DR2_VERSION, str)
        self.assertTrue(len(DESI_DR2_VERSION) > 0)


class TestDESIDR2IO(unittest.TestCase):
    """Test DESI DR2 data I/O functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = Path(tempfile.mkdtemp())
        self.mock_files = create_mock_data(self.test_dir)

    def tearDown(self):
        """Clean up test fixtures."""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_load_bao_data(self):
        """Test loading BAO data vector."""
        data = load_desi_bao_data(self.mock_files['bao_lrg_datavector'])

        # Check DataVector structure
        self.assertIsInstance(data, DataVector)
        self.assertEqual(len(data.z_eff), 3)  # 3 redshift bins
        self.assertEqual(len(data.values), 6)  # 2 observables × 3 bins
        self.assertEqual(len(data.errors), 6)
        self.assertEqual(data.observables, ['DM_RD', 'DH_RD'])

    def test_load_covariance(self):
        """Test loading covariance matrix."""
        cov = load_desi_covariance(self.mock_files['bao_lrg_covariance'])

        # Check Covariance structure
        self.assertIsInstance(cov, Covariance)
        self.assertEqual(cov.matrix.shape, (6, 6))  # 2 obs × 3 bins

        # Check symmetry
        self.assertTrue(np.allclose(cov.matrix, cov.matrix.T))

        # Check positive semi-definite (no large negative eigenvalues)
        eigvals = np.linalg.eigvalsh(cov.matrix)
        self.assertTrue(np.all(eigvals > -1e-8))

    def test_load_metadata(self):
        """Test loading metadata."""
        metadata = load_desi_metadata(self.mock_files['bao_metadata'])

        # Check metadata structure
        self.assertIsInstance(metadata, dict)
        self.assertIn('desi_dr2', metadata)
        self.assertIn('version', metadata['desi_dr2'])
        self.assertIn('redshift_bins', metadata['desi_dr2'])

    def test_load_complete_dataset(self):
        """Test loading complete dataset."""
        data, cov, metadata = load_desi_bao_dataset(
            self.test_dir, use_mock=True
        )

        # Check all components are loaded
        self.assertIsNotNone(data)
        self.assertIsNotNone(cov)
        self.assertIsNotNone(metadata)

        # No exception raised for validation
        validate_consistency(data, cov)

    def test_validate_consistency_correct(self):
        """Test validation with correct data."""
        data, cov, _ = load_desi_bao_dataset(self.test_dir, use_mock=True)

        # Should not raise exception
        try:
            validate_consistency(data, cov)
        except ValueError:
            self.fail("validate_consistency raised ValueError for valid data")

    def test_validate_consistency_mismatch(self):
        """Test validation with mismatched dimensions."""
        data, cov, _ = load_desi_bao_dataset(self.test_dir, use_mock=True)

        # Create a mismatched covariance
        bad_cov = Covariance(matrix=np.eye(4))  # Wrong size

        with self.assertRaises(ValueError):
            validate_consistency(data, bad_cov)


class TestDataVector(unittest.TestCase):
    """Test DataVector dataclass."""

    def test_valid_datavector(self):
        """Test creating a valid DataVector."""
        z_eff = np.array([0.3, 0.5, 0.7])
        values = np.array([8.0, 20.0, 10.0, 20.0, 12.0, 18.0])
        errors = np.array([0.2, 0.5, 0.2, 0.5, 0.3, 0.6])
        observables = ['DM_RD', 'DH_RD']

        data = DataVector(z_eff, values, errors, observables)

        self.assertEqual(len(data.z_eff), 3)
        self.assertEqual(len(data.values), 6)
        self.assertEqual(len(data.errors), 6)

    def test_invalid_datavector_dimensions(self):
        """Test creating DataVector with mismatched dimensions."""
        z_eff = np.array([0.3, 0.5, 0.7])
        values = np.array([8.0, 10.0, 12.0])  # Wrong length
        errors = np.array([0.2, 0.2, 0.2])
        observables = ['DM_RD', 'DH_RD']

        with self.assertRaises(ValueError):
            DataVector(z_eff, values, errors, observables)


class TestCovariance(unittest.TestCase):
    """Test Covariance dataclass."""

    def test_valid_covariance(self):
        """Test creating a valid Covariance."""
        matrix = np.array([[1.0, 0.1], [0.1, 1.0]])

        cov = Covariance(matrix)

        self.assertEqual(cov.matrix.shape, (2, 2))

    def test_cholesky_decomposition(self):
        """Test Cholesky decomposition."""
        matrix = np.array([[4.0, 1.0], [1.0, 3.0]])

        cov = Covariance(matrix)
        L = cov.cholesky()

        # Check that L L^T = C
        reconstructed = L @ L.T
        np.testing.assert_allclose(reconstructed, matrix, rtol=1e-10)

    def test_inverse(self):
        """Test covariance inverse."""
        matrix = np.array([[2.0, 0.5], [0.5, 2.0]])

        cov = Covariance(matrix)
        inv = cov.inverse()

        # Check that C * C^{-1} = I
        identity = matrix @ inv
        np.testing.assert_allclose(identity, np.eye(2), rtol=1e-10)

    def test_nearly_singular_covariance(self):
        """Test handling of nearly singular covariance."""
        # Create a nearly singular matrix
        matrix = np.array([[1.0, 0.999], [0.999, 1.0]])

        cov = Covariance(matrix)
        L = cov.cholesky()

        # Should succeed with regularization
        self.assertIsNotNone(L)


class TestMockDataProperties(unittest.TestCase):
    """Test properties of mock data."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = Path(tempfile.mkdtemp())
        self.mock_files = create_mock_data(self.test_dir)
        self.data, self.cov, _ = load_desi_bao_dataset(self.test_dir, use_mock=True)

    def tearDown(self):
        """Clean up test fixtures."""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_mock_data_redshift_range(self):
        """Test that mock data has reasonable redshift range."""
        self.assertTrue(np.all(self.data.z_eff > 0.1))
        self.assertTrue(np.all(self.data.z_eff < 1.0))

    def test_mock_data_values_positive(self):
        """Test that mock measurements are positive."""
        self.assertTrue(np.all(self.data.values > 0))

    def test_mock_covariance_condition_number(self):
        """Test that mock covariance has reasonable condition number."""
        cond = np.linalg.cond(self.cov.matrix)
        # Condition number should not be astronomical
        self.assertLess(cond, 1e10)

    def test_mock_covariance_diagonal_dominant(self):
        """Test that mock covariance is reasonable (diagonalish)."""
        # Check that covariance diagonal elements are positive and reasonable
        diag_vars = np.diag(self.cov.matrix)
        self.assertTrue(np.all(diag_vars > 0))

        # Check that variances are in a reasonable range (15x range at most)
        self.assertLess(np.max(diag_vars) / np.min(diag_vars), 15.0)


if __name__ == '__main__':
    unittest.main(verbosity=2)