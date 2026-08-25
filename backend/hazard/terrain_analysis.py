from dataclasses import dataclass

import numpy as np


# ============================================================
# TERRAIN ANALYSIS RESULT
# ============================================================

@dataclass
class TerrainAnalysis:
    """
    Complete terrain-analysis result.

    suitability:
        0 = SAFE
        1 = CAUTION
        2 = HAZARD
    """

    elevation: np.ndarray
    slope_degrees: np.ndarray
    roughness: np.ndarray
    local_relief: np.ndarray
    hazard_score: np.ndarray
    suitability: np.ndarray


# ============================================================
# NORMALIZATION
# ============================================================

def normalize_array(
    array: np.ndarray,
) -> np.ndarray:
    """
    Normalize an array to the range [0, 1].
    """

    array = np.asarray(
        array,
        dtype=np.float32,
    )

    minimum = float(
        np.nanmin(array)
    )

    maximum = float(
        np.nanmax(array)
    )

    if (
        not np.isfinite(minimum)
        or not np.isfinite(maximum)
        or maximum - minimum < 1e-12
    ):
        return np.zeros_like(
            array,
            dtype=np.float32,
        )

    normalized = (
        array - minimum
    ) / (
        maximum - minimum
    )

    return np.clip(
        normalized,
        0.0,
        1.0,
    ).astype(
        np.float32
    )


# ============================================================
# SLOPE
# ============================================================

def calculate_slope_degrees(
    elevation: np.ndarray,
    pixel_size_m: float = 5.0,
) -> np.ndarray:
    """
    Calculate terrain slope in degrees.

    pixel_size_m is the physical spacing between DEM samples.

    Default:
        5 m source DEM

    The function intentionally keeps a default value so existing
    callers using analyze_terrain(elevation) continue to work.
    """

    elevation = np.asarray(
        elevation,
        dtype=np.float32,
    )

    if elevation.ndim != 2:
        raise ValueError(
            "Elevation data must be a 2D array."
        )

    if pixel_size_m <= 0:
        raise ValueError(
            "pixel_size_m must be greater than zero."
        )

    gradient_y, gradient_x = np.gradient(
        elevation,
        float(pixel_size_m),
        float(pixel_size_m),
    )

    gradient_magnitude = np.sqrt(
        gradient_x ** 2
        + gradient_y ** 2
    )

    slope_degrees = np.degrees(
        np.arctan(
            gradient_magnitude
        )
    )

    return slope_degrees.astype(
        np.float32
    )


# ============================================================
# ROUGHNESS
# ============================================================

def calculate_roughness(
    elevation: np.ndarray,
) -> np.ndarray:
    """
    Calculate local terrain roughness.

    Roughness is represented by the local standard deviation
    of elevation values.

    A 3x3 neighborhood is used.
    """

    elevation = np.asarray(
        elevation,
        dtype=np.float32,
    )

    padded = np.pad(
        elevation,
        pad_width=1,
        mode="edge",
    )

    neighborhoods = []

    for row_offset in range(3):
        for col_offset in range(3):

            window = padded[
                row_offset:
                row_offset
                + elevation.shape[0],

                col_offset:
                col_offset
                + elevation.shape[1],
            ]

            neighborhoods.append(
                window
            )

    stack = np.stack(
        neighborhoods,
        axis=0,
    )

    roughness = np.std(
        stack,
        axis=0,
    )

    return roughness.astype(
        np.float32
    )


# ============================================================
# LOCAL RELIEF
# ============================================================

def calculate_local_relief(
    elevation: np.ndarray,
    radius: int = 2,
) -> np.ndarray:
    """
    Calculate local relief.

    Local relief is the elevation range inside a local
    neighborhood.

    Example:
        radius=2 -> 5x5 neighborhood
    """

    elevation = np.asarray(
        elevation,
        dtype=np.float32,
    )

    if radius < 1:
        raise ValueError(
            "radius must be at least 1."
        )

    padded = np.pad(
        elevation,
        pad_width=radius,
        mode="edge",
    )

    local_min = np.full_like(
        elevation,
        np.inf,
        dtype=np.float32,
    )

    local_max = np.full_like(
        elevation,
        -np.inf,
        dtype=np.float32,
    )

    size = (
        2 * radius + 1
    )

    for row_offset in range(size):
        for col_offset in range(size):

            window = padded[
                row_offset:
                row_offset
                + elevation.shape[0],

                col_offset:
                col_offset
                + elevation.shape[1],
            ]

            local_min = np.minimum(
                local_min,
                window,
            )

            local_max = np.maximum(
                local_max,
                window,
            )

    relief = (
        local_max
        - local_min
    )

    return relief.astype(
        np.float32
    )


