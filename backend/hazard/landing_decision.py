from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from backend.hazard.global_analysis import GlobalLandingZone


@dataclass(frozen=True)
class LandingDecision:
    """Explainable landing-site decision."""

    decision: str
    suitability: str

    row: int
    col: int
    size_pixels: int
    size_m: float

    mean_hazard: float
    max_hazard: float

    slope_mean_degrees: float
    slope_max_degrees: float

    crater_pixels: int
    crater_percent: float

    roughness_mean: float
    roughness_max: float

    confidence: str

    reasons: list[str]


def assess_landing_zone(
    landing_zone: GlobalLandingZone,
    *,
    slope_map: np.ndarray,
    crater_mask: np.ndarray,
    roughness_map: np.ndarray,
    pixel_size_m: float = 1.0,
) -> LandingDecision:
    """
    Produce an explainable assessment for the selected
    global landing zone.
    """

    row = landing_zone.row
    col = landing_zone.col
    size = landing_zone.size_pixels

    height, width = slope_map.shape

    if (
        crater_mask.shape != slope_map.shape
        or roughness_map.shape != slope_map.shape
    ):
        raise ValueError(
            "Slope, crater and roughness maps must "
            "have identical dimensions."
        )

    if (
        row < 0
        or col < 0
        or row + size > height
        or col + size > width
    ):
        raise ValueError(
            "Landing zone lies outside terrain maps."
        )

    slope_window = slope_map[
        row:row + size,
        col:col + size,
    ]

    crater_window = crater_mask[
        row:row + size,
        col:col + size,
    ]

    roughness_window = roughness_map[
        row:row + size,
        col:col + size,
    ]

    slope_mean = float(
        np.mean(slope_window)
    )

    slope_max = float(
        np.max(slope_window)
    )

    crater_pixels = int(
        np.sum(crater_window)
    )

    total_pixels = crater_window.size

    crater_percent = (
        crater_pixels
        / total_pixels
        * 100.0
    )

    roughness_mean = float(
        np.mean(roughness_window)
    )

    roughness_max = float(
        np.max(roughness_window)
    )

    reasons: list[str] = []

    # -----------------------------------------------------
    # Slope assessment
    # -----------------------------------------------------

    if slope_mean < 5.0:
        reasons.append(
            "Low mean slope suitable for landing."
        )
    elif slope_mean < 10.0:
        reasons.append(
            "Moderate mean slope; landing remains feasible."
        )
    else:
        reasons.append(
            "High mean slope increases landing risk."
        )

    # -----------------------------------------------------
    # Crater assessment
    # -----------------------------------------------------

    if crater_pixels == 0:
        reasons.append(
            "No detected crater-like terrain inside "
            "the selected landing zone."
        )
    elif crater_percent < 5.0:
        reasons.append(
            "Only a small portion of the landing zone "
            "contains crater-like terrain."
        )
    else:
        reasons.append(
            "Crater-like terrain is present inside "
            "the landing zone."
        )

    # -----------------------------------------------------
    # Roughness assessment
    # -----------------------------------------------------

    if roughness_mean < 1.0:
        reasons.append(
            "Low surface roughness indicates relatively "
            "uniform terrain."
        )
    else:
        reasons.append(
            "Surface roughness contributes additional "
            "terrain uncertainty."
        )

    # -----------------------------------------------------
    # Hazard assessment
    # -----------------------------------------------------

    if landing_zone.max_hazard < 0.33:
        reasons.append(
            "Maximum evaluated hazard is below the "
            "safe threshold."
        )
    elif landing_zone.max_hazard < 0.66:
        reasons.append(
            "Maximum evaluated hazard falls in the "
            "caution range."
        )
    else:
        reasons.append(
            "Maximum evaluated hazard is high."
        )

    # -----------------------------------------------------
    # Decision
    # -----------------------------------------------------

    if landing_zone.suitability == "SAFE":
        decision = "RECOMMENDED"
        confidence = "HIGH"
    elif landing_zone.suitability == "CAUTION":
        decision = "CONDITIONAL"
        confidence = "MEDIUM"
    else:
        decision = "NOT_RECOMMENDED"
        confidence = "LOW"

    size_m = (
        size * pixel_size_m
    )

    return LandingDecision(
        decision=decision,
        suitability=landing_zone.suitability,

        row=row,
        col=col,

        size_pixels=size,
        size_m=size_m,

        mean_hazard=float(
            landing_zone.mean_hazard
        ),

        max_hazard=float(
            landing_zone.max_hazard
        ),

        slope_mean_degrees=slope_mean,
        slope_max_degrees=slope_max,

        crater_pixels=crater_pixels,
        crater_percent=crater_percent,

        roughness_mean=roughness_mean,
        roughness_max=roughness_max,

        confidence=confidence,

        reasons=reasons,
    )