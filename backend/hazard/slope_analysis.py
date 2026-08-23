from __future__ import annotations

from dataclasses import dataclass

import numpy as np


SLOPE_HAZARD_THRESHOLD_DEGREES = 10.0


@dataclass(frozen=True)
class SlopeAnalysis:
    slope_degrees: np.ndarray
    hazard_mask: np.ndarray
    safe_mask: np.ndarray
    caution_mask: np.ndarray
    hazard_percent: float
    max_slope_degrees: float
    mean_slope_degrees: float


def validate_terrain(
    elevation: np.ndarray,
    pixel_size_m: float,
) -> None:
    """Validate a 2D terrain/elevation grid."""

    if elevation.ndim != 2:
        raise ValueError(
            "Elevation must be a 2D array."
        )

    if elevation.shape[0] < 2 or elevation.shape[1] < 2:
        raise ValueError(
            "Elevation grid must be at least 2x2."
        )

    if not np.all(np.isfinite(elevation)):
        raise ValueError(
            "Elevation contains non-finite values."
        )

    if pixel_size_m <= 0:
        raise ValueError(
            "Pixel size must be positive."
        )


def calculate_slope_degrees(
    elevation: np.ndarray,
    *,
    pixel_size_m: float = 1.0,
) -> np.ndarray:
    """
    Calculate terrain slope in degrees.

    The elevation grid is assumed to be sampled at a known
    physical spacing. For the SIH high-resolution terrain
    representation this should normally be 1 metre.
    """

    validate_terrain(
        elevation,
        pixel_size_m,
    )

    dz_dy, dz_dx = np.gradient(
        elevation.astype(np.float32),
        pixel_size_m,
        pixel_size_m,
    )

    gradient_magnitude = np.sqrt(
        dz_dx ** 2 + dz_dy ** 2
    )

    slope_radians = np.arctan(
        gradient_magnitude
    )

    slope_degrees = np.degrees(
        slope_radians
    )

    return slope_degrees.astype(
        np.float32
    )


def analyze_slope(
    elevation: np.ndarray,
    *,
    pixel_size_m: float = 1.0,
    hazard_threshold_degrees: float = (
        SLOPE_HAZARD_THRESHOLD_DEGREES
    ),
) -> SlopeAnalysis:
    """
    Analyze terrain slope and classify slope hazard.

    SAFE:
        slope < 5°

    CAUTION:
        5° <= slope < 10°

    HAZARD:
        slope >= 10°
    """

    if hazard_threshold_degrees <= 0:
        raise ValueError(
            "Hazard threshold must be positive."
        )

    slope_degrees = calculate_slope_degrees(
        elevation,
        pixel_size_m=pixel_size_m,
    )

    hazard_mask = (
        slope_degrees >= hazard_threshold_degrees
    )

    caution_mask = (
        (slope_degrees >= 5.0)
        & (
            slope_degrees
            < hazard_threshold_degrees
        )
    )

    safe_mask = (
        slope_degrees < 5.0
    )

    hazard_percent = (
        float(hazard_mask.mean()) * 100.0
    )

    return SlopeAnalysis(
        slope_degrees=slope_degrees,
        hazard_mask=hazard_mask,
        safe_mask=safe_mask,
        caution_mask=caution_mask,
        hazard_percent=hazard_percent,
        max_slope_degrees=float(
            slope_degrees.max()
        ),
        mean_slope_degrees=float(
            slope_degrees.mean()
        ),
    )


if __name__ == "__main__":

    size = 80

    x = np.arange(
        size,
        dtype=np.float32,
    )

    elevation = (
        x[None, :] * 0.25
    ).repeat(
        size,
        axis=0,
    )

    result = analyze_slope(
        elevation,
        pixel_size_m=1.0,
    )

    print("SLOPE ANALYSIS")
    print("---------------")
    print(
        "GRID:",
        result.slope_degrees.shape,
    )
    print(
        "PIXEL SIZE:",
        "1.0 m",
    )
    print(
        "MEAN SLOPE:",
        f"{result.mean_slope_degrees:.3f}°",
    )
    print(
        "MAX SLOPE:",
        f"{result.max_slope_degrees:.3f}°",
    )
    print(
        "HAZARD THRESHOLD:",
        f"{SLOPE_HAZARD_THRESHOLD_DEGREES:.1f}°",
    )
    print(
        "HAZARD PIXELS:",
        int(result.hazard_mask.sum()),
    )
    print(
        "HAZARD PERCENT:",
        f"{result.hazard_percent:.2f}%",
    )