"""
Edge-of-Stability and Sharpness Metrics
Computes sharpness summaries and EOS signals for Adam optimizer training.
"""

import torch
import numpy as np
from typing import Dict, Optional, List
from dataclasses import dataclass


@dataclass
class SharpnessMetrics:
    """Container for Hessian-related sharpness metrics."""
    lambda_max: Optional[float] = None  # Largest eigenvalue (top sharpness)
    hutchinson_trace: Optional[float] = None  # Trace estimate
    hutchinson_variance: Optional[float] = None  # Variance of trace estimate
    num_samples: Optional[int] = None  # Number of vectors used
    convergence_iters: Optional[int] = None  # Iterations to convergence
    residual: Optional[float] = None  # Residual/convergence metric
    method: Optional[str] = None  # Method used
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for logging."""
        return {
            "lambda_max": self.lambda_max,
            "hutchinson_trace": self.hutchinson_trace,
            "hutchinson_variance": self.hutchinson_variance,
            "num_samples": self.num_samples,
            "convergence_iters": self.convergence_iters,
            "residual": self.residual,
            "method": self.method
        }


@dataclass
class AdamDiagnostics:
    """Adam optimizer-specific diagnostics for effective step size."""
    grad_norm: float
    param_norm: float
    update_norm: float
    
    # Adam-specific statistics
    median_momentum: Optional[float] = None  # median of m_hat
    median_variance: Optional[float] = None  # median of v_hat
    median_eff_lr: Optional[float] = None  # median of lr / (sqrt(v_hat) + eps)
    mean_eff_lr: Optional[float] = None
    median_step_ratio: Optional[float] = None  # ||update|| / ||w||
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for logging."""
        return {
            "grad_norm": self.grad_norm,
            "param_norm": self.param_norm,
            "update_norm": self.update_norm,
            "median_momentum": self.median_momentum,
            "median_variance": self.median_variance,
            "median_eff_lr": self.median_eff_lr,
            "mean_eff_lr": self.mean_eff_lr,
            "median_step_ratio": self.median_step_ratio
        }


