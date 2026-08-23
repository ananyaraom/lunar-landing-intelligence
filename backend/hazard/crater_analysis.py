from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import (
    gaussian_filter,
    minimum_filter,
)


@dataclass(frozen=True)
class CraterAnalysis:
    crater_mask: np.ndarray
    crater_hazard: np.ndarray
    depression_depth: np.ndarray
    crater_count: int
    crater_percent: float


def validate_elevation(
    elevation: np.ndarray,
) -> None:
    if elevation.ndim != 2:
        raise ValueError(
            "Elevation must be a 2D array."
        )

    if elevation.shape[0] < 5 or elevation.shape[1] < 5:
        raise ValueError(
            "Elevation grid is too small for crater analysis."
        )

    if not np.all(np.isfinite(elevation)):
        raise ValueError(
            "Elevation contains non-finite values."
        )


def detect_craters(
    elevation: np.ndarray,
    *,
    neighborhood_radius: int = 5,
    minimum_depth_m: float = 1.0,
) -> CraterAnalysis:
    """
    Prototype terrain-based crater/depression detector.

    A candidate is identified when a terrain pixel is:
      1. A local minimum within the neighborhood.
      2. At least minimum_depth_m below the smoothed
         surrounding terrain.

    This is a crater-like depression detector, not a
    scientifically validated lunar crater classifier.
    """

    validate_elevation(elevation)

    if neighborhood_radius < 1:
        raise ValueError(
            "Neighborhood radius must be positive."
        )

    if minimum_depth_m <= 0:
        raise ValueError(
            "Minimum crater depth must be positive."
        )

    sigma = max(
        neighborhood_radius / 2.0,
        1.0,
    )

    # Estimate surrounding terrain.
    smoothed = gaussian_filter(
        elevation.astype(np.float32),
        sigma=sigma,
    )

    # Positive value means the pixel is below its
    # surrounding smoothed terrain.
    depression_depth = (
        smoothed - elevation
    )

    window_size = (
        neighborhood_radius * 2 + 1,
        neighborhood_radius * 2 + 1,
    )

    local_minimum = (
        elevation
        == minimum_filter(
            elevation,
            size=window_size,
        )
    )

    crater_mask = (
        local_minimum
        & (
            depression_depth
            >= minimum_depth_m
        )
    )

    # Convert depression depth to a normalized
    # hazard score from 0 to 1.
    crater_hazard = np.clip(
        depression_depth
        / max(
            minimum_depth_m * 5.0,
            1.0,
        ),
        0.0,
        1.0,
    ).astype(np.float32)

    # Only crater candidates contribute hazard.
    crater_hazard = np.where(
        crater_mask,
        crater_hazard,
        0.0,
    ).astype(np.float32)

    crater_count = int(
        crater_mask.sum()
    )

    crater_percent = (
        float(crater_mask.mean())
        * 100.0
    )

    return CraterAnalysis(
        crater_mask=crater_mask,
        crater_hazard=crater_hazard,
        depression_depth=(
            depression_depth.astype(
                np.float32
            )
        ),
        crater_count=crater_count,
        crater_percent=crater_percent,
    )


if __name__ == "__main__":
    print(
        "Crater analysis module loaded."
    )