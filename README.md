# Edge-of-Stability Analysis for Adam Optimizer in LLM Fine-Tuning

This repository implements edge-of-stability (EOS) analysis for Adam/AdamW optimizer during large language model (LLM) fine-tuning. It tracks Hessian sharpness metrics and provides comprehensive diagnostics about optimization stability.

## Features

- **Hessian Tracking**: Multiple efficient Hessian estimation methods
  - **Hutchinson trace**: Unbiased trace estimation using Rademacher vectors
  - Power iteration: Largest eigenvalue (λ_max) estimation
  - Lanczos algorithm: More accurate spectral estimation

- **Adam Diagnostics**: Per-parameter effective learning rate tracking
  - Momentum statistics
  - Variance statistics
  - Effective learning rate distribution

- **Edge-of-Stability Signals**: Real-time stability indicators
  - Sharpness × LR product
  - Adam-adjusted effective LR × sharpness
  - Sharpness spikes
  - Loss increases
  - Gradient norm spikes

- **Flexible Configuration**: YAML-based configuration for easy experimentation

- **PyTorch Lightning Integration**: Scalable training with multi-GPU support

## Installation

```bash
# Clone repository
git clone <repository-url>
cd testvia-app

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

### 1. Basic Usage

```bash
# Run fine-tuning with default configuration
python src/train_finetune.py --config configs/finetune.yaml
```

### 2. Configuration

Edit `configs/finetune.yaml` to customize:

```yaml
# Model and dataset
model:
  name: "gpt2"  # Use small models for efficient Hessian computation

dataset:
  name: "wikitext"
  config: "wikitext-2-raw-v1"

# Optimizer settings
optimizer:
  name: "adamw"
  lr: 5.0e-5
  betas: [0.9, 0.999]

# Hessian computation settings
sharpness:
  enabled: true
  method: "hutchinson"  # Options: hutchinson, power, lanczos
  hutchinson:
    num_samples: 20  # More samples = more accurate but slower
  compute_every_n_steps: 50  # Compute Hessian every N steps

# Edge-of-stability thresholds
eos:
  enabled: true
  sharpness_lr_ratio_threshold: 2.0  # lr * lambda_max > threshold indicates instability
```

### 3. Output Interpretation

#### Logged Metrics

**Basic Training Metrics:**
- `loss`: Training loss
- `grad_norm`: L2 norm of gradients
- `param_norm`: L2 norm of parameters
- `update_norm`: L2 norm of parameter updates
- `step_ratio`: `||update|| / ||params||`

**Sharpness Metrics:**
- `lambda_max`: Largest Hessian eigenvalue (top sharpness)
- `hutchinson_trace`: Estimated trace of Hessian
- `hutchinson_variance`: Variance of trace estimate

**Adam Diagnostics:**
- `median_momentum`: Median of bias-corrected first moments
- `median_variance`: Median of bias-corrected second moments
- `median_eff_lr`: Median effective learning rate: `lr / (sqrt(v_hat) + eps)`
- `mean_eff_lr`: Mean effective learning rate

**Edge-of-Stability Metrics:**
- `sharpness_lr_product`: `λ_max × lr` (SGD-style stability indicator)
- `adam_eff_lr_sharpness`: `λ_max × median_eff_lr` (Adam-adjusted indicator)
- `sharpness_normalized`: `λ_max / ||params||²`

**EOS Signals (binary):**
- `signal_high_sharpness_lr`: High sharpness × LR product
- `signal_sharpness_spike`: Sudden increase in sharpness
- `signal_loss_increase`: Loss is increasing
- `signal_grad_norm_spike`: Sudden increase in gradient norm
- `signal_near_edge_of_stability`: ANY of the above signals triggered

#### Interpreting Results

**Stable Training:**
- `signal_near_edge_of_stability ≈ 0` most of the time
- `sharpness_lr_product` remains below threshold (default: 2.0)
- Loss decreases steadily

**Near Edge-of-Stability:**
- `signal_near_edge_of_stability = 1` sporadically
- `sharpness_lr_product` approaches or exceeds threshold
- Gradient norm oscillations may occur

**Unstable Training:**
- `signal_near_edge_of_stability = 1` frequently
- Loss increases or oscillates
- Large spikes in `sharpness_lr_product`

## Advanced Usage

### Hessian Computation Methods

#### Hutchinson Trace (Recommended for Large Models)
```yaml
sharpness:
  method: "hutchinson"
  hutchinson:
    num_samples: 20  # Increase for more accurate estimates
```
- Unbiased trace estimation
- Memory efficient
- Good for very large models

#### Power Iteration
```yaml
sharpness:
  method: "power"
  power_max_iters: 20
  power_tol: 1e-5
