"""Data loading and preprocessing module for wind turbine data."""

import pandas as pd
import numpy as np
from pathlib import Path


def load_wind_turbine_data(
    filepath: str = "data/uswtdb_V8_2_20251210.csv",
) -> pd.DataFrame:
    """
    Load and preprocess the US Wind Turbine Database.

    Args:
        filepath: Path to the CSV file

    Returns:
        Cleaned DataFrame with wind turbine data
    """
    df = pd.read_csv(filepath)

    # Clean column names (remove potential whitespace)
    df.columns = df.columns.str.strip()

    # Validate required columns
    required_cols = ["xlong", "ylat", "p_cap", "t_hh", "t_rd", "p_year"]
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Required column '{col}' not found in dataset")

    # Remove rows with missing coordinates
    df = df.dropna(subset=["xlong", "ylat"])

    # Convert numeric columns
    numeric_cols = ["p_cap", "t_hh", "t_rd", "t_rsa", "t_ttlh", "p_year", "p_tnum"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Filter valid coordinates (US bounds approximately)
    df = df[
        (df["xlong"] >= -180)
        & (df["xlong"] <= -60)
        & (df["ylat"] >= 15)
        & (df["ylat"] <= 75)
    ]

    # Calculate additional metrics
    # Rotor swept area = π * (rotor_diameter/2)^2
    df["rotor_swept_area"] = np.pi * (df["t_rd"] / 2) ** 2

    # Capacity per turbine (if p_tnum > 0)
    df["capacity_per_turbine"] = df["p_cap"] / df["p_tnum"].replace(0, np.nan)

    # Clean year data
    df["p_year"] = df["p_year"].astype("Int64")
    df = df[df["p_year"] >= 1980]  # Filter reasonable years

    return df.reset_index(drop=True)


def get_data_summary(df: pd.DataFrame) -> dict:
    """
    Get summary statistics for the dataset.

    Args:
        df: Wind turbine DataFrame

    Returns:
        Dictionary with summary statistics
    """
    return {
        "total_turbines": len(df),
        "total_capacity_mw": df["p_cap"].sum(),
        "avg_hub_height": df["t_hh"].mean(),
        "avg_rotor_diameter": df["t_rd"].mean(),
        "year_range": (int(df["p_year"].min()), int(df["p_year"].max()))
        if not df["p_year"].isna().all()
        else (None, None),
        "unique_projects": df["p_name"].nunique(),
        "unique_manufacturers": df["t_manu"].nunique(),
    }


def filter_data(
    df: pd.DataFrame,
    year_range: tuple = None,
    states: list = None,
    min_capacity: float = None,
) -> pd.DataFrame:
    """
    Filter data based on user selections.

    Args:
        df: Wind turbine DataFrame
        year_range: Tuple of (min_year, max_year)
        states: List of state abbreviations to include
        min_capacity: Minimum project capacity

    Returns:
        Filtered DataFrame
    """
    filtered = df.copy()

    if year_range:
        filtered = filtered[
            (filtered["p_year"] >= year_range[0])
            & (filtered["p_year"] <= year_range[1])
        ]

    if states:
        filtered = filtered[filtered["t_state"].isin(states)]

    if min_capacity:
        filtered = filtered[filtered["p_cap"] >= min_capacity]

    return filtered.reset_index(drop=True)
