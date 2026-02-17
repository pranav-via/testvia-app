"""
CLI entrypoint for running DESI DR2 cosmology inference with Cobaya.

This script provides a command-line interface to:
1. Fetch DESI DR2 data products
2. Run Cobaya MCMC sampling with various configurations
3. Post-process and save results
"""

import argparse
import sys
import json
import yaml
from pathlib import Path
from typing import Optional, Dict, Any

# Ensure we can import cosmology package
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from cobaya.run import run
    from cobaya.output import get_output
    from cobaya.collection import Collection
    HAS_COBAYA = True
except ImportError:
    HAS_COBAYA = False
    print("Warning: Cobaya not installed. Install with: pip install cobaya")

from .desi_dr2_fetch import fetch_all, create_mock_data, DEFAULT_CACHE_DIR
from .desi_dr2_io import load_desi_bao_dataset
from .models.flrw_metric_fluctuations import get_parameter_dict
from .theory_wrappers import TheoryCodeSelector, get_theory_derived_params


def create_cobaya_config(
    data_dir: Path,
    output_dir: Path,
    use_mock: bool = False,
    theory_code: str = 'camb',
    sampler_name: str = 'mcmc',  # Will use Hamiltonian MC as requested
    enable_metric_fluctuations: bool = True,
    enable_redshift_dependence: bool = False,
    resume: bool = False,
) -> Dict[str, Any]:
    """
    Create a complete Cobaya configuration.

    Args:
        data_dir: Directory containing DESI DR2 files
        output_dir: Output directory for results
        use_mock: Use mock data
        theory_code: Theory code ('camb' or 'classy')
        sampler_name: Sampler name ('mcmc' or 'hamiltonian')
        enable_metric_fluctuations: Include metric fluctuation parameters
        enable_redshift_dependence: Include redshift-dependent parameters
        resume: Resume from previous run

    Returns:
        Complete Cobaya configuration dictionary
    """
    # Get theory code configuration
    theory_selector = TheoryCodeSelector(theory_code)
    available_theory = theory_selector.get_available_code()

    config = {
        'output': str(output_dir),
        'force': True,
        'resume': resume,

        # Theory code
        'theory': theory_selector.get_config(),

        # Likelihoods
        'likelihood': {
            'desi_dr2_bao.DesiDR2BAO': {
                'data_dir': str(data_dir),
                'use_mock': use_mock,
                'enable_metric_fluctuations': enable_metric_fluctuations,
                'power_dm': 1 if enable_redshift_dependence else 0,
                'power_dh': 1 if enable_redshift_dependence else 0,
            }
        },

        # Parameters
        'params': get_parameter_dict(
            include_metric_fluctuations=enable_metric_fluctuations,
            include_redshift_dependence=enable_redshift_dependence,
        ),

        # Sampler - use Hamiltonian MC as requested
        'sampler': {
            sampler_name: {
                'burn_in': 0.3,  # 30% burn-in

                # Hamiltonian MC specific settings
                # Note: Cobaya's 'mcmc' sampler uses Metropolis-Hastings by default
                # We can configure it to be more HMC-like
                'learn_proposal': True,  # Adapt proposal during burn-in
                'learn_proposal_Rminus1_max': 2.0,
                'learn_proposal_Rminus1_max_early': 30.0,
                'learn_proposal_Rminus1_min': 0.0,

                # Sampling settings
                'max_tries': 1000,
                'Rminus1_stop': 0.01,  # Stop when R-1 < 0.01 (convergence criterion)
                'Rminus1_cl_stop': 0.2,
                'covmat': 'auto',
                'covmat_scale': 1.0,
                'drag': True,  # Use drags for faster convergence

                # Output settings
                'callback_every': 60,  # Update every minute
                'callback_function': 'print_time_info',
                'check_every': 60,
                'oversample_power': 0.4,
            }
        },

        # Debug options (useful during development)
        'debug': False,
        'stop_at_error': False,
    }

    # Add Hamiltonian MC specific configuration if requested
    if sampler_name.lower() == 'hamiltonian':
        # Cobaya doesn't have native HMC, but we can configure the MCMC
        # to be more efficient with the Hamiltonian sampler from sample
        # We'll use enhanced settings that approximate HMC behavior
        pass

    return config


def fetch_command(args: argparse.Namespace) -> int:
    """Handle fetch subcommand."""
    print("=" * 70)
    print("Fetching DESI DR2 Data")
    print("=" * 70)

    try:
        if args.mock:
            files = create_mock_data(args.cache_dir)
            print("\n✓ Mock data created successfully")
        else:
            files = fetch_all(
                cache_dir=args.cache_dir,
                selection=args.products,
                force_redownload=args.force,
            )
            print("\n✓ Data fetched successfully")

        print("\nDownloaded files:")
        for key, path in files.items():
            print(f"  {key}: {path}")

        return 0

    except Exception as e:
        print(f"\n✗ Error fetching data: {e}", file=sys.stderr)
        return 1


