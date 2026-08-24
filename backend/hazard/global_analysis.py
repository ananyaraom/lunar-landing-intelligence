from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from backend.hazard.tile_analysis import TileAnalysisResult


@dataclass(frozen=True)
class GlobalLandingZone:
    """Best landing region found across the complete DEM."""

    row: int
    col: int

    size_pixels: int

    mean_hazard: float
    max_hazard: float

    suitability: str


@dataclass(frozen=True)
class GlobalAnalysisResult:
    """Combined analysis of the complete uploaded DEM."""

    hazard_map: np.ndarray
    suitability_map: np.ndarray

    safe_pixels: int
    caution_pixels: int
    hazard_pixels: int

    safe_percent: float
    caution_percent: float
    hazard_percent: float

    mean_hazard: float
    max_hazard: float

    best_landing_zone: GlobalLandingZone


def assemble_global_maps(
    tile_results: list[TileAnalysisResult],
    *,
    source_height: int,
    source_width: int,
    scale_factor: int = 5,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Reassemble all tile results into one global map.

    Every source DEM pixel represents scale_factor ×
    scale_factor output pixels.

    For a 5 m → 1 m conversion:

        scale_factor = 5
    """

    if not tile_results:
        raise ValueError(
            "No tile analysis results supplied."
        )

    if source_height <= 0 or source_width <= 0:
        raise ValueError(
            "Source dimensions must be positive."
        )

    if scale_factor <= 0:
        raise ValueError(
            "scale_factor must be positive."
        )

    output_height = (
        source_height * scale_factor
    )

    output_width = (
        source_width * scale_factor
    )

    hazard_map = np.full(
        (
            output_height,
            output_width,
        ),
        np.nan,
        dtype=np.float32,
    )

    suitability_map = np.full(
        (
            output_height,
            output_width,
        ),
        255,
        dtype=np.uint8,
    )

    for result in tile_results:

        source_row = result.row
        source_col = result.col

        tile_height, tile_width = (
            result.terrain_shape
        )

        output_row = (
            source_row * scale_factor
        )

        output_col = (
            source_col * scale_factor
        )

        output_bottom = (
            output_row + tile_height
        )

        output_right = (
            output_col + tile_width
        )

        if output_bottom > output_height:
            raise ValueError(
                "Tile extends beyond global "
                "hazard-map height."
            )

        if output_right > output_width:
            raise ValueError(
                "Tile extends beyond global "
                "hazard-map width."
            )

        hazard_map[
            output_row:output_bottom,
            output_col:output_right,
        ] = result.hazard_score

        suitability_map[
            output_row:output_bottom,
            output_col:output_right,
        ] = result.suitability

    return (
        hazard_map,
        suitability_map,
    )


def find_global_landing_zone(
    hazard_map: np.ndarray,
    *,
    window_size: int = 10,
) -> GlobalLandingZone:
    """
    Find the lowest-hazard landing window across
    the entire assembled terrain.

    The search is performed on the 1 m hazard map.
    """

    if hazard_map.ndim != 2:
        raise ValueError(
            "hazard_map must be 2D."
        )

    height, width = (
        hazard_map.shape
    )

    if (
        window_size <= 0
        or window_size > height
        or window_size > width
    ):
        raise ValueError(
            "Invalid landing window size."
        )

    best_row = 0
    best_col = 0
    best_mean = float("inf")
    best_max = float("inf")

    for row in range(
        0,
        height - window_size + 1,
    ):

        for col in range(
            0,
            width - window_size + 1,
        ):

            window = hazard_map[
                row:row + window_size,
                col:col + window_size,
            ]

            if np.isnan(window).any():
                continue

            mean_hazard = float(
                window.mean()
            )

            max_hazard = float(
                window.max()
            )

            better = (
                mean_hazard < best_mean
                or (
                    np.isclose(
                        mean_hazard,
                        best_mean,
                    )
                    and max_hazard < best_max
                )
            )

            if better:
                best_mean = mean_hazard
                best_max = max_hazard
                best_row = row
                best_col = col

    if not np.isfinite(best_mean):
        raise ValueError(
            "No valid landing zone exists."
        )

    if best_max < 0.33:
        suitability = "SAFE"
    elif best_max < 0.66:
        suitability = "CAUTION"
    else:
        suitability = "HAZARD"

    return GlobalLandingZone(
        row=best_row,
        col=best_col,
        size_pixels=window_size,
        mean_hazard=best_mean,
        max_hazard=best_max,
        suitability=suitability,
    )


def analyze_global_terrain(
    tile_results: list[TileAnalysisResult],
    *,
    source_height: int,
    source_width: int,
    scale_factor: int = 5,
    landing_window_size: int = 10,
) -> GlobalAnalysisResult:
    """
    Combine all tile analyses and perform global
    landing-site selection.
    """

    hazard_map, suitability_map = (
        assemble_global_maps(
            tile_results,
            source_height=source_height,
            source_width=source_width,
            scale_factor=scale_factor,
        )
    )

    valid_hazard = (
        hazard_map[
            np.isfinite(hazard_map)
        ]
    )

    if valid_hazard.size == 0:
        raise ValueError(
            "Global hazard map contains no valid data."
        )

    valid_suitability = (
        suitability_map[
            suitability_map != 255
        ]
    )

    safe_pixels = int(
        (valid_suitability == 0).sum()
    )

    caution_pixels = int(
        (valid_suitability == 1).sum()
    )

    hazard_pixels = int(
        (valid_suitability == 2).sum()
    )

    total_pixels = (
        valid_suitability.size
    )

    safe_percent = (
        safe_pixels
        / total_pixels
        * 100.0
    )

    caution_percent = (
        caution_pixels
        / total_pixels
        * 100.0
    )

    hazard_percent = (
        hazard_pixels
        / total_pixels
        * 100.0
    )

    best_landing_zone = (
        find_global_landing_zone(
            hazard_map,
            window_size=landing_window_size,
        )
    )

    return GlobalAnalysisResult(
        hazard_map=hazard_map,
        suitability_map=suitability_map,

        safe_pixels=safe_pixels,
        caution_pixels=caution_pixels,
        hazard_pixels=hazard_pixels,

        safe_percent=safe_percent,
        caution_percent=caution_percent,
        hazard_percent=hazard_percent,

        mean_hazard=float(
            valid_hazard.mean()
        ),

        max_hazard=float(
            valid_hazard.max()
        ),

        best_landing_zone=(
            best_landing_zone
        ),
    )