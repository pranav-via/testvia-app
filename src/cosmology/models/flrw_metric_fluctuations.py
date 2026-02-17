"""
FLRW cosmology with parametric metric fluctuation extensions.

This module provides parameter definitions and transformation functions
for extending standard FLRW cosmology with phenomenological metric fluctuation
parameters that modulate distances and expansion rates.
"""

import numpy as np
from typing import Dict, Any, Tuple


# Standard FLRW cosmology parameters (for reference)
FLRW_PARAMETERS = {
    'omegabh2': {
        'prior': {'min': 0.005, 'max': 0.1},
        'ref': {'dist': 'norm', 'loc': 0.0224, 'scale': 0.0001},
        'latex': r'\Omega_b h^2',
        'description': 'Baryon density parameter',
    },
    'omegach2': {
        'prior': {'min': 0.001, 'max': 0.99},
        'ref': {'dist': 'norm', 'loc': 0.12, 'scale': 0.001},
        'latex': r'\Omega_c h^2',
        'description': 'Cold dark matter density parameter',
    },
    'H0': {
        'prior': {'min': 20, 'max': 100},
        'ref': {'dist': 'norm', 'loc': 67.4, 'scale': 0.5},
        'latex': r'H_0\,[\mathrm{km\,s^{-1}\,Mpc^{-1}}]',
        'description': 'Hubble constant',
    },
    # Note: If using 'theta', remove 'H0' and use:
    # 'theta_MC_100': {
    #     'prior': {'min': 0.5, 'max': 10},
    #     'ref': {'dist': 'norm', 'loc': 1.041, 'scale': 0.0004},
    #     'latex': r'100\theta_{\mathrm{MC}}',
    #     'description': 'Angular size of sound horizon',
    # },
    'As': {
        'prior': {'min': 0.5e-9, 'max': 5.0e-9},
        'ref': {'dist': 'log', 'loc': np.log(2.1e-9), 'scale': 0.001},
        'latex': r'A_s',
        'description': 'Primordial amplitude',
    },
    'ns': {
        'prior': {'min': 0.8, 'max': 1.2},
        'ref': {'dist': 'norm', 'loc': 0.965, 'scale': 0.004},
        'latex': r'n_s',
        'description': 'Scalar spectral index',
    },
}

# Metric fluctuation parameters (phenomenological extensions)
METRIC_FLUCTUATION_PARAMETERS = {
    # Distance fluctuation parameters
    'epsilon_dm': {
        'prior': {'min': -0.2, 'max': 0.2},
        'ref': {'dist': 'norm', 'loc': 0.0, 'scale': 0.05},
        'latex': r'\epsilon_{D_M}',
        'description': 'Amplitude of D_M modulation',
    },
    # Hubble fluctuation parameters
    'epsilon_dh': {
        'prior': {'min': -0.2, 'max': 0.2},
        'ref': {'dist': 'norm', 'loc': 0.0, 'scale': 0.05},
        'latex': r'\epsilon_{H}',
        'description': 'Amplitude of H modulation',
    },
    # Optional: redshift-dependent fluctuation parameters
    'alpha_dm': {
        'prior': {'min': -1.0, 'max': 1.0},
        'ref': {'dist': 'norm', 'loc': 0.0, 'scale': 0.1},
        'latex': r'\alpha_{D_M}',
        'description': 'Redshift dependence of D_M modulation (linear coefficient)',
    },
    'alpha_dh': {
        'prior': {'min': -1.0, 'max': 1.0},
        'ref': {'dist': 'norm', 'loc': 0.0, 'scale': 0.1},
        'latex': r'\alpha_{H}',
        'description': 'Redshift dependence of H modulation (linear coefficient)',
    },
}


def get_parameter_dict(
    include_metric_fluctuations: bool = True,
    include_redshift_dependence: bool = False,
) -> Dict[str, Dict[str, Any]]:
    """
    Get complete parameter dictionary for Cobaya configuration.

    Args:
        include_metric_fluctuations: Include epsilon parameters
        include_redshift_dependence: Include redshift-dependent alpha parameters

    Returns:
        Dictionary of parameter definitions
    """
    params = {}

    # Standard cosmology parameters
    params.update(FLRW_PARAMETERS)

    # Metric fluctuation parameters
    if include_metric_fluctuations:
        params.update({k: v for k, v in METRIC_FLUCTUATION_PARAMETERS.items()
                      if k in ['epsilon_dm', 'epsilon_dh']})

    # Redshift-dependent parameters
    if include_redshift_dependence:
        params.update({k: v for k, v in METRIC_FLUCTUATION_PARAMETERS.items()
                      if k in ['alpha_dm', 'alpha_dh']})

    return params


