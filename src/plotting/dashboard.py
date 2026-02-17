"""
Multi-type Matplotlib dashboard renderer.
"""

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for servers/CI

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.gridspec import GridSpec
from pathlib import Path
from typing import Optional

from .input_adapters import DashboardData


def render_dashboard(
    data: DashboardData,
    output_path: str,
    *,
    title: Optional[str] = None,
    theme: str = "default",
    dpi: int = 150,
    figsize: tuple = (12, 8),
    show_colorbar: bool = True
) -> str:
    """
    Build a multi-panel dashboard and save to file.
    
    Args:
        data: DashboardData instance with timeseries, categories, heatmap
        output_path: Output file path (e.g., 'out/dashboard.png')
        title: Optional overall title (overrides data.title)
        theme: Theme name ('default' or 'dark')
        dpi: Output resolution (default: 150)
        figsize: Figure size as (width, height) inches
        show_colorbar: Show colorbar for heatmap
    
    Returns:
        str: Path to saved file
    
    Raises:
        IOError: If unable to save file
    """
    # Validate data
    data.validate()
    
    # Setup theme
    if theme == "dark":
        plt.style.use('dark_background')
    else:
        plt.style.use('default')
    
    # Create output directory if needed
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Create figure with GridSpec layout
    # 2 rows, 2 columns - bottom spans both columns
    fig = plt.figure(figsize=figsize, dpi=dpi)
    gs = GridSpec(2, 2, figure=fig, height_ratios=[1, 1], hspace=0.3, wspace=0.3)
    
    # Overall title
    fig_title = title or data.title or "Dashboard"
    fig.suptitle(fig_title, fontsize=16, fontweight='bold')
    
    # Top-left: Line chart (timeseries)
    ax1 = fig.add_subplot(gs[0, 0])
    _plot_timeseries(ax1, data.timeseries)
    
    # Top-right: Bar chart (categories)
    ax2 = fig.add_subplot(gs[0, 1])
    _plot_categories(ax2, data.categories)
    
    # Bottom: Heatmap (spanning both columns)
    ax3 = fig.add_subplot(gs[1, :])
    _plot_heatmap(ax3, data.heatmap, show_colorbar=show_colorbar)
    
    # Set constrained layout margins for suptitle
    fig.set_constrained_layout_pads(w_pad=0.3, h_pad=0.3, wspace=0.3, hspace=0.3, top=0.92)
    
    # Save to file
    fig.savefig(output_path, bbox_inches='tight', dpi=dpi)
    plt.close(fig)
    
    return str(output_path)


def _plot_timeseries(ax, timeseries: list) -> None:
    """Plot multiple line series."""
    for ts in timeseries:
        ax.plot(ts['x'], ts['y'], label=ts.get('label', ''), linewidth=2, marker='o', markersize=4)
    
    ax.set_title("Time Series", fontsize=12, fontweight='bold')
    ax.set_xlabel("X")
    ax.set_ylabel("Y")
    ax.grid(True, alpha=0.3)
    ax.legend(loc='upper left', fontsize=9)


def _plot_categories(ax, categories: dict) -> None:
    """Plot bar chart for categories."""
    labels = categories['labels']
    values = categories['values']
    
    x_pos = np.arange(len(labels))
    bars = ax.bar(x_pos, values, color=plt.cm.Set2(range(len(labels))))
    
    ax.set_title("Categories", fontsize=12, fontweight='bold')
    ax.set_xlabel("Category")
    ax.set_ylabel("Value")
    ax.set_xticks(x_pos)
    
    # Rotate labels if they're long
    if labels and max(len(str(l)) for l in labels) > 5:
        ax.set_xticklabels(labels, rotation=45, ha='right')
    else:
        ax.set_xticklabels(labels)
    
    # Add value labels on bars
    for bar, val in zip(bars, values):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{val:.1f}', ha='center', va='bottom', fontsize=8)
    
    ax.grid(True, alpha=0.3, axis='y')


def _plot_heatmap(ax, heatmap: dict, show_colorbar: bool = True) -> None:
    """Plot heatmap."""
    z = np.array(heatmap['z'])
    xlabels = heatmap.get('xlabels', list(range(z.shape[1])))
    ylabels = heatmap.get('ylabels', list(range(z.shape[0])))
    
    im = ax.imshow(z, cmap='viridis', aspect='auto')
    
    ax.set_title("Heatmap", fontsize=12, fontweight='bold')
    ax.set_xticks(range(len(xlabels)))
    ax.set_yticks(range(len(ylabels)))
    ax.set_xticklabels(xlabels)
    ax.set_yticklabels(ylabels)
    
    # Add colorbar
    if show_colorbar:
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('Value', rotation=270, labelpad=15)
    
    # Optional: annotate cells
    if z.size <= 25:  # Only annotate small matrices
        for i in range(z.shape[0]):
            for j in range(z.shape[1]):
                text = ax.text(j, i, f'{z[i, j]:.1f}',
                              ha="center", va="center", color="white", fontsize=8)