class EdgeOfStabilityMetrics:
    """
    Computes edge-of-stability (EOS) signals and stability indicators.
    
    The edge of stability refers to the regime where sharpness * lr ≈ 2/μ,
    where sharpness is measured by the maximum Hessian eigenvalue λ_max.
    For Adam, this is adjusted for the effective learning rate.
    """
    
    def __init__(
        self,
        sharpness_lr_ratio_threshold: float = 2.0,
        sharpness_spike_threshold: float = 2.0,
        loss_increase_threshold: float = 0.1,
        grad_norm_spike_threshold: float = 2.0,
        window_size: int = 10
    ):
        """
        Initialize EOS metrics computer.
        
        Args:
            sharpness_lr_ratio_threshold: Threshold for lr * λ_max indicating instability
            sharpness_spike_threshold: Relative spike threshold for λ_max
            loss_increase_threshold: Relative loss increase threshold
            grad_norm_spike_threshold: Relative gradient norm spike threshold
            window_size: Window size for computing moving averages
        """
        self.sharpness_lr_ratio_threshold = sharpness_lr_ratio_threshold
        self.sharpness_spike_threshold = sharpness_spike_threshold
        self.loss_increase_threshold = loss_increase_threshold
        self.grad_norm_spike_threshold = grad_norm_spike_threshold
        self.window_size = window_size
        
        # Historical tracking
        self.loss_history: List[float] = []
        self.grad_norm_history: List[float] = []
        self.sharpness_history: List[float] = []
        
    def compute(
        self,
        loss: float,
        sharpness: SharpnessMetrics,
        adam_diag: AdamDiagnostics,
        lr: float,
        step: int
    ) -> Dict[str, float]:
        """
        Compute all EOS metrics and signals.
        
        Args:
            loss: Current loss value
            sharpness: Sharpness metrics from Hessian computation
            adam_diag: Adam optimizer diagnostics
            lr: Base learning rate
            step: Current training step
            
        Returns:
            Dictionary of EOS metrics and binary signals
        """
        metrics = {}
        
        # Update history
        self.loss_history.append(loss)
        self.grad_norm_history.append(adam_diag.grad_norm)
        if sharpness.lambda_max is not None:
            self.sharpness_history.append(sharpness.lambda_max)
        
        # Keep history bounded
        if len(self.loss_history) > self.window_size:
            self.loss_history.pop(0)
        if len(self.grad_norm_history) > self.window_size:
            self.grad_norm_history.pop(0)
        if len(self.sharpness_history) > self.window_size:
            self.sharpness_history.pop(0)
        
        # 1. Sharpness * LR (SGD-style baseline)
        if sharpness.lambda_max is not None:
            metrics["sharpness_lr_product"] = sharpness.lambda_max * lr
            
            # Normalized sharpness (sharpness / param_norm^2)
            if adam_diag.param_norm > 0:
                metrics["sharpness_normalized"] = sharpness.lambda_max / (adam_diag.param_norm ** 2)
        else:
            metrics["sharpness_lr_product"] = None
            metrics["sharpness_normalized"] = None
        
        # 2. Adam-adjusted effective LR * sharpness
        if sharpness.lambda_max is not None and adam_diag.median_eff_lr is not None:
            metrics["adam_eff_lr_sharpness"] = sharpness.lambda_max * adam_diag.median_eff_lr
        elif sharpness.lambda_max is not None and adam_diag.mean_eff_lr is not None:
            metrics["adam_eff_lr_sharpness"] = sharpness.lambda_max * adam_diag.mean_eff_lr
        else:
            metrics["adam_eff_lr_sharpness"] = None
        
        # 3. Step ratio (update magnitude relative to parameter magnitude)
        metrics["step_ratio"] = adam_diag.median_step_ratio
        
        # 4. Moving averages and trends
        if len(self.loss_history) >= 2:
            metrics["loss_ma"] = np.mean(self.loss_history[-min(10, len(self.loss_history)):])
            metrics["loss_trend"] = self.loss_history[-1] - np.mean(self.loss_history[:-1])
            
        if len(self.grad_norm_history) >= 2:
            metrics["grad_norm_ma"] = np.mean(self.grad_norm_history[-min(10, len(self.grad_norm_history)):])
            metrics["grad_norm_trend"] = self.grad_norm_history[-1] - np.mean(self.grad_norm_history[:-1])
        
        if len(self.sharpness_history) >= 2:
            metrics["sharpness_ma"] = np.mean(self.sharpness_history[-min(10, len(self.sharpness_history)):])
            metrics["sharpness_trend"] = self.sharpness_history[-1] - np.mean(self.sharpness_history[:-1])
        
        # 5. Edge-of-Stability binary signals
        signals = {}
        
        # Signal: High sharpness * LR product
        if metrics.get("sharpness_lr_product") is not None:
            signals["high_sharpness_lr"] = float(
                metrics["sharpness_lr_product"] > self.sharpness_lr_ratio_threshold
            )
        
        # Signal: Sharpness spike
        if metrics.get("sharpness_trend") is not None and len(self.sharpness_history) > 1:
            recent_mean = np.mean(self.sharpness_history[:-1])
            if recent_mean > 0:
                signals["sharpness_spike"] = float(
                    (self.sharpness_history[-1] - recent_mean) / abs(recent_mean) > self.sharpness_spike_threshold
                )
        
        # Signal: Loss increase
        if metrics.get("loss_trend") is not None:
            recent_mean = np.mean(self.loss_history[:-1]) if len(self.loss_history) > 1 else self.loss_history[0]
            if recent_mean > 0:
                signals["loss_increase"] = float(
                    metrics["loss_trend"] / abs(recent_mean) > self.loss_increase_threshold
                )
        
        # Signal: Gradient norm spike
        if metrics.get("grad_norm_trend") is not None and len(self.grad_norm_history) > 1:
            recent_mean = np.mean(self.grad_norm_history[:-1])
            if recent_mean > 0:
                signals["grad_norm_spike"] = float(
                    (self.grad_norm_history[-1] - recent_mean) / abs(recent_mean) > self.grad_norm_spike_threshold
                )
        
        # Signal: Near edge-of-stability (any instability indicator)
        signals["near_edge_of_stability"] = float(
            max(signals.values()) if signals else 0.0
        )
        
        # Combine metrics and signals
        metrics.update({f"signal_{k}": v for k, v in signals.items()})
        
        return metrics
    
    def get_summary(self) -> Dict:
        """Get summary statistics from entire training run."""
        summary = {}
        
        if self.sharpness_history:
            summary["sharpness_max"] = max(self.sharpness_history)
            summary["sharpness_mean"] = np.mean(self.sharpness_history)
            summary["sharpness_std"] = np.std(self.sharpness_history)
            summary["sharpness_final"] = self.sharpness_history[-1]
        
        if self.loss_history:
            summary["loss_min"] = min(self.loss_history)
            summary["loss_final"] = self.loss_history[-1]
            summary["loss_reduction"] = self.loss_history[0] - self.loss_history[-1]
        
        if self.grad_norm_history:
            summary["grad_norm_max"] = max(self.grad_norm_history)
            summary["grad_norm_mean"] = np.mean(self.grad_norm_history)
            summary["grad_norm_final"] = self.grad_norm_history[-1]
        
        return summary


def compute_gradient_norm(parameters) -> float:
    """Compute global L2 gradient norm."""
    total_norm = 0.0
    for p in parameters:
        if p.grad is not None:
            param_norm = p.grad.data.norm(2)
            total_norm += param_norm.item() ** 2
    return total_norm ** 0.5


def compute_param_norm(parameters) -> float:
    """Compute global L2 parameter norm."""
    total_norm = 0.0
    for p in parameters:
        if p.data is not None:
            param_norm = p.data.norm(2)
            total_norm += param_norm.item() ** 2
    return total_norm ** 0.5


def compute_update_norm(parameters, old_parameters: Dict[int, torch.Tensor]) -> float:
    """
    Compute global L2 norm of parameter updates.
    
    Args:
        parameters: Current model parameters
        old_parameters: Dictionary mapping parameter indices to old values
    """
    total_norm = 0.0
    for i, p in enumerate(parameters):
        if i in old_parameters and p.data is not None:
            update = p.data - old_parameters[i]
            param_norm = update.norm(2)
            total_norm += param_norm.item() ** 2
    return total_norm ** 0.5