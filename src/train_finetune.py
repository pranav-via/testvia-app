"""
PyTorch Lightning LLM Fine-tuning with Edge-of-Stability Analysis

This module implements causal language model fine-tuning with comprehensive
tracking of Hessian sharpness, Adam optimizer diagnostics, and edge-of-stability
signals during training.
"""

import os
import yaml
from typing import Dict, Optional, Any, List
from dataclasses import dataclass

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torch.optim import AdamW

import pytorch_lightning as pl
from pytorch_lightning.callbacks import ModelCheckpoint, LearningRateMonitor
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    get_linear_schedule_with_warmup,
    get_cosine_schedule_with_warmup,
)
from datasets import load_dataset

from sharpness.hessian_tracker import HessianTracker
from sharpness.metrics import (
    SharpnessMetrics,
    AdamDiagnostics,
    EdgeOfStabilityMetrics,
    compute_gradient_norm,
    compute_param_norm,
    compute_update_norm,
)
from utils.logging import EOSLogger, setup_logging


@dataclass
class TrainingConfig:
    """Training configuration from YAML."""
    model: Dict[str, Any]
    dataset: Dict[str, Any]
    training: Dict[str, Any]
    optimizer: Dict[str, Any]
    scheduler: Dict[str, Any]
    sharpness: Dict[str, Any]
    eos: Dict[str, Any]
    logging: Dict[str, Any]
    trainer: Dict[str, Any]
    
    @classmethod
    def from_yaml(cls, path: str) -> 'TrainingConfig':
        """Load config from YAML file."""
        with open(path, 'r') as f:
            data = yaml.safe_load(f)
        return cls(**data)


