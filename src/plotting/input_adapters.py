"""
Flexible input adapters for normalizing various data formats into internal data model.
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Union
import pandas as pd


# Internal data model
class DashboardData:
    """Normalized data structure for dashboard rendering."""
    
    def __init__(
        self,
        timeseries: List[Dict[str, Any]],
        categories: Dict[str, List[Any]],
        heatmap: Dict[str, Any],
        title: str = None
    ):
        """
        Args:
            timeseries: List of dicts with keys 'x', 'y', 'label'
            categories: Dict with keys 'labels', 'values'
            heatmap: Dict with keys 'z', 'xlabels', 'ylabels'
            title: Optional overall title
        """
        self.timeseries = timeseries
        self.categories = categories
        self.heatmap = heatmap
        self.title = title
    
    def validate(self) -> None:
        """Validate required fields, raise exceptions with actionable messages."""
        # Validate timeseries
        if not self.timeseries:
            raise ValueError("timeseries must be a non-empty list")
        for i, ts in enumerate(self.timeseries):
            if 'x' not in ts or 'y' not in ts:
                raise ValueError(f"timeseries[{i}] must contain 'x' and 'y' keys")
            if len(ts['x']) != len(ts['y']):
                raise ValueError(f"timeseries[{i}] 'x' and 'y' must have same length")
            if 'label' not in ts:
                ts['label'] = f"Series {i+1}"  # Default label
        
        # Validate categories
        if 'labels' not in self.categories or 'values' not in self.categories:
            raise ValueError("categories must contain 'labels' and 'values' keys")
        if len(self.categories['labels']) != len(self.categories['values']):
            raise ValueError("categories 'labels' and 'values' must have same length")
        
        # Validate heatmap
        if 'z' not in self.heatmap:
            raise ValueError("heatmap must contain 'z' key")
        z = self.heatmap['z']
        if not isinstance(z, list) or not all(isinstance(row, list) for row in z):
            raise ValueError("heatmap 'z' must be a 2D list")
        row_lengths = [len(row) for row in z]
        if len(set(row_lengths)) > 1:
            raise ValueError("heatmap 'z' must have consistent row lengths")
        if 'xlabels' not in self.heatmap:
            self.heatmap['xlabels'] = list(range(row_lengths[0]))
        if 'ylabels' not in self.heatmap:
            self.heatmap['ylabels'] = list(range(len(z)))


def load_data(
    source: Union[str, Dict, Path],
    format: str = None
) -> DashboardData:
    """
    Load and normalize data from various sources.
    
    Args:
        source: Data source - can be:
            - Path to JSON file (str or Path)
            - Path to CSV file (str or Path)
            - Python dict with data structure
        format: Optional explicit format ('json', 'csv', or 'dict'). 
                Auto-detected if not provided.
    
    Returns:
        DashboardData: Normalized data structure
    
    Raises:
        ValueError: If data format is invalid or required fields missing
    """
    if format is None:
        # Auto-detect format
        if isinstance(source, dict):
            format = 'dict'
        elif isinstance(source, (str, Path)):
            path = Path(source)
            if path.suffix.lower() == '.json':
                format = 'json'
            elif path.suffix.lower() == '.csv':
                format = 'csv'
            else:
                raise ValueError(f"Cannot auto-detect format for file: {source}")
        else:
            raise ValueError(f"Unsupported source type: {type(source)}")
    
    # Load based on format
    if format == 'dict':
        data_dict = source
    elif format == 'json':
        with open(source, 'r') as f:
            data_dict = json.load(f)
    elif format == 'csv':
        df = pd.read_csv(source)
        data_dict = _csv_to_dict(df)
    else:
        raise ValueError(f"Unsupported format: {format}")
    
    # Convert to DashboardData
    dashboard_data = DashboardData(
        timeseries=data_dict.get('timeseries', []),
        categories=data_dict.get('categories', {'labels': [], 'values': []}),
        heatmap=data_dict.get('heatmap', {'z': [], 'xlabels': [], 'ylabels': []}),
        title=data_dict.get('title')
    )
    
    # Validate and return
    dashboard_data.validate()
    return dashboard_data


def _csv_to_dict(df: pd.DataFrame) -> Dict:
    """
    Convert CSV DataFrame to internal dict format.
    Expected CSV structure:
    - first column: x/timestamp (for timeseries)
    - subsequent columns: y values (each column is a series)
    """
    cols = df.columns.tolist()
    
    # Build timeseries from numeric columns
    timeseries = []
    if len(cols) >= 2:
        x_col = cols[0]
        for col in cols[1:]:
            timeseries.append({
                'x': df[x_col].tolist(),
                'y': df[col].tolist(),
                'label': col
            })
    
    # Build categories from first two columns if strings
    categories = {'labels': [], 'values': []}
    if len(cols) >= 2:
        try:
            categories['labels'] = df[cols[0]].astype(str).tolist()
            categories['values'] = df[cols[1]].tolist()
        except Exception:
            pass
    
    # Build heatmap from all numeric columns
    numeric_df = df.select_dtypes(include=['number'])
    if not numeric_df.empty:
        heatmap = {
            'z': numeric_df.values.tolist(),
            'xlabels': numeric_df.columns.tolist(),
            'ylabels': numeric_df.index.tolist()
        }
    else:
        heatmap = {'z': [], 'xlabels': [], 'ylabels': []}
    
    return {
        'timeseries': timeseries,
        'categories': categories,
        'heatmap': heatmap,
        'title': None
    }