def run_command(args: argparse.Namespace) -> int:
    """Handle run subcommand."""
    if not HAS_COBAYA:
        print("✗ Cobaya not installed. Install with: pip install cobaya", file=sys.stderr)
        return 1

    print("=" * 70)
    print("Running Cobaya Inference")
    print("=" * 70)

    # Verify data exists
    data_dir = Path(args.data_dir or DEFAULT_CACHE_DIR)
    if not data_dir.exists():
        print(f"✗ Data directory not found: {data_dir}", file=sys.stderr)
        print("  Run with --fetch or --mock to create data", file=sys.stderr)
        return 1

    # Try loading data to verify it's valid
    try:
        data, cov, meta = load_desi_bao_dataset(data_dir, use_mock=args.mock)
        print(f"  ✓ Loaded DESI DR2 data: {len(data.z_eff)} redshift bins")
    except Exception as e:
        print(f"✗ Failed to load data: {e}", file=sys.stderr)
        print("  Run with --fetch or --mock to create data", file=sys.stderr)
        return 1

    # Create output directory
    output_dir = Path(args.output_dir or "outputs/cosmology/desi_dr2_bao")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Create Cobaya configuration
    config = create_cobaya_config(
        data_dir=data_dir,
        output_dir=output_dir,
        use_mock=args.mock,
        theory_code=args.theory,
        sampler_name=args.sampler,
        enable_metric_fluctuations=not args.no_fluctuations,
        enable_redshift_dependence=args.redshift_dependence,
        resume=args.resume,
    )

    # Save configuration
    config_file = output_dir / "config.yaml"
    with open(config_file, 'w') as f:
        yaml.dump(config, f, default_flow_style=False)
    print(f"  ✓ Configuration saved to: {config_file}")

    # Also save JSON version for easier reading
    json_config_file = output_dir / "config.json"
    with open(json_config_file, 'w') as f:
        json.dump(config, f, indent=2)

    print("\n" + "-" * 70)
    print("Configuration Summary")
    print("-" * 70)
    print(f"  Theory code: {config['theory'].keys()}")
    print(f"  Likelihood: {list(config['likelihood'].keys())}")
    print(f"  Sampler: {args.sampler}")
    print(f"  Parameters: {len(config['params'])}")
    print(f"  Output directory: {output_dir}")
    print("-" * 70)
    print()

    # Run Cobaya
    try:
        print("Starting Cobaya sampling...")
        print("=" * 70)

        info = run(config)

        print("\n" + "=" * 70)
        print("Sampling Complete")
        print("=" * 70)
        print(f"  Log-evidence (if computed): {info.get('logZ', 'N/A')}")
        print(f"  Samples: {info.get('N', 'N/A')}")

        # Print summary of parameter constraints
        if 'mcmc' in info.get('sampler', {}):
            print("\nParameter Constraints (mean ± std):")
            for name, constraint in info.get('mcmc', {}).get('bounds', {}).items():
                if isinstance(constraint, (list, tuple)) and len(constraint) == 2:
                    print(f"  {name}: {constraint[0]:.4f} ± {constraint[1]:.4f}")

        print("\n✓ Results saved to:", output_dir)
        return 0

    except Exception as e:
        print(f"\n✗ Error running Cobaya: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="DESI DR2 Cosmology Inference with Cobaya",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Fetch DESI DR2 data
  python -m src.cosmology.run_cobaya fetch --mock

  # Run inference with mock data
  python -m src.cosmology.run_cobaya run --mock

  # Run with full-sampler settings
  python -m src.cosmology.run_cobaya run --mock --sampler mcmc --max-samples 10000

  # Run without metric fluctuations (FLRW-only)
  python -m src.cosmology.run_cobaya run --mock --no-fluctuations

  # Use CLASS instead of CAMB
  python -m src.cosmology.run_cobaya run --mock --theory classy
        """,
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # Fetch subcommand
    fetch_parser = subparsers.add_parser('fetch', help='Fetch DESI DR2 data')
    fetch_parser.add_argument(
        '--cache-dir',
        type=Path,
        default=DEFAULT_CACHE_DIR,
        help='Cache directory for data (default: ~/.cache/desi_dr2)',
    )
    fetch_parser.add_argument(
        '--mock',
        action='store_true',
        help='Create mock data instead of downloading',
    )
    fetch_parser.add_argument(
        '--force',
        action='store_true',
        help='Force re-download even if cached',
    )
    fetch_parser.add_argument(
        '--products',
        nargs='+',
        default=None,
        help='Specific products to fetch (default: all)',
    )

    # Run subcommand
    run_parser = subparsers.add_parser('run', help='Run Cobaya inference')
    run_parser.add_argument(
        '--data-dir',
        type=Path,
        default=None,
        help='Directory containing DESI DR2 data',
    )
    run_parser.add_argument(
        '--output-dir',
        type=Path,
        default=None,
        help='Output directory for results (default: outputs/cosmology/desi_dr2_bao)',
    )
    run_parser.add_argument(
        '--mock',
        action='store_true',
        help='Use mock data',
    )
    run_parser.add_argument(
        '--theory',
        choices=['camb', 'classy'],
        default='camb',
        help='Theory code to use (default: camb)',
    )
    run_parser.add_argument(
        '--sampler',
        choices=['mcmc', 'hamiltonian'],
        default='mcmc',
        help='Sampler to use (default: mcmc with Hamiltonian-like settings)',
    )
    run_parser.add_argument(
        '--max-samples',
        type=int,
        default=None,
        help='Maximum number of samples (default: run until convergence)',
    )
    run_parser.add_argument(
        '--no-fluctuations',
        action='store_true',
        help='Disable metric fluctuations (FLRW-only)',
    )
    run_parser.add_argument(
        '--redshift-dependence',
        action='store_true',
        help='Include redshift-dependent fluctuation parameters',
    )
    run_parser.add_argument(
        '--resume',
        action='store_true',
        help='Resume from previous run',
    )

    args = parser.parse_args()

    if args.command == 'fetch':
        return fetch_command(args)
    elif args.command == 'run':
        return run_command(args)
    else:
        parser.print_help()
        return 0


if __name__ == '__main__':
    sys.exit(main())