from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np
import rasterio
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend.terrain.resolution import create_1m_grid
from backend.hazard.slope_analysis import analyze_slope
from backend.hazard.crater_analysis import detect_craters
from backend.hazard.crater_regions import extract_crater_regions


# =========================================================
# APPLICATION
# =========================================================

app = FastAPI(
    title="Lunar Landing Intelligence API",
    description=(
        "AI-assisted lunar terrain reconstruction, "
        "hazard analysis and landing-site assessment."
    ),
    version="2.0.0",
)


# =========================================================
# CORS
# =========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# PATHS
# =========================================================

OUTPUT_DIR = Path("outputs")
UPLOAD_DIR = Path("data/uploads")

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# =========================================================
# ROOT
# =========================================================

@app.get("/")
def root():
    return {
        "system": "Lunar Landing Intelligence",
        "status": "online",
        "version": "2.0.0",
        "pipeline": [
            "Terrain Input",
            "5m to 1m Terrain Grid",
            "Slope Analysis",
            "Crater-like Terrain Detection",
            "Crater Region Analysis",
            "Hazard Assessment",
            "Landing-site Assessment",
            "Mission Report",
        ],
    }


# =========================================================
# HEALTH
# =========================================================

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "terrain_pipeline": True,
        "upload_enabled": True,
    }


# =========================================================
# TERRAIN LOADING
# =========================================================

def load_dem(
    file_path: Path,
) -> tuple[np.ndarray, dict]:
    """
    Load the first band of a GeoTIFF DEM.

    Returns:
        elevation array
        metadata dictionary
    """

    try:
        with rasterio.open(file_path) as src:

            elevation = src.read(
                1
            ).astype(
                np.float32
            )

            metadata = {
                "width": int(
                    src.width
                ),
                "height": int(
                    src.height
                ),
                "crs": (
                    str(src.crs)
                    if src.crs
                    else None
                ),
                "transform": str(
                    src.transform
                ),
                "pixel_size_x": float(
                    abs(
                        src.transform.a
                    )
                ),
                "pixel_size_y": float(
                    abs(
                        src.transform.e
                    )
                ),
                "nodata": (
                    float(src.nodata)
                    if src.nodata
                    is not None
                    else None
                ),
            }

    except Exception as exc:
        raise ValueError(
            f"Unable to read DEM: {exc}"
        ) from exc

    if elevation.ndim != 2:
        raise ValueError(
            "DEM must contain a 2D elevation grid."
        )

    if elevation.size == 0:
        raise ValueError(
            "DEM contains no pixels."
        )

    # Handle nodata.
    nodata = metadata["nodata"]

    if nodata is not None:
        elevation = np.where(
            elevation == nodata,
            np.nan,
            elevation,
        )

    if not np.any(
        np.isfinite(elevation)
    ):
        raise ValueError(
            "DEM contains no valid elevation values."
        )

    # Replace invalid pixels conservatively
    # with the median of valid terrain.
    valid = elevation[
        np.isfinite(elevation)
    ]

    median_elevation = float(
        np.median(valid)
    )

    elevation = np.where(
        np.isfinite(elevation),
        elevation,
        median_elevation,
    ).astype(
        np.float32
    )

    return (
        elevation,
        metadata,
    )


# =========================================================
# TILE EXTRACTION
# =========================================================

def select_analysis_tile(
    elevation: np.ndarray,
    tile_size: int = 16,
) -> tuple[np.ndarray, int, int]:
    """
    Select a representative tile from the DEM.

    For the current prototype we select the tile with
    the greatest elevation variation.

    This keeps the analysis deterministic while we
    build the interactive pipeline.

    Returns:
        tile
        row offset
        column offset
    """

    height, width = elevation.shape

    if (
        height < tile_size
        or width < tile_size
    ):
        raise ValueError(
            f"DEM must be at least "
            f"{tile_size}x{tile_size} pixels."
        )

    best_row = 0
    best_col = 0
    best_std = -1.0

    for row in range(
        0,
        height - tile_size + 1,
        tile_size,
    ):

        for col in range(
            0,
            width - tile_size + 1,
            tile_size,
        ):

            tile = elevation[
                row:row + tile_size,
                col:col + tile_size,
            ]

            variation = float(
                np.std(tile)
            )

            if variation > best_std:
                best_std = variation
                best_row = row
                best_col = col

    selected = elevation[
        best_row:best_row + tile_size,
        best_col:best_col + tile_size,
    ]

    return (
        selected,
        best_row,
        best_col,
    )


