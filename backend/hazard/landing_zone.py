from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class LandingZone:
    row: int
    col: int
    size: int
    mean_hazard: float
    max_hazard: float
    suitability: str


def find_landing_zones(
    hazard_score: np.ndarray,
    *,
    window_size: int = 10,
    max_mean_hazard: float = 0.35,
    max_hazard: float = 0.65,
) -> list[LandingZone]:
    """
    Search the hazard map for candidate landing areas.

    A candidate is accepted when the complete window has:
      - mean hazard <= max_mean_hazard
      - maximum hazard <= max_hazard

    The returned row/col represents the top-left corner
    of the candidate landing window.
    """

    hazard_score = np.asarray(
        hazard_score,
        dtype=np.float32,
    )

    if hazard_score.ndim != 2:
        raise ValueError(
            "hazard_score must be a 2D array."
        )

    height, width = hazard_score.shape

    if window_size <= 0:
        raise ValueError(
            "window_size must be positive."
        )

    if (
        window_size > height
        or window_size > width
    ):
        raise ValueError(
            "window_size is larger than the hazard map."
        )

    candidates: list[LandingZone] = []

    for row in range(
        height - window_size + 1
    ):
        for col in range(
            width - window_size + 1
        ):
            window = hazard_score[
                row : row + window_size,
                col : col + window_size,
            ]

            mean_hazard = float(
                np.mean(window)
            )

            maximum_hazard = float(
                np.max(window)
            )

            if (
                mean_hazard <= max_mean_hazard
                and maximum_hazard <= max_hazard
            ):
                candidates.append(
                    LandingZone(
                        row=row,
                        col=col,
                        size=window_size,
                        mean_hazard=mean_hazard,
                        max_hazard=maximum_hazard,
                        suitability="SAFE",
                    )
                )

    candidates.sort(
        key=lambda zone: (
            zone.mean_hazard,
            zone.max_hazard,
        )
    )

    return candidates


def select_best_landing_zone(
    hazard_score: np.ndarray,
    *,
    window_size: int = 10,
) -> LandingZone | None:
    """
    Select the safest sufficiently large landing region.
    """

    candidates = find_landing_zones(
        hazard_score,
        window_size=window_size,
    )

    if not candidates:
        return None

    return candidates[0]


def landing_zone_center(
    zone: LandingZone,
) -> tuple[float, float]:
    """
    Return the center pixel of a landing zone.
    """

    center_row = (
        zone.row + (zone.size - 1) / 2.0
    )

    center_col = (
        zone.col + (zone.size - 1) / 2.0
    )

    return center_row, center_col