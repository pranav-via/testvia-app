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

---

# Cosmology Pipeline: DESI DR2 + Cobaya + FLRW with Metric Fluctuations

This repository also includes a cosmology inference pipeline for analyzing Dark Energy Spectroscopic Instrument (DESI) Data Release 2 (DR2) BAO measurements using the **Cobaya** Bayesian inference framework, with support for fitting standard FLRW cosmology and parametric metric fluctuation extensions.

## Features

- **DESI DR2 Data Acquisition**: Automated downloading and verification of DESI DR2 likelihood products
  - BAO measurements (single tracer: LRG)
  - Covariance matrices and metadata
  - Window functions for full-shape extensions
  - Checksum verification and caching

- **Cobaya Likelihood Implementation**: Native Cobaya `Likelihood` class for DESI DR2 BAO
  - Computes D_M(z)/r_d and D_H(z)/r_d from theory code
  - Efficient Cholesky-based likelihood evaluation
  - Configurable tracer/bin selection

- **FLRW + Metric Fluctuations**: Parametric extensions to standard cosmology
  - Distance modulation: D_M(z) → D_M(z) × [1 + ε_DM × f(z)]
  - Hubble modulation: D_H(z) → D_H(z) × [1 + ε_H × g(z)]
  - Redshift-dependent basis functions (constant or linear in z)

- **Multiple Samplers**: Support for various sampling strategies
  - Hamiltonian MC-like adaptive proposal
  - Standard Metropolis-Hastings MCMC
  - Convergence diagnostics (R-1, covariance adaptation)

- **Theory Code Integration**: Compatible with CAMB and CLASS
  - Automatic fallback logic
  - BAO-specific derived parameters

## Installation

```bash
# Clone repository
git clone <repository-url>
cd testvia-app

# Install all dependencies (ML + Cosmology)
pip install -r requirements.txt

# Or install cosmology dependencies only:
pip install cobaya getdist astropy fitsio requests camb
```

## Quick Start

### 1. Fetch DESI DR2 Data

For production use (downloads official DESI DR2 files):
```bash
python -m src.cosmology.run_cobaya fetch
```

For testing with mock data (no download required):
```bash
python -m src.cosmology.run_cobaya fetch --mock
```

### 2. Run Inference

Run with mock data for quick testing:
```bash
python -m src.cosmology.run_cobaya run --mock
```

Run with real DESI DR2 data:
```bash
python -m src.cosmology.run_cobaya run --data-dir ~/.cache/desi_dr2
```

### 3. Analyze Results

Results are saved to `outputs/cosmology/desi_dr2_bao/`:
- Chain files (HDF5 format)
- Configuration files (YAML + JSON)
- Convergence diagnostics
- GetDist-compatible output for plotting

Use GetDist to analyze chains:
```python
from getdist import MCSamples, plots
import getdist.plots as gdplt

# Load samples
samples = MCSamples(samples=outputs/cosmology/desi_dr2_bao/chain_1.txt)

# Create corner plot
g = plots.get_subplot_plotter()
g.triangle_plot(samples, ['H0', 'omegach2', 'epsilon_dm', 'epsilon_dh'])
```

## Configuration

### Cobaya Configuration File

Edit `configs/cobaya_desi_dr2_flrw.yaml` to customize:

```yaml
# Enable/disable metric fluctuations
likelihood:
  desi_dr2_bao.DesiDR2BAO:
    enable_metric_fluctuations: true
    power_dm: 0  # 0=const, 1=linear in z
    power_dh: 0

# Parameter priors
params:
  epsilon_dm:
    prior: {min: -0.2, max: 0.2}
    # Set value: 0.0 to fix (FLRW-only)

  # Add redshift-dependent fluctuations:
  # alpha_dm:
  #   prior: {min: -1.0, max: 1.0}
```

### Command-Line Options

```bash
# Select theory code
python -m src.cosmology.run_cobaya run --mock --theory camb  # or classy

# Choose sampler (Hamiltonian MC recommended)
python -m src.cosmology.run_cobaya run --mock --sampler mcmc

# Disable metric fluctuations (FLRW only)
python -m src.cosmology.run_cobaya run --mock --no-fluctuations

# Enable redshift-dependent fluctuations
python -m src.cosmology.run_cobaya run --mock --redshift-dependence

# Resume from previous run
python -m src.cosmology.run_cobaya run --mock --resume

# Specify custom output directory
python -m src.cosmology.run_cobaya run --mock --output-dir outputs/my_run
```

## Metric Fluctuation Model