# =========================================================
# HAZARD FUSION
# =========================================================

def normalize_layer(
    values: np.ndarray,
) -> np.ndarray:
    """
    Normalize a numeric terrain layer to 0..1.
    """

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


def build_hazard_score(
    slope_degrees: np.ndarray,
    crater_hazard: np.ndarray,
    elevation: np.ndarray,
) -> np.ndarray:
    """
    Build a prototype combined terrain hazard score.

    Current engineering weights:

        slope     = 50%
        crater    = 30%
        roughness = 20%

    These are prototype weights and should be
    documented as such.
    """

    slope_hazard = np.clip(
        slope_degrees / 30.0,
        0.0,
        1.0,
    )

    crater_component = np.clip(
        crater_hazard,
        0.0,
        1.0,
    )

    # Terrain roughness proxy.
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

    hazard = (
        0.50 * slope_hazard
        + 0.30 * crater_component
        + 0.20 * roughness_component
    )

    return np.clip(
        hazard,
        0.0,
        1.0,
    ).astype(
        np.float32
    )


# =========================================================
# LANDING ZONE SEARCH
# =========================================================

def find_best_landing_zone(
    hazard_score: np.ndarray,
    window_size: int = 10,
) -> Optional[dict]:
    """
    Search the hazard map for the lowest-risk
    contiguous square landing region.
    """

    height, width = (
        hazard_score.shape
    )

    if (
        height < window_size
        or width < window_size
    ):
        return None

    best = None

    for row in range(
        height - window_size + 1
    ):

        for col in range(
            width - window_size + 1
        ):

            window = hazard_score[
                row:row + window_size,
                col:col + window_size,
            ]

            mean_hazard = float(
                np.mean(window)
            )

            max_hazard = float(
                np.max(window)
            )

            candidate = {
                "top_left_row": row,
                "top_left_col": col,
                "size": window_size,
                "center_row": (
                    row
                    + (window_size - 1)
                    / 2.0
                ),
                "center_col": (
                    col
                    + (window_size - 1)
                    / 2.0
                ),
                "mean_hazard": mean_hazard,
                "max_hazard": max_hazard,
            }

            if (
                best is None
                or mean_hazard
                < best["mean_hazard"]
            ):
                best = candidate

    return best


# =========================================================
# SURFACE CLASSIFICATION
# =========================================================

