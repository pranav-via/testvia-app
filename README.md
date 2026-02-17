# Multi-Type Matplotlib Dashboard

A flexible Python tool for creating multi-panel dashboard plots with time series, categorical data, and heatmaps. Input can be JSON, CSV, or Python dictionaries.

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

### Command Line

```bash
# Generate from JSON
python -m src.cli --input examples/sample_dashboard.json --output dashboard.png

# Generate from CSV
python -m src.cli --input data.csv --output plot.png

# Custom settings
python -m src.cli --input sample.json --output out/dashboard.pdf --dpi 200 --theme dark
```

### Python API

```python
from src.plotting import render_dashboard, load_data

# Load data from file
data = load_data('examples/sample_dashboard.json')

# Or create data directly
data = DashboardData(
    timeseries=[
        {'x': [1, 2, 3, 4], 'y': [10, 20, 15, 25], 'label': 'Series A'},
        {'x': [1, 2, 3, 4], 'y': [5, 15, 10, 20], 'label': 'Series B'}
    ],
    categories={
        'labels': ['Cat A', 'Cat B', 'Cat C'],
        'values': [30, 45, 25]
    },
    heatmap={
        'z': [[1, 2, 3], [4, 5, 6], [7, 8, 9]],
        'xlabels': ['X1', 'X2', 'X3'],
        'ylabels': ['Y1', 'Y2', 'Y3']
    },
    title="My Dashboard"
)

# Render and save
render_dashboard(data, 'output/dashboard.png', dpi=150, theme='default')
```

## Input Format

### JSON Format

```json
{
  "title": "Sample Dashboard",
  "timeseries": [
    {
      "x": [1, 2, 3, 4, 5],
      "y": [10, 15, 13, 18, 20],
      "label": "Series A"
    },
    {
      "x": [1, 2, 3, 4, 5],
      "y": [5, 10, 8, 12, 15],
      "label": "Series B"
    }
  ],
  "categories": {
    "labels": ["Q1", "Q2", "Q3", "Q4"],
    "values": [25, 35, 30, 40]
  },
  "heatmap": {
    "z": [[1, 2, 3], [4, 5, 6], [7, 8, 9]],
    "xlabels": ["Jan", "Feb", "Mar"],
    "ylabels": ["2021", "2022", "2023"]
  }
}
```

### CSV Format

CSV files should have:
- First column: X values (timestamps or numbers)
- Subsequent columns: Y values (each column becomes a series with the column name as label)

Example:
```csv
time,sales,profit,units
1,100,25,10
2,120,30,12
3,110,28,11
4,140,35,14
```

## Dashboard Layout

The dashboard consists of three panels:

1. **Top-Left (Line Chart)**: Multiple time series with legend
2. **Top-Right (Bar Chart)**: Categorical data with value labels
3. **Bottom (Heatmap)**: 2D matrix with optional annotations

## CLI Options

| Option | Description | Default |
|--------|-------------|---------|
| `--input`, `-i` | Input file path (required) | - |
| `--format`, `-f` | Input format (json/csv) | Auto-detected |
| `--output`, `-o` | Output file path | `out/dashboard.png` |
| `--dpi` | Output resolution | 150 |
| `--theme` | Color theme (default/dark) | default |
| `--title` | Override dashboard title | - |

## Features

- ✅ Multiple input formats (JSON, CSV, Python dict)
- ✅ Non-interactive backend (works on servers/CI)
- ✅ Theme support (default, dark)
- ✅ High-DPI output for publications
- ✅ Multiple output formats (PNG, PDF, SVG, JPG)
- ✅ Comprehensive input validation
- ✅ Automatic output directory creation

## License

MIT