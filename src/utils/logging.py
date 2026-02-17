"""
Unified logging utilities for edge-of-stability analysis.
Supports console, file (JSONL/CSV), TensorBoard, and optional W&B logging.
"""

import json
import csv
import os
import logging
from datetime import datetime
from typing import Dict, Optional, Any, List
from pathlib import Path

import torch


class EOSLogger:
    """
    Unified logger for edge-of-stability training metrics.
    
    Logs to:
    - Console (formatted)
    - File (JSONL or CSV)
    - TensorBoard (optional)
    - Weights & Biases (optional)
    """
    
    def __init__(
        self,
        log_dir: str = "./logs",
        console_enabled: bool = True,
        file_enabled: bool = True,
        file_format: str = "jsonl",
        tensorboard_enabled: bool = False,
        wandb_enabled: bool = False,
        wandb_project: Optional[str] = None,
        wandb_entity: Optional[str] = None,
        wandb_name: Optional[str] = None,
        wandb_tags: Optional[List[str]] = None,
    ):
        """
        Initialize logger.
        
        Args:
            log_dir: Base directory for logs
            console_enabled: Enable console logging
            file_enabled: Enable file logging
            file_format: File format ('jsonl' or 'csv')
            tensorboard_enabled: Enable TensorBoard logging
            wandb_enabled: Enable W&B logging
            wandb_project: W&B project name
            wandb_entity: W&B entity (team/user)
            wandb_name: W&B run name
            wandb_tags: W&B run tags
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        self.console_enabled = console_enabled
        self.file_enabled = file_enabled
        self.file_format = file_format.lower()
        self.tensorboard_enabled = tensorboard_enabled
        self.wandb_enabled = wandb_enabled
        
        # Initialize file logger
        if self.file_enabled:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.log_file = self.log_dir / f"metrics_{timestamp}.{self.file_format}"
            self._init_file_logger()
        
        # Initialize TensorBoard
        if self.tensorboard_enabled:
            self._init_tensorboard()
        
        # Initialize W&B
        if self.wandb_enabled:
            self._init_wandb(
                project=wandb_project,
                entity=wandb_entity,
                name=wandb_name,
                tags=wandb_tags
            )
        
        # Setup console logger
        if self.console_enabled:
            self._setup_console_logger()
        
        # Step counter
        self.step = 0
        
    def _setup_console_logger(self):
        """Setup Python logging for console output."""
        self.console_logger = logging.getLogger("eos_console")
        self.console_logger.setLevel(logging.INFO)
        self.console_logger.handlers.clear()
        
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        self.console_logger.addHandler(handler)
    
    def _init_file_logger(self):
        """Initialize file logger."""
        if self.file_format == "jsonl":
            # JSONL: one JSON object per line
            self.file_handle = open(self.log_file, 'w')
            self.csv_writer = None
        elif self.file_format == "csv":
            # CSV: with header
            self.file_handle = open(self.log_file, 'w', newline='')
            self.csv_writer = None
            self.csv_data = []
        else:
            raise ValueError(f"Unsupported file format: {self.file_format}")
    
    def _init_tensorboard(self):
        """Initialize TensorBoard writer."""
        try:
            from torch.utils.tensorboard import SummaryWriter
            tb_log_dir = self.log_dir / "tensorboard"
            tb_log_dir.mkdir(parents=True, exist_ok=True)
            self.tb_writer = SummaryWriter(tb_log_dir)
        except ImportError:
            self.console_logger.warning("TensorBoard not available, skipping...")
            self.tensorboard_enabled = False
    
    def _init_wandb(
        self,
        project: Optional[str],
        entity: Optional[str],
        name: Optional[str],
        tags: Optional[List[str]]
    ):
        """Initialize Weights & Biases."""
        try:
            import wandb
            wandb.init(
                project=project,
                entity=entity,
                name=name,
                tags=tags,
                settings=wandb.Settings(start_method="thread")
            )
            self.wandb = wandb
        except ImportError:
            self.console_logger.warning("W&B not available, skipping...")
            self.wandb_enabled = False
    
    def log(self, metrics: Dict[str, Any], step: Optional[int] = None):
        """
        Log metrics to all enabled outputs.
        
        Args:
            metrics: Dictionary of metric names to values
            step: Training step (default: increment internal counter)
        """
        if step is None:
            step = self.step
        
        # Filter out None values and handle non-serializable objects
        serializable_metrics = {}
        for k, v in metrics.items():
            if v is not None:
                if isinstance(v, torch.Tensor):
                    serializable_metrics[k] = v.item()
                elif isinstance(v, (int, float, str, bool)):
                    serializable_metrics[k] = v
                else:
                    serializable_metrics[k] = str(v)
        
        serializable_metrics["step"] = step
        
        # Console logging
        if self.console_enabled:
            self._log_console(serializable_metrics, step)
        
        # File logging
        if self.file_enabled:
            self._log_file(serializable_metrics)
        
        # TensorBoard logging
        if self.tensorboard_enabled:
            self._log_tensorboard(serializable_metrics, step)
        
        # W&B logging
        if self.wandb_enabled:
            self._log_wandb(serializable_metrics, step)
        
        self.step = step + 1 if step >= self.step else self.step
    
    def _log_console(self, metrics: Dict[str, Any], step: int):
        """Log to console."""
        # Build a formatted message
        msg_parts = [f"Step {step:5d}"]
        
        # Key metrics to always show
        key_metrics = []
        if "loss" in metrics:
            key_metrics.append(f"loss={metrics['loss']:.4f}")
        if "grad_norm" in metrics:
            key_metrics.append(f"grad_norm={metrics['grad_norm']:.4f}")
        if "lambda_max" in metrics:
            key_metrics.append(f"λ_max={metrics['lambda_max']:.4f}")
        if "sharpness_lr_product" in metrics and metrics['sharpness_lr_product'] is not None:
            key_metrics.append(f"λ_lr={metrics['sharpness_lr_product']:.4f}")
        if "signal_near_edge_of_stability" in metrics:
            signal = "✓" if metrics['signal_near_edge_of_stability'] > 0 else " "
            key_metrics.append(f"EOS={signal}")
        
        if key_metrics:
            msg_parts.append(" | ".join(key_metrics))
        
        self.console_logger.info(" | ".join(msg_parts))
    
    def _log_file(self, metrics: Dict[str, Any]):
        """Log to file (JSONL or CSV)."""
        if self.file_format == "jsonl":
            self.file_handle.write(json.dumps(metrics) + "\n")
            self.file_handle.flush()
        
        elif self.file_format == "csv":
            if self.csv_writer is None:
                # First write: create header
                self.csv_writer = csv.DictWriter(self.file_handle, fieldnames=metrics.keys())
                self.csv_writer.writeheader()
            self.csv_writer.writerow(metrics)
            self.file_handle.flush()
    
    def _log_tensorboard(self, metrics: Dict[str, Any], step: int):
        """Log to TensorBoard."""
        for key, value in metrics.items():
            if isinstance(value, (int, float)):
                # Clean key name (replace / with _ for TB naming)
                clean_key = key.replace("/", "_")
                self.tb_writer.add_scalar(clean_key, value, step)
        self.tb_writer.flush()
    
    def _log_wandb(self, metrics: Dict[str, Any], step: int):
        """Log to Weights & Biases."""
        self.wandb.log(metrics, step=step)
    
    def log_metrics_summary(self, summary: Dict[str, Any]):
        """Log final summary statistics."""
        if self.console_enabled:
            self.console_logger.info("=" * 60)
            self.console_logger.info("Training Summary")
            self.console_logger.info("=" * 60)
            for k, v in summary.items():
                self.console_logger.info(f"  {k}: {v:.6f}" if isinstance(v, float) else f"  {k}: {v}")
            self.console_logger.info("=" * 60)
        
        if self.wandb_enabled:
            self.wandb.summary.update(summary)
    
    def close(self):
        """Close all loggers."""
        if self.file_enabled and hasattr(self, 'file_handle'):
            self.file_handle.close()
        
        if self.tensorboard_enabled and hasattr(self, 'tb_writer'):
            self.tb_writer.close()
        
        if self.wandb_enabled and hasattr(self, 'wandb'):
            self.wandb.finish()


def setup_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None
) -> logging.Logger:
    """
    Setup basic Python logging.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional log file path
        
    Returns:
        Logger instance
    """
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, log_level.upper()))
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (optional)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(getattr(logging, log_level.upper()))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


class MetricTracker:
    """
    Track running statistics of metrics (min, max, mean, std).
    """
    
    def __init__(self):
        self.history = {}
    
    def update(self, metrics: Dict[str, float]):
        """Update tracker with new metrics."""
        for k, v in metrics.items():
            if isinstance(v, (int, float)):
                if k not in self.history:
                    self.history[k] = []
                self.history[k].append(v)
    
    def get_summary(self, key: str) -> Dict[str, float]:
        """Get summary statistics for a metric."""
        if key not in self.history or not self.history[key]:
            return {}
        
        values = self.history[key]
        return {
            f"{key}_min": min(values),
            f"{key}_max": max(values),
            f"{key}_mean": sum(values) / len(values),
            f"{key}_std": (sum((x - sum(values)/len(values))**2 for x in values) / len(values))**0.5,
            f"{key}_last": values[-1]
        }
    
    def get_all_summaries(self) -> Dict[str, float]:
        """Get summary statistics for all tracked metrics."""
        summary = {}
        for key in self.history:
            summary.update(self.get_summary(key))
        return summary