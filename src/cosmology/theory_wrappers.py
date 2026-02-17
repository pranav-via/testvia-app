"""
Theory wrappers for integrating cosmology codes (CAMB/CLASS) with Cobaya.

This module provides helper functions for setting up CAMB or CLASS as the
theory code in Cobaya, and for handling metric fluctuation extensions.
"""

from typing import Dict, Any, Optional, List
import sys
from pathlib import Path


def get_camb_theory_config(
    extra_params: Optional[Dict[str, Any]] = None,
    accuracy_boost: float = 1.0,
    lmax: int = 2500,
) -> Dict[str, Any]:
    """
    Get Cobaya theory configuration for CAMB.

    Args:
        extra_params: Additional CAMB parameters
        accuracy_boost: Accuracy boost factor (higher = more accurate but slower)
        lmax: Maximum l for transfers

    Returns:
        Dictionary with CAMB theory configuration
    """
    config = {
        'camb': {
            'extra_args': {
                'halofit_version': 'mead',
                'bbt_accuracy_boost': accuracy_boost,
                'lens_potential_accuracy_boost': accuracy_boost,
                'l_max': lmax,
                # Ensure we get derived parameters needed for BAO
                'derived_parameters': ['rs_drag'],
            }
        }
    }

    # Add any extra parameters
    if extra_params:
        config['camb'].setdefault('extra_args', {}).update(extra_params)

    return config


def get_class_theory_config(
    extra_params: Optional[Dict[str, Any]] = None,
    background: Dict[str, Any] = None,
    perturbations: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """
    Get Cobaya theory configuration for CLASS.

    Args:
        extra_params: Additional CLASS parameters
        background: Background evolution settings
        perturbations: Perturbation settings

    Returns:
        Dictionary with CLASS theory configuration
    """
    config = {
        'classy': {
            'extra_args': {
                'output': 'mPk',
                'non linear': 'halofit',
                # Ensure BAO-related outputs
                'rsd': 'rsd',
            }
        }
    }

    # Configure background if specified
    if background:
        config['classy']['extra_args'].update(background)

    # Configure perturbations if specified
    if perturbations:
        config['classy']['extra_args'].update(perturbations)

    # Add any extra parameters
    if extra_params:
        config['classy']['extra_args'].update(extra_params)

    return config


def get_theory_derived_params() -> List[str]:
    """
    Get list of derived parameters to request from theory code.

    For BAO likelihoods, we need:
    - DM_rd: Comoving angular diameter distance / sound horizon
    - DH_rd: Hubble distance / sound horizon (where D_H = c / H)
    - rs_drag: Sound horizon at drag epoch (r_d)

    Returns:
        List of derived parameter names
    """
    return ['DM_rd', 'DH_rd', 'rs_drag']


def validate_theory_installation(theory_code: str = 'camb') -> bool:
    """
    Check if the specified theory code is installed.

    Args:
        theory_code: 'camb' or 'classy'

    Returns:
        True if installed, False otherwise
    """
    if theory_code == 'camb':
        try:
            import camb
            return True
        except ImportError:
            return False
    elif theory_code == 'classy':
        try:
            import classy
            return True
        except ImportError:
            return False
    else:
        raise ValueError(f"Unknown theory code: {theory_code}")


def get_installation_instructions(theory_code: str = 'camb') -> str:
    """
    Get installation instructions for a theory code.

    Args:
        theory_code: 'camb' or 'classy'

    Returns:
        String with installation instructions
    """
    if theory_code == 'camb':
        return """
To install CAMB:

  pip install camb

Or install from source for the latest version:

  pip install git+https://github.com/cmbant/CAMB.git
"""
    elif theory_code == 'classy':
        return """
To installCLASS (classy):

  pip install classy

Note: CLASS may have additional system dependencies.
"""
    else:
        return f"Unknown theory code: {theory_code}"


def setup_metric_fluctuation_wrapper(
    base_likelihood_config: Dict[str, Any],
    fluctuation_params: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Set up a likelihood wrapper that applies metric fluctuations.

    This modifies the likelihood configuration to include metric fluctuation
    parameters and enables their application.

    Args:
        base_likelihood_config: Base likelihood configuration
        fluctuation_params: Fluctuation parameters (from flrw_metric_fluctuations module)

    Returns:
        Modified likelihood configuration
    """
    config = base_likelihood_config.copy()

    # Add fluctuation parameters to the likelihood
    for param_name, param_info in fluctuation_params.items():
        if param_name in ['epsilon_dm', 'epsilon_dh', 'alpha_dm', 'alpha_dh']:
            config[param_name] = param_info

    # Enable metric fluctuations in the likelihood
    config['enable_metric_fluctuations'] = True

    return config


class TheoryCodeSelector:
    """
    Helper class for selecting and configuring theory codes.

    This abstracts the choice between CAMB and CLASS, making it easier
    to switch between theory codes.
    """

    def __init__(self, preferred_code: str = 'camb'):
        """
        Initialize theory code selector.

        Args:
            preferred_code: Preferred theory code ('camb' or 'classy')
        """
        self.preferred_code = preferred_code
        self.fallback_code = 'classy' if preferred_code == 'camb' else 'camb'

    def get_available_code(self) -> str:
        """
        Get the first available theory code.

        Returns:
            Name of available theory code

        Raises:
            RuntimeError: If no theory code is available
        """
        if validate_theory_installation(self.preferred_code):
            return self.preferred_code

        if validate_theory_installation(self.fallback_code):
            print(f"Warning: {self.preferred_code} not found, using {self.fallback_code}")
            return self.fallback_code

        raise RuntimeError(
            f"No theory code available. Please install one of:\n"
            f"{get_installation_instructions('camb')}\n"
            f"{get_installation_instructions('classy')}"
        )

    def get_config(self, **kwargs) -> Dict[str, Any]:
        """
        Get configuration for the available theory code.

        Args:
            **kwargs: Additional arguments for theory config

        Returns:
            Theory configuration dictionary
        """
        code = self.get_available_code()

        if code == 'camb':
            return get_camb_theory_config(**kwargs)
        else:
            return get_class_theory_config(**kwargs)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Theory wrapper utilities")
    parser.add_argument(
        "--check-installation",
        action="store_true",
        help="Check which theory codes are installed",
    )
    parser.add_argument(
        "--theory",
        choices=['camb', 'classy'],
        default='camb',
        help="Theory code to use",
    )

    args = parser.parse_args()

    if args.check_installation:
        print("=" * 60)
        print("Theory Code Installation Check")
        print("=" * 60)

        for code in ['camb', 'classy']:
            installed = validate_theory_installation(code)
            status = "✓ Installed" if installed else "✗ Not installed"
            print(f"\n{code:10s}: {status}")
            if not installed:
                print(get_installation_instructions(code))

        # Recommend installation
        selector = TheoryCodeSelector('camb')
        try:
            available = selector.get_available_code()
            print(f"\n→ Recommended to use: {available}")
        except RuntimeError as e:
            print(f"\n{e}")
    else:
        print(f"Configuration for {args.theory}:")
        if args.theory == 'camb':
            config = get_camb_theory_config()
        else:
            config = get_class_theory_config()

        import yaml
        print(yaml.dump(config, default_flow_style=False))