class LLMFinetuneModule(pl.LightningModule):
    """
    PyTorch Lightning module for LLM fine-tuning with edge-of-stability tracking.
    """
    
    def __init__(self, config: TrainingConfig):
        """
        Initialize the fine-tuning module.
        
        Args:
            config: Training configuration
        """
        super().__init__()
        self.config = config
        self.save_hyperparameters()
        
        # Setup logging
        os.makedirs(config.training.output_dir, exist_ok=True)
        self.logger_impl = EOSLogger(
            log_dir=os.path.join(config.training.output_dir, "logs"),
            console_enabled=config.logging.console.get("enabled", True),
            file_enabled=config.logging.file.get("enabled", True),
            file_format=config.logging.file.get("format", "jsonl"),
            tensorboard_enabled=config.logging.tensorboard.get("enabled", True),
            wandb_enabled=config.logging.wandb.get("enabled", False),
            wandb_project=config.logging.wandb.get("project"),
            wandb_entity=config.logging.wandb.get("entity"),
            wandb_name=config.logging.wandb.get("name"),
            wandb_tags=config.logging.wandb.get("tags"),
        )
        
        # Load model and tokenizer (will be done in setup() for proper device handling)
        self.model = None
        self.tokenizer = None
        
        # Hessian tracker
        self.hessian_tracker = HessianTracker(
            method=config.sharpness.get("method", "hutchinson"),
            hutchinson_samples=config.sharpness.hutchinson.get("num_samples", 20),
            power_iters=config.sharpness.get("power_max_iters", 20),
            power_tol=config.sharpness.get("power_tol", 1e-5),
            lanczos_iters=config.sharpness.get("lanczos_iters", 15),
            lanczos_krylov_dim=config.sharpness.get("lanczos_krylov_dim", 10),
            use_fp32=config.sharpness.get("use_fp32", True),
            block_size=config.sharpness.hutchinson.get("block_size", 0),
            param_subset=config.sharpness.get("param_subset", "all"),
        )
        
        # Edge-of-stability metrics
        self.eos_metrics = EdgeOfStabilityMetrics(
            sharpness_lr_ratio_threshold=config.eos.get("sharpness_lr_ratio_threshold", 2.0),
            sharpness_spike_threshold=config.eos.get("sharpness_spike_threshold", 2.0),
            loss_increase_threshold=config.eos.get("loss_increase_threshold", 0.1),
            grad_norm_spike_threshold=config.eos.get("grad_norm_spike_threshold", 2.0),
            window_size=10,
        )
        
        # Training state
        self.old_parameters: Dict[int, torch.Tensor] = {}
        self.train_dataloader = None
        self.microbatch_dataloader = None
        
    def setup(self, stage: Optional[str] = None):
        """Setup model, tokenizer, and datasets."""
        if stage == "fit" or stage is None:
            self._load_model_and_tokenizer()
            self._prepare_dataloaders()
    
    def _load_model_and_tokenizer(self):
        """Load pre-trained model and tokenizer."""
        model_name = self.config.model.name
        
        self.print(f"Loading model: {model_name}")
        self.tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            trust_remote_code=self.config.model.get("trust_remote_code", False)
        )
        
        # Set pad token if not exists
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        
        self.model = AutoModelForCausalLM.from_pretrained(
            model_name,
            trust_remote_code=self.config.model.get("trust_remote_code", False)
        )
        
        if self.config.model.get("gradient_checkpointing", False):
            self.model.gradient_checkpointing_enable()
    
    def _prepare_dataloaders(self):
        """Prepare training and validation dataloaders."""
        dataset_config = self.config.dataset
        
        self.print(f"Loading dataset: {dataset_config.name}")
        dataset = load_dataset(
            dataset_config.name,
            dataset_config.get("config", None),
            split=dataset_config.get("split", "train")
        )
        
        # Tokenization function
        def tokenize_function(examples):
            return self.tokenizer(
                examples["text"],
                truncation=True,
                max_length=dataset_config.get("max_length", 128),
                padding="max_length",
                return_tensors=None
            )
        
        # Tokenize dataset
        tokenized_dataset = dataset.map(
            tokenize_function,
            batched=True,
            num_proc=dataset_config.get("preprocessing_num_workers", 4),
            remove_columns=dataset.column_names,
            desc="Tokenizing dataset"
        )
        
        # Create dataloaders
        batch_size = self.config.training.batch_size
        
        # Main training dataloader
        self.train_dataloader = DataLoader(
            tokenized_dataset,
            batch_size=batch_size,
            shuffle=True,
            num_workers=dataset_config.get("preprocessing_num_workers", 4),
            pin_memory=True,
        )
        
        # Microbatch dataloader for Hessian computation (smaller batch)
        if self.config.sharpness.get("microbatch_size", 0):
            mb_size = self.config.sharpness.get("microbatch_size", min(2, batch_size // 2))
            self.microbatch_dataloader = DataLoader(
                tokenized_dataset,
                batch_size=mb_size,
                shuffle=False,
                num_workers=2,
                pin_memory=True,
            )
    
    def forward(self, input_ids, attention_mask=None, labels=None):
        """Forward pass."""
        outputs = self.model(
            input_ids=input_ids,
            attention_mask=attention_mask,
            labels=labels,
        )
        return outputs
    
    def training_step(self, batch, batch_idx):
        """Training step with edge-of-stability tracking."""
        input_ids = batch["input_ids"]
        attention_mask = batch.get("attention_mask")
        labels = input_ids.clone()  # For causal LM, labels are input_ids
        
        # Store old parameters for update norm computation
        if self.config.sharpness.enabled:
            for i, p in enumerate(self.model.parameters()):
                if p.requires_grad:
                    self.old_parameters[i] = p.data.detach().clone()
        
        # Forward pass
        outputs = self(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
        loss = outputs.loss
        
        # Log basic metrics
        self.log("train_loss", loss, prog_bar=True, sync_dist=True)
        
        # Compute Hessian sharpness periodically
        sharpness_metrics = None
        if (self.config.sharpness.enabled and 
            batch_idx % self.config.sharpness.get("compute_every_n_steps", 50) == 0):
            sharpness_metrics = self._compute_sharpness_metrics()
        
        # Compute Adam diagnostics
        adam_diagnostics = None
        if self.config.sharpness.enabled:
            adam_diagnostics = self._compute_adam_diagnostics()
        
        # Compute edge-of-stability metrics
        eos_data = {}
        if self.config.eos.enabled and sharpness_metrics and adam_diagnostics:
            eos_data = self.eos_metrics.compute(
                loss=loss.item(),
                sharpness=sharpness_metrics,
                adam_diag=adam_diagnostics,
                lr=self.optimizers().param_groups[0]['lr'],
                step=self.global_step
            )
        
        # Log all metrics via custom logger
        self._log_step_metrics(loss, sharpness_metrics, adam_diagnostics, eos_data)
        
        return loss
    
    def _compute_sharpness_metrics(self) -> Optional[SharpnessMetrics]:
        """Compute Hessian sharpness metrics."""
        if not self.microbatch_dataloader:
            return None
        
        try:
            # Get a microbatch for Hessian computation
            mb_batch = next(iter(self.microbatch_dataloader))
            mb_batch = {k: v.to(self.device) for k, v in mb_batch.items()}
            
            # Compute loss on microbatch
            input_ids = mb_batch["input_ids"]
            attention_mask = mb_batch.get("attention_mask")
            labels = input_ids.clone()
            
            with torch.set_grad_enabled(True):
                outputs = self(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
                loss = outputs.loss
                
                # Ensure loss requires grad
                if not loss.requires_grad:
                    loss = loss * 1.0
                
                # Compute sharpness
                sharpness_metrics = self.hessian_tracker.compute(self.model, loss)
            
            return sharpness_metrics
            
        except Exception as e:
            self.print(f"Error computing sharpness: {e}")
            return None
    
    def _compute_adam_diagnostics(self) -> Optional[AdamDiagnostics]:
        """Compute Adam optimizer diagnostics."""
        optimizer = self.optimizers()
        
        if not hasattr(optimizer, 'state_dict'):
            return None
        
        # Compute gradients and parameter norms
        grad_norm = compute_gradient_norm(self.model.parameters())
        param_norm = compute_param_norm(self.model.parameters())
        
        # Compute update norm
        update_norm = 0.0
        if self.old_parameters:
            update_norm = compute_update_norm(self.model.parameters(), self.old_parameters)
        
        # Extract Adam state for effective learning rate computation
        effective_lrs = []
        momentums = []
        variances = []
        
        for i, p in enumerate(self.model.parameters()):
            if p.requires_grad and i in optimizer.state:
                state = optimizer.state[p]
                
                # Adam parameters
                exp_avg = state.get('exp_avg', None)  # First moment (m)
                exp_avg_sq = state.get('exp_avg_sq', None)  # Second moment (v)
                
                if exp_avg is not None and exp_avg_sq is not None:
                    # Bias correction
                    step = state.get('step', 1)
                    beta1, beta2 = self.config.optimizer.betas
                    
                    bias_correction1 = 1 - beta1 ** step
                    bias_correction2 = 1 - beta2 ** step
                    
                    # Corrected moments
                    m_hat = exp_avg / bias_correction1
                    v_hat = exp_avg_sq / bias_correction2
                    
                    # Effective learning rate: lr / (sqrt(v_hat) + eps)
                    lr = self.config.optimizer.lr
                    eps = self.config.optimizer.eps
                    eff_lr = lr / (torch.sqrt(v_hat) + eps)
                    
                    effective_lrs.extend(eff_lr.flatten().cpu().tolist())
                    momentums.extend(m_hat.flatten().cpu().tolist())
                    variances.extend(v_hat.flatten().cpu().tolist())
        
        # Compute statistics
        import numpy as np
        
        adam_diagnostics = AdamDiagnostics(
            grad_norm=grad_norm,
            param_norm=param_norm,
            update_norm=update_norm,
            median_momentum=float(np.median(momentums)) if momentums else None,
            median_variance=float(np.median(variances)) if variances else None,
            median_eff_lr=float(np.median(effective_lrs)) if effective_lrs else None,
            mean_eff_lr=float(np.mean(effective_lrs)) if effective_lrs else None,
            median_step_ratio=float(update_norm / param_norm) if param_norm > 0 else None,
        )
        
        return adam_diagnostics
    
    def _log_step_metrics(
        self,
        loss: torch.Tensor,
        sharpness: Optional[SharpnessMetrics],
        adam_diag: Optional[AdamDiagnostics],
        eos_data: Dict[str, Any]
    ):
        """Log all metrics for current step."""
        metrics = {
            "step": self.global_step,
            "loss": loss.item(),
            "epoch": self.current_epoch,
        }
        
        # Logging config
        if adam_diag:
            metrics.update(adam_diag.to_dict())
        
        if sharpness:
            metrics.update(sharpness.to_dict())
        
        if eos_data:
            metrics.update(eos_data)
        
        # Optimizer settings
        opt = self.optimizers()
        metrics["lr"] = opt.param_groups[0]['lr']
        
        # Log
        self.logger_impl.log(metrics, step=self.global_step)
    
    def configure_optimizers(self):
        """Configure optimizer and learning rate scheduler."""
        # Separate weight decay parameters
        no_decay = ["bias", "LayerNorm.weight", "layernorm.weight"]
        optimizer_grouped_parameters = [
            {
                "params": [
                    p for n, p in self.model.named_parameters()
                    if not any(nd in n.lower() for nd in no_decay)
                ],
                "weight_decay": self.config.optimizer.weight_decay,
            },
            {
                "params": [
                    p for n, p in self.model.named_parameters()
                    if any(nd in n.lower() for nd in no_decay)
                ],
                "weight_decay": 0.0,
            },
        ]
        
        # Create optimizer
        optimizer = AdamW(
            optimizer_grouped_parameters,
            lr=self.config.optimizer.lr,
            betas=tuple(self.config.optimizer.betas),
            eps=self.config.optimizer.eps,
        )
        
        # Create scheduler
        num_training_steps = self.config.training.max_steps
        
        if self.training and self.trainer.estimated_stepping_batches:
            num_training_steps = self.trainer.estimated_stepping_batches
        
        warmup_steps = self.config.scheduler.get("warmup_steps", 0)
        
        scheduler_name = self.config.scheduler.get("name", "constant")
        
        if scheduler_name == "linear":
            scheduler = get_linear_schedule_with_warmup(
                optimizer,
                num_warmup_steps=warmup_steps,
                num_training_steps=num_training_steps
            )
        elif scheduler_name == "cosine":
            scheduler = get_cosine_schedule_with_warmup(
                optimizer,
                num_warmup_steps=warmup_steps,
                num_training_steps=num_training_steps
            )
        else:
            # Constant scheduler
            scheduler = get_linear_schedule_with_warmup(
                optimizer,
                num_warmup_steps=warmup_steps,
                num_training_steps=num_training_steps
            )
            # Use constant LR after warmup
            def lr_lambda(step):
                if step < warmup_steps:
                    return float(step) / float(max(1, warmup_steps))
                return 1.0
            scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)
        
        return {
            "optimizer": optimizer,
            "lr_scheduler": {
                "scheduler": scheduler,
                "interval": "step",
                "frequency": 1,
            },
        }
    
    def on_train_end(self):
        """Handle training end."""
        # Log final summary
        summary = self.eos_metrics.get_summary()
        self.logger_impl.log_metrics_summary(summary)
        self.logger_impl.close()


def train(config_path: str):
    """
    Main training function.
    
    Args:
        config_path: Path to configuration YAML file
    """
    # Load config
    config = TrainingConfig.from_yaml(config_path)
    
    # Setup logging
    logger = setup_logging(
        log_level=config.logging.console.get("level", "INFO"),
        log_file=os.path.join(config.training.output_dir, "training.log")
    )
    logger.info(f"Loaded config from {config_path}")
    logger.info(f"Output directory: {config.training.output_dir}")
    
    # Set random seeds
    pl.seed_everything(config.training.seed)
    
    # Create model
    model = LLMFinetuneModule(config)
    
    # Setup callbacks
    callbacks = []
    
    # Model checkpointing
    checkpoint_callback = ModelCheckpoint(
        dirpath=os.path.join(config.training.output_dir, "checkpoints"),
        filename="checkpoint-{step}",
        save_top_k=-1,
        every_n_train_steps=config.training.get("save_every_n_steps", 500),
        save_last=True,
    )
    callbacks.append(checkpoint_callback)
    
    # Learning rate monitoring
    callbacks.append(LearningRateMonitor(logging_interval="step"))
    
    # Create trainer
    trainer = pl.Trainer(
        max_steps=config.training.max_steps,
        accelerator=config.trainer.get("accelerator", "auto"),
        precision=config.trainer.get("precision", "32"),
        devices=config.trainer.get("devices", 1),
        accumulate_grad_batches=config.trainer.get("accumulate_grad_batches", 1),
        callbacks=callbacks,
        enable_progress_bar=config.trainer.get("enable_progress_bar", True),
        log_every_n_steps=config.training.get("log_every_n_steps", 10),
        val_check_interval=config.training.get("eval_every_n_steps", 50),
        default_root_dir=config.training.output_dir,
        deterministic=config.training.get("deterministic", False),
    )
    
    # Train
    logger.info("Starting training...")
    trainer.fit(model)
    
    logger.info("Training complete!")
    logger.info(f"Model saved to {config.training.output_dir}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="LLM Fine-tuning with Edge-of-Stability Analysis")
    parser.add_argument(
        "--config",
        type=str,
        default="configs/finetune.yaml",
        help="Path to configuration file"
    )
    
    args = parser.parse_args()
    
    train(args.config)