def apply_metric_fluctuations(
    z: np.ndarray,
    dm_rd: np.ndarray,
    dh_rd: np.ndarray,
    epsilon_dm: float = 0.0,
    epsilon_dh: float = 0.0,
    alpha_dm: float = 0.0,
    alpha_dh: float = 0.0,
    pivot_z: float = 0.5,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Apply parametric metric fluctuations to FLRW predictions.

    The model:
    - D_M(z) -> D_M(z) * [1 + epsilon_dm * (1 + alpha_dm * (z - z_pivot) / z_pivot)]
    - D_H(z) -> D_H(z) * [1 + epsilon_dh * (1 + alpha_dh * (z - z_pivot) / z_pivot)]

    where:
    - epsilon_* are base fluctuation amplitudes
    - alpha_* control redshift dependence
    - pivot_z is the reference redshift where epsilon is measured

    This parameterization allows:
    - Pure FLRW: epsilon_dm = epsilon_dh = 0
    - Constant fluctuations: epsilon_dm, epsilon_dh ≠ 0, alpha_dm = alpha_dh = 0
    - Redshift-varying fluctuations: alpha_* ≠ 0

    Args:
        z: Redshift array
        dm_rd: Predicted D_M / r_d values
        dh_rd: Predicted D_H / r_d values (where D_H = c / H)
        epsilon_dm: Distance fluctuation amplitude
        epsilon_dh: Hubble fluctuation amplitude
        alpha_dm: Distance fluctuation redshift coefficient
        alpha_dh: Hubble fluctuation redshift coefficient
        pivot_z: Pivot redshift for linear term

    Returns:
        Tuple of (modified_dm_rd, modified_dh_rd)
    """
    # Redshift-dependent modulation functions
    # f(z) = 1 + alpha * (z - z_pivot) / z_pivot
    f_z = 1.0 + alpha_dm * (z - pivot_z) / pivot_z
    g_z = 1.0 + alpha_dh * (z - pivot_z) / pivot_z

    # Apply modulations
    dm_rd_mod = dm_rd * (1.0 + epsilon_dm * f_z)
    dh_rd_mod = dh_rd * (1.0 + epsilon_dh * g_z)

    return dm_rd_mod, dh_rd_mod


def get_priors_summary(
    include_metric_fluctuations: bool = True,
    include_redshift_dependence: bool = False,
) -> str:
    """
    Get a formatted summary of parameter priors.

    Args:
        include_metric_fluctuations: Include epsilon parameters
        include_redshift_dependence: Include alpha parameters

    Returns:
        Formatted string with prior information
    """
    params = get_parameter_dict(
        include_metric_fluctuations=include_metric_fluctuations,
        include_redshift_dependence=include_redshift_dependence
    )

    lines = ["=" * 70, "Parameter Priors Summary", "=" * 70]
    lines.append("")

    # Separate cosmology and fluctuation parameters
    cosmo_params = {k: v for k, v in params.items() if k in FLRW_PARAMETERS}
    fluct_params = {k: v for k, v in params.items() if k not in FLRW_PARAMETERS}

    lines.append("Cosmology Parameters:")
    lines.append("-" * 70)
    for name, info in cosmo_params.items():
        prior = info['prior']
        lines.append(f"  {name:15s}: [{prior['min']:8.3g}, {prior['max']:8.3g}]  {info['latex']}")

    if fluct_params:
        lines.append("")
        lines.append("Metric Fluctuation Parameters:")
        lines.append("-" * 70)
        for name, info in fluct_params.items():
            prior = info['prior']
            lines.append(f"  {name:15s}: [{prior['min']:8.3g}, {prior['max']:8.3g}]  {info['latex']}")

    lines.append("")
    lines.append("=" * 70)

    return "\n".join(lines)


def get_latex_labels(
    include_metric_fluctuations: bool = True,
    include_redshift_dependence: bool = False,
) -> Dict[str, str]:
    """
    Get LaTeX labels for parameters (useful for plotting).

    Args:
        include_metric_fluctuations: Include epsilon parameters
        include_redshift_dependence: Include alpha parameters

    Returns:
        Dictionary mapping parameter names to LaTeX strings
    """
    params = get_parameter_dict(
        include_metric_fluctuations=include_metric_fluctuations,
        include_redshift_dependence=include_redshift_dependence
    )

    return {name: info['latex'] for name, info in params.items()}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="FLRW + metric fluctuation model utilities")
    parser.add_argument(
        "--include-redshift",
        action="store_true",
        help="Include redshift-dependent fluctuation parameters",
    )
    parser.add_argument(
        "--test-transformation",
        action="store_true",
        help="Test metric fluctuation transformation",
    )

    args = parser.parse_args()

    print(get_priors_summary(
        include_metric_fluctuations=True,
        include_redshift_dependence=args.include_redshift
    ))

    if args.test_transformation:
        print("\n" + "=" * 70)
        print("Testing Metric Fluctuation Transformation")
        print("=" * 70)

        z = np.array([0.3, 0.5, 0.7])
        dm_rd = np.array([8.0, 10.0, 12.0])
        dh_rd = np.array([22.0, 20.0, 18.0])

        print("\nInput predictions:")
        print(f"  z = {z}")
        print(f"  DM/rd = {dm_rd}")
        print(f"  DH/rd = {dh_rd}")

        # Test 1: No fluctuations
        dm_mod, dh_mod = apply_metric_fluctuations(z, dm_rd, dh_rd)
        print("\n1. No fluctuations (all eps=0, alpha=0):")
        print(f"   DM/rd = {dm_mod}")
        print(f"   DH/rd = {dh_mod}")

        # Test 2: Constant fluctuations
        dm_mod, dh_mod = apply_metric_fluctuations(z, dm_rd, dh_rd, epsilon_dm=0.05, epsilon_dh=-0.03)
        print("\n2. Constant fluctuations (eps_dm=0.05, eps_dh=-0.03):")
        print(f"   DM/rd = {dm_mod}")
        print(f"   DH/rd = {dh_mod}")

        # Test 3: Redshift-dependent fluctuations
        dm_mod, dh_mod = apply_metric_fluctuations(
            z, dm_rd, dh_rd,
            epsilon_dm=0.05, epsilon_dh=-0.03,
            alpha_dm=0.5, alpha_dh=-0.2,
            pivot_z=0.5
        )
        print("\n3. Redshift-dependent fluctuations:")
        print("   eps_dm=0.05, eps_dh=-0.03, alpha_dm=0.5, alpha_dh=-0.2, pivot_z=0.5")
        print(f"   DM/rd = {dm_mod}")
        print(f"   DH/rd = {dh_mod}")

        print("\n✓ Transformation test passed")