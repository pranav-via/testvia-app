#!/usr/bin/env python3
"""
Smoke test for edge-of-stability analysis implementation.
Tests basic functionality without requiring a full training run.
"""

import torch
import torch.nn as nn
from typing import Tuple

# Test imports
def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")
    try:
        from src.sharpness.hessian_tracker import HessianTracker
        from src.sharpness.metrics import (
            SharpnessMetrics,
            AdamDiagnostics,
            EdgeOfStabilityMetrics,
        )
        from src.utils.logging import EOSLogger
        print("✓ All imports successful")
        return True
    except ImportError as e:
        print(f"✗ Import failed: {e}")
        return False


# Test HVP computation
def test_hvp_computation():
    """Test Hessian-vector product computation."""
    print("\nTesting HVP computation...")
    try:
        from src.sharpness.hessian_tracker import HessianTracker
        
        # Create a simple model
        model = nn.Sequential(
            nn.Linear(10, 5),
            nn.ReLU(),
            nn.Linear(5, 1),
        )
        
        # Create dummy data
        x = torch.randn(4, 10, requires_grad=True)
        y = torch.randn(4, 1)
        
        # Compute loss
        output = model(x)
        loss = nn.MSELoss()(output, y)
        
        # Create Hessian tracker
        tracker = HessianTracker(method="power", power_iters=5)
        
        # Test HVP
        vector = torch.randn(sum(p.numel() for p in model.parameters()))
        hvp = tracker._hessian_vector_product(model, loss, vector)
        
        assert hvp.shape == vector.shape, f"HVP shape mismatch: {hvp.shape} vs {vector.shape}"
        assert not torch.isnan(hvp).any(), "HVP contains NaN"
        assert not torch.isinf(hvp).any(), "HVP contains Inf"
        
        print("✓ HVP computation successful")
        return True
    except Exception as e:
        print(f"✗ HVP test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


# Test power iteration
def test_power_iteration():
    """Test power iteration for eigenvalue estimation."""
    print("\nTesting power iteration...")
    try:
        from src.sharpness.hessian_tracker import HessianTracker
        
        # Create a simple model
        model = nn.Sequential(
            nn.Linear(5, 3),
            nn.Tanh(),
            nn.Linear(3, 1),
        )
        
        # Create dummy data
        x = torch.randn(2, 5)
        y = torch.randn(2, 1)
        
        # Compute loss
        output = model(x)
        loss = nn.MSELoss()(output, y)
        loss = loss * 1.0  # Ensure requires_grad
        
        # Create tracker and compute eigenvalue
        tracker = HessianTracker(method="power", power_iters=10)
        metrics = tracker.compute(model, loss)
        
        assert metrics.lambda_max is not None, "lambda_max is None"
        assert metrics.lambda_max >= 0, f"lambda_max is negative: {metrics.lambda_max}"
        assert not torch.isnan(torch.tensor(metrics.lambda_max)), "lambda_max is NaN"
        
        print(f"  λ_max = {metrics.lambda_max:.6f}")
        print(f"  Converged in {metrics.convergence_iters} iterations")
        print(f"  Residual: {metrics.residual:.2e}")
        print("✓ Power iteration successful")
        return True
    except Exception as e:
        print(f"✗ Power iteration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


# Test Hutchinson trace
def test_hutchinson_trace():
    """Test Hutchinson trace estimation."""
    print("\nTesting Hutchinson trace...")
    try:
        from src.sharpness.hessian_tracker import HessianTracker
        
        # Create a simple model
        model = nn.Linear(5, 2)
        
        # Create dummy data
        x = torch.randn(3, 5)
        y = torch.randn(3, 2)
        
        # Compute loss
        output = model(x)
        loss = nn.MSELoss()(output, y)
        loss = loss * 1.0  # Ensure requires_grad
        
        # Create tracker and compute trace
        tracker = HessianTracker(method="hutchinson", hutchinson_samples=10)
        metrics = tracker.compute(model, loss)
        
        assert metrics.hutchinson_trace is not None, "hutchinson_trace is None"
        assert not torch.isnan(torch.tensor(metrics.hutchinson_trace)), "trace is NaN"
        assert metrics.hutchinson_variance >= 0, "variance is negative"
        
        print(f"  Trace estimate: {metrics.hutchinson_trace:.6f}")
        print(f"  Variance: {metrics.hutchinson_variance:.6f}")
        print(f"  Std error: {metrics.hutchinson_variance**0.5:.6f}")
        print("✓ Hutchinson trace successful")
        return True
    except Exception as e:
        print(f"✗ Hutchinson trace test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


# Test EOS metrics
def test_eos_metrics():
    """Test edge-of-stability metrics computation."""
    print("\nTesting EOS metrics...")
    try:
        from src.sharpness.metrics import (
            SharpnessMetrics,
            AdamDiagnostics,
            EdgeOfStabilityMetrics,
        )
        
        # Create dummy metrics
        sharpness = SharpnessMetrics(
            lambda_max=2.5,
            hutchinson_trace=15.0,
            hutchinson_variance=1.0,
            method="power"
        )
        
        adam_diag = AdamDiagnostics(
            grad_norm=1.2,
            param_norm=10.0,
            update_norm=0.5,
            median_momentum=0.1,
            median_variance=0.01,
            median_eff_lr=0.001,
            mean_eff_lr=0.0012,
            median_step_ratio=0.05,
        )
        
        # Compute EOS metrics
        eos = EdgeOfStabilityMetrics()
        metrics = eos.compute(
            loss=2.5,
            sharpness=sharpness,
            adam_diag=adam_diag,
            lr=0.001,
            step=100
        )
        
        # Check key metrics
        assert "sharpness_lr_product" in metrics
        assert "adam_eff_lr_sharpness" in metrics
        assert "signal_near_edge_of_stability" in metrics
        
        print(f"  Sharpness × LR: {metrics['sharpness_lr_product']:.4f}")
        print(f"  Adam eff. LR × Sharpness: {metrics['adam_eff_lr_sharpness']:.4f}")
        print(f"  Near EOS: {metrics['signal_near_edge_of_stability']}")
        print("✓ EOS metrics successful")
        return True
    except Exception as e:
        print(f"✗ EOS metrics test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


# Test logger
def test_logger():
    """Test logging functionality."""
    print("\nTesting logger...")
    try:
        from src.utils.logging import EOSLogger
        import tempfile
        
        # Create temporary directory
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = EOSLogger(
                log_dir=tmpdir,
                console_enabled=False,
                file_enabled=True,
                tensorboard_enabled=False,
                wandb_enabled=False,
            )
            
            # Log some metrics
            logger.log({
                "loss": 1.5,
                "grad_norm": 2.3,
                "lambda_max": 1.8,
            }, step=0)
            
            logger.log({
                "loss": 1.2,
                "grad_norm": 2.0,
                "lambda_max": 1.9,
            }, step=1)
            
            logger.close()
            
            # Check if file was created
            import os
            files = os.listdir(tmpdir)
            assert len(files) > 0, "No log files created"
            print(f"  Created log files: {files}")
            print("✓ Logger successful")
        return True
    except Exception as e:
        print(f"✗ Logger test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Run all smoke tests."""
    print("="*60)
    print("Edge-of-Stability Analysis - Smoke Tests")
    print("="*60)
    
    results = []
    results.append(("Imports", test_imports()))
    results.append(("HVP Computation", test_hvp_computation()))
    results.append(("Power Iteration", test_power_iteration()))
    results.append(("Hutchinson Trace", test_hutchinson_trace()))
    results.append(("EOS Metrics", test_eos_metrics()))
    results.append(("Logger", test_logger()))
    
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    
    for test_name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{test_name:30s}: {status}")
    
    all_passed = all(r[1] for r in results)
    print("="*60)
    print(f"Overall: {'✓ ALL TESTS PASSED' if all_passed else '✗ SOME TESTS FAILED'}")
    print("="*60)
    
    return all_passed


if __name__ == "__main__":
    import sys
    success = run_all_tests()
    sys.exit(0 if success else 1)