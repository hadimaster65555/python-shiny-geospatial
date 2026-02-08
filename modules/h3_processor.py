"""H3 geospatial indexing and aggregation module."""

import pandas as pd
import numpy as np
import h3
from typing import Literal


def lat_lon_to_h3(lat: float, lon: float, resolution: int) -> str:
    """
    Convert latitude and longitude to H3 index.

    Args:
        lat: Latitude
        lon: Longitude
        resolution: H3 resolution (0-15)

    Returns:
        H3 index string
    """
    return h3.latlng_to_cell(lat, lon, resolution)


def add_h3_index(df: pd.DataFrame, resolution: int) -> pd.DataFrame:
    """
    Add H3 index column to DataFrame.

    Args:
        df: DataFrame with 'ylat' and 'xlong' columns
        resolution: H3 resolution level

    Returns:
        DataFrame with added 'h3_index' column
    """
    df = df.copy()
    df["h3_index"] = df.apply(
        lambda row: lat_lon_to_h3(row["ylat"], row["xlong"], resolution), axis=1
    )
    return df


def aggregate_by_h3(
    df: pd.DataFrame,
    resolution: int,
    metric: Literal["count", "capacity", "hub_height", "rotor_diameter", "swept_area"],
) -> pd.DataFrame:
    """
    Aggregate wind turbine data by H3 hexagons.

    Args:
        df: DataFrame with wind turbine data
        resolution: H3 resolution level (4-7 recommended)
        metric: Aggregation metric to compute

    Returns:
        Aggregated DataFrame with H3 hexagons
    """
    # Add H3 index
    df = add_h3_index(df, resolution)

    # Define aggregation functions
    agg_funcs = {
        "count": ("p_cap", "count"),
        "capacity": ("p_cap", "sum"),
        "hub_height": ("t_hh", "mean"),
        "rotor_diameter": ("t_rd", "mean"),
        "swept_area": ("rotor_swept_area", "sum"),
    }

    if metric not in agg_funcs:
        raise ValueError(f"Unknown metric: {metric}")

    col, func = agg_funcs[metric]

    # Group by H3 index
    aggregated = (
        df.groupby("h3_index")
        .agg(
            {
                col: func,
                "ylat": "mean",  # Use centroid for display
                "xlong": "mean",
            }
        )
        .reset_index()
    )

    # Rename columns
    aggregated.columns = ["h3_index", "metric_value", "lat", "lon"]

    # Remove any NaN values
    aggregated = aggregated.dropna()

    return aggregated


def get_resolution_info(resolution: int) -> dict:
    """
    Get information about an H3 resolution level.

    Args:
        resolution: H3 resolution (0-15)

    Returns:
        Dictionary with resolution info
    """
    # Approximate hexagon edge lengths in km
    edge_lengths = {4: 125.0, 5: 45.0, 6: 16.0, 7: 6.0, 8: 2.3}

    # Approximate hexagon areas in km²
    areas = {4: 11000, 5: 1500, 6: 200, 7: 30, 8: 5}

    return {
        "resolution": resolution,
        "edge_length_km": edge_lengths.get(resolution, None),
        "area_km2": areas.get(resolution, None),
        "description": {
            4: "National overview",
            5: "State level",
            6: "County level",
            7: "Local level",
        }.get(resolution, "Custom"),
    }


def normalize_values(values: np.ndarray, method: str = "minmax") -> np.ndarray:
    """
    Normalize values for visualization.

    Args:
        values: Array of values to normalize
        method: Normalization method ('minmax' or 'log')

    Returns:
        Normalized values between 0 and 1
    """
    if method == "minmax":
        min_val = values.min()
        max_val = values.max()
        if max_val == min_val:
            return np.zeros_like(values)
        return (values - min_val) / (max_val - min_val)

    elif method == "log":
        log_vals = np.log1p(values)
        return normalize_values(log_vals, "minmax")

    else:
        raise ValueError(f"Unknown normalization method: {method}")


def get_color_scale(values: np.ndarray, cmap: str = "viridis") -> np.ndarray:
    """
    Convert values to RGB colors using a color map.

    Args:
        values: Normalized values (0-1)
        cmap: Color map name ('viridis', 'plasma', 'magma', 'inferno')

    Returns:
        Array of RGB values
    """
    # Simple color maps (normalized RGB)
    color_maps = {
        "viridis": [
            [68, 1, 84],  # Dark purple
            [59, 82, 139],  # Blue
            [33, 144, 140],  # Teal
            [94, 201, 98],  # Green
            [253, 231, 37],  # Yellow
        ],
        "plasma": [
            [13, 8, 135],  # Dark blue
            [84, 2, 163],  # Purple
            [139, 10, 165],  # Pink
            [185, 50, 137],  # Rose
            [249, 140, 11],  # Orange
        ],
        "magma": [
            [0, 0, 4],  # Black
            [46, 13, 87],  # Dark purple
            [120, 31, 129],  # Purple
            [203, 71, 120],  # Pink
            [252, 253, 191],  # Cream
        ],
        "inferno": [
            [0, 0, 4],  # Black
            [40, 11, 84],  # Dark purple
            [139, 34, 98],  # Maroon
            [229, 100, 40],  # Orange
            [252, 255, 164],  # Yellow
        ],
    }

    if cmap not in color_maps:
        cmap = "viridis"

    palette = np.array(color_maps[cmap])

    # Interpolate colors
    indices = (values * (len(palette) - 1)).astype(int)
    indices = np.clip(indices, 0, len(palette) - 1)

    return palette[indices]
