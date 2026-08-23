from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class TerrainAnalysis:
    elevation: np.ndarray
    slope_degrees: np.ndarray
    roughness: np.ndarray
    hazard_score: np.ndarray
    suitability: np.ndarray


def normalize(array: np.ndarray) -> np.ndarray:
    """Normalize an array to [0, 1]."""

    minimum = float(np.nanmin(array))
    maximum = float(np.nanmax(array))

    if maximum - minimum < 1e-12:
        return np.zeros_like(array, dtype=np.float32)

    result = (array - minimum) / (maximum - minimum)

    return result.astype(np.float32)


def calculate_slope(
    elevation: np.ndarray,
) -> np.ndarray:
    """
    Estimate terrain slope in degrees.

    The input is an elevation/terrain grid.
    """

    elevation = elevation.astype(np.float32)

    dy, dx = np.gradient(elevation)

    gradient_magnitude = np.sqrt(
        dx**2 + dy**2
    )

    slope = np.degrees(
        np.arctan(gradient_magnitude)
    )

    return slope.astype(np.float32)


def calculate_roughness(
    elevation: np.ndarray,
) -> np.ndarray:
    """
    Estimate local terrain roughness.

    Roughness is calculated from the local
    deviation of each pixel from its neighborhood.
    """

    elevation = elevation.astype(np.float32)

    padded = np.pad(
        elevation,
        1,
        mode="edge",
    )

    center = padded[1:-1, 1:-1]

    neighborhood_sum = (
        padded[:-2, :-2]
        + padded[:-2, 1:-1]
        + padded[:-2, 2:]
        + padded[1:-1, :-2]
        + padded[1:-1, 2:]
        + padded[2:, :-2]
        + padded[2:, 1:-1]
        + padded[2:, 2:]
    )

    neighborhood_mean = (
        neighborhood_sum / 8.0
    )

    roughness = np.abs(
        center - neighborhood_mean
    )

    return roughness.astype(np.float32)


def calculate_hazard_score(
    slope: np.ndarray,
    roughness: np.ndarray,
) -> np.ndarray:
    """
    Combine normalized slope and roughness
    into a 0-1 landing hazard score.

    Higher score = more hazardous.
    """

    slope_norm = normalize(slope)
    roughness_norm = normalize(roughness)

    score = (
        0.65 * slope_norm
        + 0.35 * roughness_norm
    )

    return np.clip(
        score,
        0.0,
        1.0,
    ).astype(np.float32)


def classify_suitability(
    hazard_score: np.ndarray,
) -> np.ndarray:
    """
    Classify terrain into:

        0 = SAFE
        1 = CAUTION
        2 = HAZARD
    """

    suitability = np.zeros(
        hazard_score.shape,
        dtype=np.uint8,
    )

    suitability[
        hazard_score >= 0.35
    ] = 1

    suitability[
        hazard_score >= 0.65
    ] = 2

    return suitability


def analyze_terrain(
    elevation: np.ndarray,
) -> TerrainAnalysis:
    """
    Run the complete terrain hazard analysis.
    """

    elevation = np.asarray(
        elevation,
        dtype=np.float32,
    )

    if elevation.ndim != 2:
        raise ValueError(
            "Elevation must be a 2D array."
        )

    if elevation.size == 0:
        raise ValueError(
            "Elevation array cannot be empty."
        )

    if not np.isfinite(elevation).all():
        raise ValueError(
            "Elevation contains NaN or infinite values."
        )

    slope = calculate_slope(
        elevation
    )

    roughness = calculate_roughness(
        elevation
    )

    hazard = calculate_hazard_score(
        slope,
        roughness,
    )

    suitability = classify_suitability(
        hazard
    )

    return TerrainAnalysis(
        elevation=elevation,
        slope_degrees=slope,
        roughness=roughness,
        hazard_score=hazard,
        suitability=suitability,
    )