The model extends FLRW with parametric distance and expansion modulations:

### Distance Modulation
```
D_M(z) → D_M(z) × [1 + ε_DM × (1 + α_DM × (z - z_pivot)/z_pivot)]
```

### Hubble Distance Modulation
```
D_H(z) → D_H(z) × [1 + ε_H × (1 + α_H × (z - z_pivot)/z_pivot)]
```

where:
- `ε_DM`, `ε_H`: Base fluctuation amplitudes
- `α_DM`, `α_H`: Redshift dependence coefficients (optional)
- `z_pivot`: Reference redshift (default: 0.5)

### Parameter Interpretations

| Parameter | FLRW | Physics |
|-----------|------|---------|
| ε_DM, ε_H | 0 | No metric fluctuations (standard cosmology) |
| ε_DM > 0 | > 0 | Distances larger than FLRW prediction |
| ε_H < 0 | < 0 | Expansion faster than FLRW prediction |
| α_* ≠ 0 | ≠ 0 | Fluctuation amplitude varies with redshift |

## Testing

Run unit tests for data fetching and loading:
```bash
python -m pytest tests/test_desi_fetch_and_load.py -v
```

Run smoke tests for Cobaya integration:
```bash
python -m pytest tests/test_cobaya_smoke.py -v
```

## Project Structure

```
src/cosmology/
├── __init__.py                      # Package exports
├── desi_dr2_fetch.py                # Data downloading
├── desi_dr2_io.py                   # Data parsing
├── models/
│   └── flrw_metric_fluctuations.py  # Parameter definitions
├── likelihoods/
│   ├── __init__.py
│   └── desi_dr2_bao.py             # Cobaya likelihood
├── theory_wrappers.py               # CAMB/CLASS integration
└── run_cobaya.py                   # CLI entrypoint

configs/
└── cobaya_desi_dr2_flrw.yaml        # Cobaya config

tests/
├── test_desi_fetch_and_load.py      # Data I/O tests
└── test_cobaya_smoke.py             # Cobaya integration tests
```

## Data Products

The pipeline uses the following DESI DR2 products:

1. **BAO Data Vector**: `desi_dr2_lrg_bao_datavector.fits`
   - Redshift bins (z_eff)
   - D_M/r_d and D_H/r_d measurements

2. **Covariance Matrix**: `desi_dr2_lrg_bao_covariance.fits`
   - Full 6×6 covariance for 2 observables × 3 redshift bins

3. **Metadata**: `desi_dr2_bao_metadata.yaml`
   - Redshift bin definitions
   - Tracer information
   - References

## Theory Codes

### CAMB (Recommended)
- Fast and mature
- Excellent BAO support
- Easy Python integration

Install: `pip install camb`

### CLASS (Alternative)
- More flexible for non-standard physics
- Good for testing modified gravity

Install: `pip install classy`

## Troubleshooting

### Missing DESI Data
```
Error: Data directory not found
```
Solution: Run `python -m src.cosmology.run_cobaya fetch --mock`

### Cobaya Not Found
```
ModuleNotFoundError: No module named 'cobaya'
```
Solution: `pip install cobaya`

### CAMB/CLASS Not Found
```
ModuleNotFoundError: No module named 'camb'
```
Solution: `pip install camb` (or `classy` for CLASS)

### Slow Sampling
- Use mock data for testing: `--mock`
- Reduce accuracy settings in theory code
- Start with fewer redshift bins
- Check parameter priors are reasonable

## References

1. DESI Collaboration (2024). "DESI DR2 BAO measurements". arXiv:XXXX.XXXXX
2. Torrado, J., & Lewis, A. (2021). "Cobaya: Code for Bayesian Analysis". JCAP.
3. Lewis, A., & Bridle, S. (2002). "Cosmological parameters from CMB and other data". PhysRevD.

## References

1. Cohen, J. M., et al. (2021). "Gradient descent finds global minima of deep neural networks." ICML.
2. Jastrzebski, S., et al. (2020). "Three mechanisms of weight decay regularization." ICLR.
3. Yang, G., et al. (2022). "The edge of stability." NeurIPS.

---

# CodeLearn - Mobile Coding Learning App

This repository also includes a **standalone mobile coding learning app** built with React Native and Expo. The app allows users to code on the go with built-in JavaScript execution.

## Features

- **Project Management**: Create, rename, delete multiple coding projects
- **Code Editor**: WebView-based editor with syntax highlighting using CodeMirror
- **File Management**: Add, rename, and delete files within projects
- **On-Device Execution**: Run JavaScript code directly on your device (offline)
- **Terminal Output**: View console output, errors, and execution time
- **Dark/Light Theme**: Customize your coding experience
- **Editor Settings**: Adjustable font size, tab size, and word wrap