def classify_hazard(
    hazard_score: np.ndarray,
) -> np.ndarray:
    """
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


# =========================================================
# MAIN ANALYSIS
# =========================================================

@app.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
):
    """
    Analyze the specific DEM uploaded by the user.
    """

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No terrain file supplied.",
        )

    suffix = Path(
        file.filename
    ).suffix.lower()

    if suffix not in (
        ".tif",
        ".tiff",
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "Please upload a GeoTIFF DEM "
                "(.tif or .tiff)."
            ),
        )

    # -----------------------------------------------------
    # Save uploaded file
    # -----------------------------------------------------

    safe_name = Path(
        file.filename
    ).name

    upload_path = (
        UPLOAD_DIR
        / safe_name
    )

    try:
        contents = await file.read()

        upload_path.write_bytes(
            contents
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Could not save uploaded file: "
                f"{exc}"
            ),
        ) from exc

    # -----------------------------------------------------
    # Load DEM
    # -----------------------------------------------------

    try:
        elevation, metadata = (
            load_dem(upload_path)
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    # -----------------------------------------------------
    # Select analysis tile
    # -----------------------------------------------------

    try:
        tile, tile_row, tile_col = (
            select_analysis_tile(
                elevation,
                tile_size=16,
            )
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    # -----------------------------------------------------
    # Create 1m terrain
    # -----------------------------------------------------

    terrain = create_1m_grid(
        tile
    )

    # -----------------------------------------------------
    # Slope
    # -----------------------------------------------------

    slope = analyze_slope(
        terrain.array,
        pixel_size_m=terrain.pixel_size_m,
    )

    # -----------------------------------------------------
    # Crater-like terrain
    # -----------------------------------------------------

    crater = detect_craters(
        terrain.array,
        neighborhood_radius=5,
        minimum_depth_m=1.0,
    )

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
        build_hazard_score(
            slope.slope_degrees,
            crater.crater_hazard,
            terrain.array,
        )
    )

    suitability = (
        classify_hazard(
            hazard_score
        )
    )

    # -----------------------------------------------------
    # Landing zone
    # -----------------------------------------------------

    best_zone = (
        find_best_landing_zone(
            hazard_score,
            window_size=10,
        )
    )

    if best_zone is None:
        raise HTTPException(
            status_code=422,
            detail=(
                "No landing zone could be "
                "evaluated for this terrain."
            ),
        )

    # -----------------------------------------------------
    # Surface statistics
    # -----------------------------------------------------

    total_pixels = int(
        suitability.size
    )

    safe_pixels = int(
        np.sum(
            suitability == 0
        )
    )

    caution_pixels = int(
        np.sum(
            suitability == 1
        )
    )

    hazard_pixels = int(
        np.sum(
            suitability == 2
        )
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

    # -----------------------------------------------------
    # Landing decision
    # -----------------------------------------------------

    mean_hazard = (
        best_zone["mean_hazard"]
    )

    if mean_hazard < 0.33:
        decision = "RECOMMENDED"
        suitability_label = "SAFE"

    elif mean_hazard < 0.66:
        decision = "CONDITIONAL"
        suitability_label = "CAUTION"

    else:
        decision = "NOT RECOMMENDED"
        suitability_label = "HAZARD"

    # -----------------------------------------------------
    # Response
    # -----------------------------------------------------

    return {
        "status": "success",

        "input": {
            "filename": safe_name,
            "format": "GeoTIFF DEM",
            "width": metadata["width"],
            "height": metadata["height"],
            "crs": metadata["crs"],
            "pixel_size_x_m": metadata[
                "pixel_size_x"
            ],
            "pixel_size_y_m": metadata[
                "pixel_size_y"
            ],
        },

        "analysis_tile": {
            "source_row": tile_row,
            "source_col": tile_col,
            "source_size": 16,
            "generated_grid": (
                int(terrain.array.shape[0]),
                int(terrain.array.shape[1]),
            ),
            "source_gsd_m": float(
                terrain.source_pixel_size_m
            ),
            "output_gsd_m": float(
                terrain.pixel_size_m
            ),
        },

        "slope_analysis": {
            "mean_slope_degrees": float(
                slope.mean_slope_degrees
            ),
            "max_slope_degrees": float(
                slope.max_slope_degrees
            ),
            "hazard_pixels": int(
                slope.hazard_mask.sum()
            ),
            "hazard_percent": float(
                slope.hazard_percent
            ),
        },

        "crater_analysis": {
            "candidate_pixels": int(
                crater.crater_count
            ),
            "candidate_percent": float(
                crater.crater_percent
            ),
            "regions": [
                {
                    "id": int(
                        region.region_id
                    ),
                    "center_row": float(
                        region.center_row
                    ),
                    "center_col": float(
                        region.center_col
                    ),
                    "diameter_m": float(
                        region.diameter_m
                    ),
                    "area_m2": float(
                        region.area_m2
                    ),
                    "depth_m": float(
                        region.depth_m
                    ),
                    "confidence": float(
                        region.confidence
                    ),
                }
                for region
                in crater_regions
            ],
        },

        "hazard_fusion": {
            "method": (
                "Weighted terrain hazard fusion"
            ),
            "weights": {
                "slope": 0.50,
                "crater": 0.30,
                "roughness": 0.20,
            },
            "minimum": float(
                hazard_score.min()
            ),
            "maximum": float(
                hazard_score.max()
            ),
            "mean": float(
                hazard_score.mean()
            ),
        },

        "surface_distribution": {
            "safe_pixels": safe_pixels,
            "caution_pixels": caution_pixels,
            "hazard_pixels": hazard_pixels,
            "safe_percent": safe_percent,
            "caution_percent": caution_percent,
            "hazard_percent": hazard_percent,
        },

        "landing_analysis": {
            "decision": decision,
            "suitability": suitability_label,
            "window_size": 10,
            "selected_zone": best_zone,
        },

        "terrain_statistics": {
            "elevation_min": float(
                terrain.array.min()
            ),
            "elevation_max": float(
                terrain.array.max()
            ),
        },

        "note": (
            "Crater detections represent "
            "crater-like terrain candidates "
            "from the DEM and are not "
            "scientifically confirmed lunar "
            "craters."
        ),
    }