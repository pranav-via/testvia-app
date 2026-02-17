"""
Hessian Tracker: Hutchinson trace, Power Iteration, and Lanczos Methods
Efficient Hessian estimation for large-scale optimization analysis.
"""

import torch
import torch.nn as nn
from typing import Dict, List, Optional, Tuple, Callable
import numpy as np
from dataclasses import dataclass
import logging

from .metrics import SharpnessMetrics

logger = logging.getLogger(__name__)


@dataclass
class HVPConfig:
    """Configuration for Hessian-vector product computation."""
    use_fp32: bool = True
    enable_checkpointing: bool = False
    chunk_size: Optional[int] = None  # For memory efficiency


class HessianTracker:
    """
    Tracks Hessian-related metrics for edge-of-stability analysis.
    
    Implements multiple methods for Hessian estimation:
    1. Hutchinson trace estimation (efficient, unbiased trace estimator)
    2. Power iteration (largest eigenvalue λ_max)
    3. Lanczos algorithm (top-k eigenvalues, more accurate)
    """
    
    def __init__(
        self,
        method: str = "hutchinson",
        hutchinson_samples: int = 20,
        power_iters: int = 20,
        power_tol: float = 1e-5,
        lanczos_iters: int = 15,
        lanczos_krylov_dim: int = 10,
        use_fp32: bool = True,
        block_size: int = 0,  # 0 means compute all at once
        param_subset: str = "all",
    ):
        """
        Initialize Hessian tracker.
        
        Args:
            method: Estimation method ('hutchinson', 'power', 'lanczos')
            hutchinson_samples: Number of Rademacher vectors for Hutchinson
            power_iters: Maximum iterations for power method
            power_tol: Convergence tolerance for power method
            lanczos_iters: Iterations for Lanczos
            lanczos_krylov_dim: Krylov subspace dimension
            use_fp32: Force fp32 for numerical stability
            block_size: Process parameters in blocks of this size (0 = all)
            param_subset: Which parameters to use ('all', 'last_layer', 'lora_only')
        """
        self.method = method
        self.hutchinson_samples = hutchinson_samples
        self.power_iters = power_iters
        self.power_tol = power_tol
        self.lanczos_iters = lanczos_iters
        self.lanczos_krylov_dim = lanczos_krylov_dim
        self.use_fp32 = use_fp32
        self.block_size = block_size
        self.param_subset = param_subset
        
        # State tracking
        self._power_vector: Optional[torch.Tensor] = None
    
    def _get_parameters(
        self, 
        model: nn.Module, 
        named_parameters: bool = False
    ) -> List:
        """
        Get parameters according to subset selection.
        
        Args:
            model: PyTorch model
            named_parameters: If True, return (name, param) tuples
            
        Returns:
            List of parameters or (name, param) tuples
        """
        if self.param_subset == "all":
            params = list(model.named_parameters()) if named_parameters else list(model.parameters())
        
        elif self.param_subset == "last_layer":
            # Get only the last linear/conv layer
            params = []
            for name, param in list(model.named_parameters())[::-1]:
                if any(x in name for x in ['weight', 'bias']) and any(x in type(param).__name__.lower() for x in ['linear', 'conv']):
                    params.append((name, param) if named_parameters else param)
                    break  # Only take the last one
        
        elif self.param_subset == "lora_only":
            # Get only LoRA parameters (typically contain 'lora' in name)
            params = [
                (name, param) if named_parameters else param
                for name, param in model.named_parameters()
                if 'lora' in name.lower()
            ]
        
        elif self.param_subset == "embed_only":
            # Get only embedding parameters
            params = [
                (name, param) if named_parameters else param
                for name, param in model.named_parameters()
                if 'embed' in name.lower()
            ]
        
        else:
            logger.warning(f"Unknown param_subset '{self.param_subset}', using all parameters")
            params = list(model.named_parameters()) if named_parameters else list(model.parameters())
        
        # Filter out non-trainable parameters
        if named_parameters:
            params = [(n, p) for n, p in params if p.requires_grad]
        else:
            params = [p for p in params if p.requires_grad]
        
        if len(params) == 0:
            raise ValueError(f"No parameters found for subset '{self.param_subset}'")
        
        return params
    
    def _flatten_params(self, params: List[torch.Tensor]) -> Tuple[torch.Tensor, List[int]]:
        """
        Flatten parameters into a single vector.
        
        Args:
            params: List of parameter tensors
            
        Returns:
            flattened: Flattened vector
            shapes: List of original shapes for unflattening
        """
        flat_params = [p.detach().flatten() for p in params]
        shapes = [p.shape for p in params]
        flattened = torch.cat(flat_params)
        return flattened, shapes
    
    def _unflatten_params(
        self, 
        flat_vector: torch.Tensor, 
        shapes: List[torch.Size]
    ) -> List[torch.Tensor]:
        """
        Unflatten vector back to parameter shapes.
        
        Args:
            flat_vector: Flattened vector
            shapes: Original parameter shapes
            
        Returns:
            List of unflattened tensors
        """
        params = []
        idx = 0
        devices = []
        for shape in shapes:
            size = shape.numel()
            param = flat_vector[idx:idx + size].reshape(shape)
            params.append(param)
            idx += size
        return params
    
    def _hessian_vector_product(
        self,
        model: nn.Module,
        loss: torch.Tensor,
        vector: torch.Tensor,
        create_graph: bool = False
    ) -> torch.Tensor:
        """
        Compute Hessian-vector product (HVP) without forming the Hessian explicitly.
        
        HVP = ∇²L · v, computed as ∇(∇L · v)
        
        Args:
            model: PyTorch model
            loss: Scalar loss value
            vector: Vector to multiply with Hessian
            create_graph: Whether to create computational graph
            
        Returns:
            HVP result (same shape as vector)
        """
        params = self._get_parameters(model)
        flat_vector, shapes = self._flatten_params(params)
        
        # Ensure vector has the right size
        if flat_vector.numel() != vector.numel():
            raise ValueError(
                f"Vector size mismatch: {vector.numel()} vs {flat_vector.numel()}"
            )
        
        # Force fp32 for numerical stability if requested
        dtype = torch.float32 if self.use_fp32 else loss.dtype
        
        with torch.autograd.detect_anomaly():
            # First gradient: ∇L
            grads = torch.autograd.grad(
                loss,
                params,
                create_graph=True,
                retain_graph=True
            )
            
            # Compute gradient dot product with vector
            grad_dot_prod = torch.zeros((), dtype=dtype, device=loss.device)
            idx = 0
            for g, p in zip(grads, params):
                g_flat = g.detach().flatten()
                v_flat = vector[idx:idx + g_flat.numel()]
                grad_dot_prod += (g_flat * v_flat).sum()
                idx += g_flat.numel()
            
            grad_dot_prod = grad_dot_prod.to(dtype)
            
            # Second gradient: ∇(∇L · v) = HVP
            hvp_grads = torch.autograd.grad(
                grad_dot_prod,
                params,
                retain_graph=True,
                create_graph=create_graph,
                allow_unused=True
            )
            
            # Flatten and concatenate HVP results
            hvp_flat = torch.cat([g.flatten() for g in hvp_grads if g is not None])
        
        return hvp_flat
    
    def _hutchinson_trace(
        self,
        model: nn.Module,
        loss: torch.Tensor
    ) -> Tuple[float, float]:
        """
        Estimate trace of Hessian using Hutchinson's method.
        
        Tr(H) ≈ (1/n) Σ v_i^T · H · v_i, where v_i ~ Rademacher(±1)
        
        Args:
            model: PyTorch model
            loss: Scalar loss value
            
        Returns:
            trace_estimate: Estimated trace of Hessian
            variance_estimate: Variance of the estimate
        """
        params = self._get_parameters(model)
        total_params = sum(p.numel() for p in params)
        device = loss.device
        
        # Generate Rademacher vectors (random ±1)
        estimates = []
        for _ in range(self.hutchinson_samples):
            # Sample Rademacher vector: each element is ±1 with equal probability
            v = torch.randint(0, 2, (total_params,), device=device).float() * 2 - 1
            
            # Compute HVP
            hvp = self._hessian_vector_product(model, loss, v, create_graph=False)
            
            # Hutchinson estimate: v^T · H · v
            estimate = (v * hvp).sum().item()
            estimates.append(estimate)
        
        # Compute statistics
        trace_estimate = np.mean(estimates)
        variance_estimate = np.var(estimates, ddof=1) / len(estimates)
        
        return float(trace_estimate), float(variance_estimate)
    
    def _power_iteration(
        self,
        model: nn.Module,
        loss: torch.Tensor
    ) -> Tuple[float, int, float]:
        """
        Estimate largest eigenvalue (λ_max) using power iteration.
        
        λ_max ≈ v^T · H · v where v converges to the top eigenvector.
        
        Args:
            model: PyTorch model
            loss: Scalar loss value
            
        Returns:
            lambda_max: Estimated largest eigenvalue
            num_iters: Number of iterations performed
            residual: Convergence residual
        """
        params = self._get_parameters(model)
        total_params = sum(p.numel() for p in params)
        device = loss.device
        
        # Initialize random vector or use previous state
        if self._power_vector is None or self._power_vector.numel() != total_params:
            v = torch.randn(total_params, device=device)
        else:
            v = self._power_vector.to(device)
        
        # Normalize
        v = v / v.norm()
        
        prev_lambda = 0.0
        lambda_max = 0.0
        
        for i in range(self.power_iters):
            # Compute HVP: H · v
            hvp = self._hessian_vector_product(model, loss, v, create_graph=False)
            
            # Rayleigh quotient: λ = (v^T · H · v) / (v^T · v)
            lambda_max = (v * hvp).sum().item()
            
            # Update vector
            v = hvp / (hvp.norm() + 1e-8)
            
            # Check convergence
            residual = abs(lambda_max - prev_lambda) / (abs(prev_lambda) + 1e-8)
            if residual < self.power_tol and i > 0:
                break
            
            prev_lambda = lambda_max
        
        # Store for next iteration
        self._power_vector = v.detach()
        
        # Ensure eigenvalue is non-negative (numerical errors can make it negative)
        lambda_max = max(0.0, lambda_max)
        
        return float(lambda_max), i + 1, float(residual)
    
    def _lanczos(
        self,
        model: nn.Module,
        loss: torch.Tensor
    ) -> Tuple[float, int, float]:
        """
        Estimate top eigenvalues using Lanczos algorithm.
        
        This is more accurate than power iteration but more expensive.
        
        Args:
            model: PyTorch model
            loss: Scalar loss value
            
        Returns:
            lambda_max: Estimated largest eigenvalue
            num_iters: Number of iterations performed
            residual: Convergence residual
        """
        params = self._get_parameters(model)
        total_params = sum(p.numel() for p in params)
        device = loss.device
        
        # Initialize random vector
        q = torch.randn(total_params, device=device)
        q = q / q.norm()
        
        # Lanczos vectors
        Q = [q]
        alphas = []
        betas = [0.0]
        
        r = q.clone()
        
        for i in range(self.lanczos_iters):
            # Compute HVP: H · q_i
            hvp = self._hessian_vector_product(model, loss, Q[i], create_graph=False)
            
            # α_i = q_i^T · H · q_i
            alpha = (Q[i] * hvp).sum().item()
            alphas.append(alpha)
            
            # r = H · q_i - α_i · q_i - β_i · q_{i-1}
            r = hvp - alpha * Q[i]
            if i > 0:
                r = r - betas[i] * Q[i-1]
            
            # Reorthogonalize
            for j in range(i + 1):
                r = r - (r * Q[j]).sum() * Q[j]
            
            # β_{i+1} = ||r||
            beta = r.norm().item()
            betas.append(beta)
            
            # Check convergence
            if beta < 1e-6:
                break
            
            # q_{i+1} = r / β_{i+1}
            q_new = r / beta
            Q.append(q_new)
        
        # Build tridiagonal matrix and compute eigenvalues
        n = len(alphas)
        if n == 0:
            return 0.0, 0, float('inf')
        
        # Construct tridiagonal matrix
        import numpy as np
        T = np.zeros((n, n))
        for i in range(n):
            T[i, i] = alphas[i]
            if i < n - 1:
                T[i, i+1] = betas[i+1]
                T[i+1, i] = betas[i+1]
        
        # Compute eigenvalues
        eigvals = np.linalg.eigvalsh(T)
        lambda_max = float(np.max(eigvals))
        residual = min(1.0, betas[-1] if len(betas) > 0 else 0.0)
        
        # Ensure eigenvalue is non-negative
        lambda_max = max(0.0, lambda_max)
        
        return lambda_max, n, float(residual)
    
    def compute(
        self,
        model: nn.Module,
        loss: torch.Tensor
    ) -> SharpnessMetrics:
        """
        Compute Hessian-based sharpness metrics.
        
        Args:
            model: PyTorch model
            loss: Scalar loss value (requires grad)
            
        Returns:
            SharpnessMetrics object containing computed metrics
        """
        # Validate inputs
        if not loss.requires_grad:
            raise ValueError("Loss must require gradients for Hessian computation")
        
        metrics = SharpnessMetrics()
        metrics.method = self.method
        
        try:
            if self.method == "hutchinson":
                trace, variance = self._hutchinson_trace(model, loss)
                metrics.hutchinson_trace = trace
                metrics.hutchinson_variance = variance
                metrics.num_samples = self.hutchinson_samples
                
                logger.info(f"Hutchinson trace: {trace:.6f} ± {np.sqrt(variance):.6f}")
            
            elif self.method == "power":
                lambda_max, iters, residual = self._power_iteration(model, loss)
                metrics.lambda_max = lambda_max
                metrics.convergence_iters = iters
                metrics.residual = residual
                
                logger.info(f"Power iteration λ_max: {lambda_max:.6f} (iters={iters}, resid={residual:.2e})")
            
            elif self.method == "lanczos":
                lambda_max, iters, residual = self._lanczos(model, loss)
                metrics.lambda_max = lambda_max
                metrics.convergence_iters = iters
                metrics.residual = residual
                
                logger.info(f"Lanczos λ_max: {lambda_max:.6f} (iters={iters}, resid={residual:.2e})")
            
            else:
                raise ValueError(f"Unknown method: {self.method}")
            
        except RuntimeError as e:
            if "out of memory" in str(e).lower():
                logger.error(f"OOM during Hessian computation: {e}")
                logger.error("Try reducing batch_size or hutchinson_samples, or use param_subset")
            else:
                logger.error(f"Error computing Hessian metrics: {e}")
            raise
        
        return metrics