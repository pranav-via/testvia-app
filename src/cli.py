"""
Command-line interface for generating dashboard plots.
"""

import argparse
import json
import sys
from pathlib import Path

from src.plotting.dashboard import render_dashboard
from src.plotting.input_adapters import load_data


def main():
    parser = argparse.ArgumentParser(
        description="Generate multi-type Matplotlib dashboard from flexible input",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate from JSON file
  python -m src.cli --input sample.json --output dashboard.png
  
  # Generate specific format
  python -m src.cli --input data.csv --format csv --output out/plot.pdf --dpi 200
  
  # Use dark theme
  python -m src.cli --input sample.json --output dashboard.png --theme dark
        """
    )
    
    parser.add_argument(
        '--input', '-i',
        required=True,
        help='Input file path (JSON or CSV)'
    )
    
    parser.add_argument(
        '--format', '-f',
        choices=['json', 'csv'],
        default=None,
        help='Input format (auto-detected from file extension if not specified)'
    )
    
    parser.add_argument(
        '--output', '-o',
        default='out/dashboard.png',
        help='Output file path (default: out/dashboard.png)'
    )
    
    parser.add_argument(
        '--format-output',
        choices=['png', 'pdf', 'svg', 'jpg'],
        default=None,
        help='Output format (derived from extension if not specified)'
    )
    
    parser.add_argument(
        '--dpi',
        type=int,
        default=150,
        help='Output DPI/resolution (default: 150)'
    )
    
    parser.add_argument(
        '--theme',
        choices=['default', 'dark'],
        default='default',
        help='Plot theme (default: default)'
    )
    
    parser.add_argument(
        '--title',
        default=None,
        help='Override dashboard title'
    )
    
    args = parser.parse_args()
    
    # Derive output format from extension if not specified
    output_path = Path(args.output)
    if args.format_output is None:
        format_output = output_path.suffix.lstrip('.')
        if format_output == 'jpeg':
            format_output = 'jpg'
    else:
        format_output = args.format_output
        # Replace extension if format explicitly specified
        output_path = output_path.with_suffix(f'.{format_output}')
    
    try:
        # Load data
        data = load_data(args.input, format=args.format)
        print(f"Loaded data from: {args.input}")
        print(f"  - Timeseries: {len(data.timeseries)} series")
        print(f"  - Categories: {len(data.categories['labels'])} items")
        print(f"  - Heatmap: {len(data.heatmap['z'])}x{len(data.heatmap['z'][0]) if data.heatmap['z'] else 0} matrix")
        
        # Render dashboard
        output_file = render_dashboard(
            data,
            str(output_path),
            title=args.title,
            theme=args.theme,
            dpi=args.dpi
        )
        
        print(f"\nDashboard saved to: {output_file}")
        print(f"  - Format: {format_output}")
        print(f"  - DPI: {args.dpi}")
        print(f"  - Theme: {args.theme}")
        
    except FileNotFoundError as e:
        print(f"Error: Input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Error: Invalid data - {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()