## Installation & Setup

### Prerequisites

- Node.js 20+. Use the provided `.nvmrc`: `nvm use` or `nvm install`
- Expo CLI: `npm install -g expo-cli`
- For iOS: Xcode (on macOS) or use Expo Go
- For Android: Android Studio with SDK or use Expo Go

### Quick Start

```bash
# Navigate to the mobile directory
cd mobile

# Install dependencies
npm install

# Start the development server
npx expo start

# On another terminal, run on your preferred platform:
npx expo start --ios      # iOS Simulator (requires macOS)
npx expo start --android  # Android Emulator or connected device
npx expo start --web      # Web browser
```

### Using Expo Go (Easiest)

1. Install the **Expo Go** app on your mobile device (iOS/Android)
2. Run `npx expo start`
3. Scan the QR code with Expo Go
4. Your app will load on your device

### Running on Emulator/Simulator

#### iOS (macOS only)
```bash
npx expo start --ios
```

#### Android
```bash
# Start Android Studio and launch an emulator first
npx expo start --android
```

## App Usage

### Creating a Project
1. Open the app and tap the **+** button
2. Enter a project name
3. A new project with `main.js` will be created

### Writing Code
1. Tap on a project to open it
2. The editor loads with syntax highlighting
3. Write or edit your JavaScript code
4. Changes are auto-saved

### Running Code
1. Open a project and write your code
2. Tap the **Play** button in the editor header
3. View output, errors, and execution time in the Run screen

### Managing Files
1. In the editor, tap the file name dropdown
2. Tap the **+** to create new files
3. Long-press a file or tap the **X** to delete it

### Settings
- Navigate to the Settings tab
- Toggle dark/light theme
- Adjust font size (10-24)
- Set tab size (2 or 4 spaces)
- Enable/disable word wrap

## Current Limitations (MVP)

- **JavaScript only**: Only JavaScript can be executed on-device
- **No autocomplete**: Basic syntax highlighting only
- **No debugger**: Output is console-based
- **Execution timeout**: 5-second limit for safety

## Future Enhancements

Planned features include:
- Python execution (via Pyodide WASM)
- TypeScript support (with transpilation)
- Code autocomplete
- Multiple file tabs
- Import/export projects (zip)
- Cloud execution for other languages
- Built-in tutorials and lessons

## Project Structure

```
mobile/
├── src/
│   ├── App.tsx              # App entry point
│   ├── navigation/          # React Navigation setup
│   ├── screens/             # Screen components
│   │   ├── ProjectsScreen.tsx
│   │   ├── EditorScreen.tsx
│   │   ├── RunScreen.tsx
│   │   └── SettingsScreen.tsx
│   ├── components/          # Reusable components
│   │   └── CodeEditorWebView.tsx
│   ├── services/            # Business logic
│   │   ├── projectStore.ts  # Project/file persistence
│   │   └── runner.ts        # Code execution
│   ├── theme/               # Styling configuration
│   └── types/               # TypeScript types
├── assets/                  # Expo assets (icons, splash)
├── package.json             # Dependencies
├── app.json                 # Expo config
└── tsconfig.json            # TypeScript config
```

## Technical Details

### Storage
- **Metadata**: AsyncStorage for project list and settings
- **File Contents**: expo-file-system for actual code files
- **Location**: `FileSystem.documentDirectory/projects/`

### Code Execution
- Uses JavaScript `eval()` wrapped in async function
- Console output is captured and redirected
- 5-second timeout for safety
- Error boundary catches and displays errors

### Editor
- CodeMirror 6 loaded via CDN in WebView
- Message bridge between React Native and WebView
- Debounced change detection (300ms)
- Supports JavaScript, Python, TypeScript, HTML, CSS, JSON syntax

### Navigation
- Bottom tab navigation for main screens
- Stack navigation for editor and run screens
- Type-safe navigation with TypeScript

## Troubleshooting

###Metro bundler issues
```bash
cd mobile
npm start -- --clear
```

### iOS build fails
```bash
cd mobile
rm -rf ios/Pods ios/Podfile.lock
npx pod-install
npx expo start --ios
```

### Android build fails
```bash
cd mobile
npx expo start --android --clear
```

### WebView not loading
- Ensure you have an internet connection (CodeMirror loads from CDN)
- Check emulator/simulator network settings

## License

MIT License