# ============================================================
# SLOPE HAZARD
# ============================================================

def calculate_slope_hazard(
    slope_degrees: np.ndarray,
) -> np.ndarray:
    """
    Convert slope into a normalized hazard value.

    0 degrees:
        0 hazard

    10 degrees or above:
        maximum slope hazard
    """

    slope = np.asarray(
        slope_degrees,
        dtype=np.float32,
    )

    hazard = (
        slope / 10.0
    )

    return np.clip(
        hazard,
        0.0,
        1.0,
    ).astype(
        np.float32
    )


# ============================================================
# HAZARD SCORE
# ============================================================

def calculate_hazard_score(
    slope_degrees: np.ndarray,
    roughness: np.ndarray,
    local_relief: np.ndarray,
) -> np.ndarray:
    """
    Calculate combined terrain hazard.

    Components:

        55% slope
        25% roughness
        20% local relief

    Slope receives the highest weight because excessive
    terrain inclination is a direct landing constraint.
    """

    slope_hazard = (
        calculate_slope_hazard(
            slope_degrees
        )
    )

    roughness_hazard = (
        normalize_array(
            roughness
        )
    )

    relief_hazard = (
        normalize_array(
            local_relief
        )
    )

    hazard = (
        0.55 * slope_hazard
        + 0.25 * roughness_hazard
        + 0.20 * relief_hazard
    )

    return np.clip(
        hazard,
        0.0,
        1.0,
    ).astype(
        np.float32
    )


# ============================================================
# SUITABILITY CLASSIFICATION
# ============================================================

def classify_suitability(
    hazard_score: np.ndarray,
) -> np.ndarray:
    """
    Convert hazard score into landing suitability.

    0 = SAFE
    1 = CAUTION
    2 = HAZARD

    Thresholds:

        < 0.35       SAFE
        0.35-<0.65   CAUTION
        >= 0.65      HAZARD
    """

    hazard = np.asarray(
        hazard_score,
        dtype=np.float32,
    )

    suitability = np.zeros(
        hazard.shape,
        dtype=np.uint8,
    )

    suitability[
        hazard >= 0.35
    ] = 1

    suitability[
        hazard >= 0.65
    ] = 2

    return suitability


# ============================================================
# MAIN TERRAIN ANALYSIS
# ============================================================

def analyze_terrain(
    elevation: np.ndarray,
    pixel_size_m: float = 5.0,
) -> TerrainAnalysis:
    """
    Run complete terrain analysis.

    Existing code can continue using:

        analyze_terrain(elevation)

    New code can specify physical DEM resolution:

        analyze_terrain(
            elevation,
            pixel_size_m=5.0,
        )
    """

    elevation = np.asarray(
        elevation,
        dtype=np.float32,
    )

    if elevation.ndim != 2:
        raise ValueError(
            "Elevation data must be a 2D array."
        )

    if elevation.size == 0:
        raise ValueError(
            "Elevation data cannot be empty."
        )

    if not np.all(
        np.isfinite(elevation)
    ):
        raise ValueError(
            "Elevation data contains NaN or infinite values."
        )

    # --------------------------------------------------------
    # Terrain metrics
    # --------------------------------------------------------

    slope_degrees = (
        calculate_slope_degrees(
            elevation,
            pixel_size_m=pixel_size_m,
        )
    )

    roughness = (
        calculate_roughness(
            elevation
        )
    )

    local_relief = (
        calculate_local_relief(
            elevation
        )
    )

    # --------------------------------------------------------
    # Hazard fusion
    # --------------------------------------------------------

    hazard_score = (
        calculate_hazard_score(
            slope_degrees,
            roughness,
            local_relief,
        )
    )

    # --------------------------------------------------------
    # Suitability
    # --------------------------------------------------------

    suitability = (
        classify_suitability(
            hazard_score
        )
    )

    # --------------------------------------------------------
    # Return complete analysis
    # --------------------------------------------------------

    return TerrainAnalysis(
        elevation=elevation,
        slope_degrees=slope_degrees,
        roughness=roughness,
        local_relief=local_relief,
        hazard_score=hazard_score,
        suitability=suitability,
    )