```
- Estimates largest eigenvalue λ_max
- Simple and fast
- Good for tracking top sharpness

#### Lanczos
```yaml
sharpness:
  method: "lanczos"
  lanczos_iters: 15
  lanczos_krylov_dim: 10
```
- More accurate spectrum estimation
- More computationally expensive
- Good for detailed analysis

### Parameter Subsets

For large models, compute Hessian on subsets:

```yaml
sharpness:
  param_subset: "last_layer"  # Options: all, last_layer, lora_only, embed_only
```

- `all`: All parameters (most expensive)
- `last_layer`: Only final linear layer (very cheap)
- `lora_only`: Only LoRA parameters (if using LoRA)
- `embed_only`: Only embedding layers

### Performance Tips

1. **Use smaller models** (GPT-2 small, TinyLlama) for initial testing
2. **Reduce Hutchinson samples** (10-20) for faster iteration
3. **Microbatch Hessian** computation:
   ```yaml
   sharpness:
     microbatch_size: 2  # Use smaller batch for Hessian
   ```
4. **Compute less frequently**:
   ```yaml
   sharpness:
     compute_every_n_steps: 100
   ```

## Outputs

### File Structure

```
outputs/
├── logs/
│   ├── metrics_YYYYMMDD_HHMMSS.jsonl  # All metrics (JSONL format)
│   └── tensorboard/                   # TensorBoard logs
├── checkpoints/                       # Model checkpoints
└── training.log                       # Training log
```

### Visualization

View metrics in TensorBoard:

```bash
tensorboard --logdir outputs/logs/tensorboard
```

Or analyze the JSONL file:

```python
import pandas as pd

# Read metrics
df = pd.read_json('outputs/logs/metrics_*.jsonl', lines=True)

# Plot loss vs sharpness
import matplotlib.pyplot as plt
plt.figure(figsize=(12, 4))

plt.subplot(1, 3, 1)
plt.plot(df['step'], df['loss'])
plt.xlabel('Step')
plt.ylabel('Loss')

plt.subplot(1, 3, 2)
plt.plot(df['step'], df['lambda_max'])
plt.xlabel('Step')
plt.ylabel('λ_max (Sharpness)')

plt.subplot(1, 3, 3)
plt.plot(df['step'], df['sharpness_lr_product'])
plt.axhline(y=2.0, color='r', linestyle='--', label='EOS Threshold')
plt.xlabel('Step')
plt.ylabel('λ_max × lr')
plt.legend()

plt.tight_layout()
plt.savefig('eos_analysis.png')
```

## Smoke Test Run

For quick validation:

```yaml
# In configs/finetune.yaml
training:
  max_steps: 200  # Short run
  batch_size: 2

sharpness:
  compute_every_n_steps: 20
  hutchinson:
    num_samples: 10  # Faster computation
```

Run:
```bash
python src/train_finetune.py --config configs/finetune.yaml
```

Expected output:
- Metrics logged to `outputs/logs/metrics_*.jsonl`
- `lambda_max` positive and not NaN
- Power iteration converges (residual < tolerance)
- All fields present in log file

## Technical Details

### Edge-of-Stability Theory

The edge of stability refers to the regime where:

```
sharpness × lr ≈ O(1/μ)
```

where:
- `sharpness` = λ_max (largest Hessian eigenvalue)
- `lr` = learning rate
- `μ` = strong convexity parameter

For Adam, this is adjusted by the effective per-parameter learning rate:

```
lr_eff = lr / (sqrt(v_hat) + eps)
sharpness × lr_eff ≈ threshold
```

When the product exceeds the threshold, optimization becomes unstable.

### Hessian Computation

All methods avoid explicitly forming the Hessian matrix (infeasible for LLMs):

**Hessian-Vector Product (HVP):**
```
Hv = ∇²L · v = ∇(∇L · v)
```
Computed using double autograd.

**Hutchinson's Method:**
```
Tr(H) ≈ (1/n) Σ v_i^T · H · v_i,  v_i ∼ Rademacher(±1)
```
Unbiased, variance decreases with more samples.

## Citation

If you use this code, please cite:

```bibtex
@software{eos_adam_llm,
  title = {Edge-of-Stability Analysis for Adam Optimizer in LLM Fine-Tuning},
  author = {Your Name},
  year = {2024},
  url = {https://github.com/yourusername/testvia-app}
}
```

## References

1. Cohen, J. M., et al. (2021). "Gradient descent finds global minima of deep neural networks." ICML.
2. Jastrzebski, S., et al. (2020). "Three mechanisms of weight decay regularization." ICLR.
3. Yang, G., et al. (2022). "The edge of stability." NeurIPS.

## License

MIT License