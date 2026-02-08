"""PyDeck map rendering module for 3D hexagon visualization."""

import pydeck as pdk
import pandas as pd
import numpy as np
from typing import Literal, Optional
from modules.h3_processor import normalize_values, get_color_scale


def create_h3_hexagon_layer(
    df: pd.DataFrame,
    metric: str,
    color_map: str = "viridis",
    elevation_scale: float = 1000,
    coverage: float = 0.9,
    extruded: bool = True,
) -> pdk.Layer:
    """
    Create an H3HexagonLayer for PyDeck.

    Args:
        df: DataFrame with 'h3_index', 'metric_value', 'lat', 'lon' columns
        metric: Metric name for tooltip
        color_map: Color map for visualization
        elevation_scale: Scale factor for 3D elevation
        coverage: Hexagon coverage (0-1)
        extruded: Whether to show 3D extrusion

    Returns:
        PyDeck Layer object
    """
    # Normalize values for color and elevation
    df = df.copy()
    df["normalized"] = normalize_values(df["metric_value"].values, method="log")

    # Get colors
    colors = get_color_scale(df["normalized"].values, color_map)
    df["r"] = colors[:, 0]
    df["g"] = colors[:, 1]
    df["b"] = colors[:, 2]

    # Calculate elevation (use normalized values for better scaling)
    df["elevation"] = df["normalized"] * elevation_scale

    # Convert DataFrame to list of dicts for pydeck compatibility
    # This avoids serialization issues with pandas DataFrames in Python 3.13
    data_records = df[["h3_index", "r", "g", "b", "elevation", "metric_value"]].to_dict(
        "records"
    )

    # Create the layer
    layer = pdk.Layer(
        "H3HexagonLayer",
        data=data_records,
        pickable=True,
        stroked=True,
        filled=True,
        extruded=extruded,
        get_hexagon="h3_index",
        get_elevation="elevation",
        elevation_scale=1,
        get_fill_color=["r", "g", "b"],
        get_line_color=[255, 255, 255],
        line_width_min_pixels=1,
        line_width_max_pixels=3,
        coverage=coverage,
        opacity=0.8,
    )

    return layer


def create_map_view(
    df: pd.DataFrame, zoom: int = 4, pitch: int = 45, bearing: int = 0
) -> pdk.ViewState:
    """
    Create the map view state centered on the data.

    Args:
        df: DataFrame with 'lat' and 'lon' columns
        zoom: Initial zoom level
        pitch: Camera pitch angle (0-60)
        bearing: Camera bearing angle

    Returns:
        PyDeck ViewState object
    """
    # Calculate center
    center_lat = df["lat"].mean()
    center_lon = df["lon"].mean()

    return pdk.ViewState(
        latitude=center_lat,
        longitude=center_lon,
        zoom=zoom,
        pitch=pitch,
        bearing=bearing,
    )


def create_deck(
    df: pd.DataFrame,
    metric: str,
    color_map: str = "viridis",
    elevation_scale: float = 1000,
    zoom: int = 4,
    pitch: int = 45,
    extruded: bool = True,
    tooltip_template: Optional[str] = None,
) -> pdk.Deck:
    """
    Create a complete PyDeck visualization.

    Args:
        df: Aggregated DataFrame with H3 data
        metric: Metric being visualized
        color_map: Color scheme
        elevation_scale: 3D elevation scale
        zoom: Initial zoom
        pitch: Camera pitch
        extruded: Enable 3D
        tooltip_template: Custom tooltip HTML template

    Returns:
        PyDeck Deck object
    """
    # Create layer
    layer = create_h3_hexagon_layer(
        df, metric, color_map, elevation_scale, extruded=extruded
    )

    # Create view
    view_state = create_map_view(df, zoom, pitch)

    # Default tooltip - simple text format
    if tooltip_template is None:
        display_name = metric.replace("_", " ").title()
        tooltip_text = f"{display_name}: {{metric_value}}"
    else:
        tooltip_text = tooltip_template

    # Create deck
    deck = pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        tooltip={"text": tooltip_text},
        map_style=pdk.map_styles.CARTO_DARK,
    )

    return deck


def deck_to_html(deck: pdk.Deck) -> str:
    """
    Convert PyDeck to HTML string for embedding in Shiny.

    Args:
        deck: PyDeck Deck object

    Returns:
        HTML string
    """
    return deck.to_html(as_string=True)


def get_metric_display_name(metric: str) -> str:
    """
    Get human-readable display name for a metric.

    Args:
        metric: Metric key

    Returns:
        Display name string
    """
    names = {
        "count": "Turbine Count",
        "capacity": "Total Capacity (MW)",
        "hub_height": "Avg Hub Height (m)",
        "rotor_diameter": "Avg Rotor Diameter (m)",
        "swept_area": "Total Swept Area (m²)",
    }
    return names.get(metric, metric.replace("_", " ").title())


def get_metric_unit(metric: str) -> str:
    """
    Get unit for a metric.

    Args:
        metric: Metric key

    Returns:
        Unit string
    """
    units = {
        "count": "turbines",
        "capacity": "MW",
        "hub_height": "m",
        "rotor_diameter": "m",
        "swept_area": "m²",
    }
    return units.get(metric, "")
