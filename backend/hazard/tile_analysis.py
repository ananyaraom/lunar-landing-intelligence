from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from backend.terrain.resolution import create_1m_grid
from backend.terrain.tiling import TerrainTile
from backend.hazard.slope_analysis import analyze_slope
from backend.hazard.crater_analysis import detect_craters
from backend.hazard.crater_regions import extract_crater_regions


@dataclass(frozen=True)
class TileAnalysisResult:
    """Complete hazard analysis result for one DEM tile."""

    row: int
    col: int

    source_shape: tuple[int, int]
    terrain_shape: tuple[int, int]

    source_pixel_size_m: float
    output_pixel_size_m: float

    elevation_min: float
    elevation_max: float

    slope_mean_degrees: float
    slope_max_degrees: float
    slope_hazard_percent: float

    crater_candidate_pixels: int
    crater_candidate_percent: float
    crater_regions: list

    hazard_score: np.ndarray
    suitability: np.ndarray

    mean_hazard: float
    max_hazard: float


def normalize_layer(
    values: np.ndarray,
) -> np.ndarray:
    """Normalize an array to the range 0..1."""

    values = np.asarray(
        values,
        dtype=np.float32,
    )

    minimum = float(
        np.min(values)
    )

    maximum = float(
        np.max(values)
    )

    if maximum - minimum < 1e-8:
        return np.zeros_like(
            values,
            dtype=np.float32,
        )

    return (
        (values - minimum)
        / (maximum - minimum)
    ).astype(
        np.float32
    )


def build_tile_hazard_score(
    elevation: np.ndarray,
    slope_degrees: np.ndarray,
    crater_hazard: np.ndarray,
) -> np.ndarray:
    """
    Combine terrain hazards into a normalized
    0..1 hazard score.

    Prototype weights:

        slope      50%
        crater     30%
        roughness  20%
    """

    slope_component = np.clip(
        slope_degrees / 30.0,
        0.0,
        1.0,
    )

    crater_component = np.clip(
        crater_hazard,
        0.0,
        1.0,
    )

    gx = np.gradient(
        elevation,
        axis=1,
    )

    gy = np.gradient(
        elevation,
        axis=0,
    )

    roughness = np.sqrt(
        gx ** 2 + gy ** 2
    )

    roughness_component = (
        normalize_layer(
            roughness
        )
    )

    hazard_score = (
        0.50 * slope_component
        + 0.30 * crater_component
        + 0.20 * roughness_component
    )

    return np.clip(
        hazard_score,
        0.0,
        1.0,
    ).astype(
        np.float32
    )


def classify_suitability(
    hazard_score: np.ndarray,
) -> np.ndarray:
    """
    Classify terrain:

        0 = SAFE
        1 = CAUTION
        2 = HAZARD
    """

    suitability = np.zeros_like(
        hazard_score,
        dtype=np.uint8,
    )

    suitability[
        hazard_score >= 0.33
    ] = 1

    suitability[
        hazard_score >= 0.66
    ] = 2

    return suitability


def analyze_tile(
    tile: TerrainTile,
    *,
    neighborhood_radius: int = 5,
    minimum_depth_m: float = 1.0,
) -> TileAnalysisResult:
    """
    Run the complete terrain-hazard pipeline
    on one source DEM tile.
    """

    if tile.array.ndim != 2:
        raise ValueError(
            "Terrain tile must contain a 2D array."
        )

    # -----------------------------------------------------
    # 5m → 1m terrain
    # -----------------------------------------------------

    terrain = create_1m_grid(
        tile.array
    )

    # -----------------------------------------------------
    # Slope
    # -----------------------------------------------------

    slope = analyze_slope(
        terrain.array,
        pixel_size_m=(
            terrain.pixel_size_m
        ),
    )

    # -----------------------------------------------------
    # Crater-like terrain
    # -----------------------------------------------------

    crater = detect_craters(
        terrain.array,
        neighborhood_radius=(
            neighborhood_radius
        ),
        minimum_depth_m=(
            minimum_depth_m
        ),
    )

    # -----------------------------------------------------
    # Crater regions
    # -----------------------------------------------------

    crater_regions = (
        extract_crater_regions(
            crater.crater_mask,
            crater.depression_depth,
            pixel_size_m=(
                terrain.pixel_size_m
            ),
            min_area_pixels=8,
            max_area_pixels=2500,
        )
    )

    # -----------------------------------------------------
    # Hazard fusion
    # -----------------------------------------------------

    hazard_score = (
        build_tile_hazard_score(
            terrain.array,
            slope.slope_degrees,
            crater.crater_hazard,
        )
    )

    suitability = (
        classify_suitability(
            hazard_score
        )
    )

    return TileAnalysisResult(
        row=int(tile.row),
        col=int(tile.col),

        source_shape=(
            int(tile.height),
            int(tile.width),
        ),

        terrain_shape=(
            int(terrain.array.shape[0]),
            int(terrain.array.shape[1]),
        ),

        source_pixel_size_m=float(
            terrain.source_pixel_size_m
        ),

        output_pixel_size_m=float(
            terrain.pixel_size_m
        ),

        elevation_min=float(
            terrain.array.min()
        ),

        elevation_max=float(
            terrain.array.max()
        ),

        slope_mean_degrees=float(
            slope.mean_slope_degrees
        ),

        slope_max_degrees=float(
            slope.max_slope_degrees
        ),

        slope_hazard_percent=float(
            slope.hazard_percent
        ),

        crater_candidate_pixels=int(
            crater.crater_count
        ),

        crater_candidate_percent=float(
            crater.crater_percent
        ),

        crater_regions=(
            crater_regions
        ),

        hazard_score=(
            hazard_score
        ),

        suitability=(
            suitability
        ),

        mean_hazard=float(
            hazard_score.mean()
        ),

        max_hazard=float(
            hazard_score.max()
        ),
    )


def analyze_tiles(
    tiles: list[TerrainTile],
    *,
    neighborhood_radius: int = 5,
    minimum_depth_m: float = 1.0,
) -> list[TileAnalysisResult]:
    """
    Analyze every terrain tile.

    Results remain in the same order as the
    supplied tile list.
    """

    if not tiles:
        raise ValueError(
            "No terrain tiles were supplied."
        )

    results = []

    for tile in tiles:

        result = analyze_tile(
            tile,
            neighborhood_radius=(
                neighborhood_radius
            ),
            minimum_depth_m=(
                minimum_depth_m
            ),
        )

        results.append(
            result
        )

    return results


if __name__ == "__main__":
    print(
        "Tile analysis module loaded."
    )