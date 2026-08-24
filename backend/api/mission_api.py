from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend.terrain.tiling import tile_dem
from backend.hazard.tile_analysis import analyze_tiles
from backend.hazard.global_analysis import analyze_global_terrain


# =========================================================
# APPLICATION
# =========================================================

app = FastAPI(
    title="Lunar Landing Intelligence API",
    description=(
        "AI-assisted lunar terrain reconstruction, "
        "hazard analysis and landing-site selection."
    ),
    version="3.0.0",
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
        "version": "3.0.0",
        "pipeline": [
            "GeoTIFF DEM Upload",
            "Full DEM Validation",
            "5m to 1m Terrain Reconstruction",
            "Full DEM Tiling",
            "Slope Analysis",
            "Crater-like Terrain Detection",
            "Roughness Analysis",
            "Weighted Hazard Fusion",
            "Global Hazard Map",
            "Global Landing-site Selection",
            "Landing Decision",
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
        "global_analysis": True,
    }


# =========================================================
# DEM LOADING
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
                    if src.nodata is not None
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
# MAIN ANALYSIS
# =========================================================

@app.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
):
    """
    Analyze the complete DEM uploaded by the user.

    The complete DEM is tiled and every tile is analyzed.
    The results are then assembled into a global hazard map
    and used to select a landing region.
    """

    # -----------------------------------------------------
    # Validate filename
    # -----------------------------------------------------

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
    # Save upload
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
                f"Could not save uploaded file: {exc}"
            ),
        ) from exc

    # -----------------------------------------------------
    # Load complete DEM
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
    # Validate source pixel size
    # -----------------------------------------------------

    source_pixel_x = (
        metadata["pixel_size_x"]
    )

    source_pixel_y = (
        metadata["pixel_size_y"]
    )

    if not np.isclose(
        source_pixel_x,
        source_pixel_y,
        atol=1e-6,
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "DEM pixels must have equal "
                "X and Y resolution."
            ),
        )

    source_pixel_size = (
        source_pixel_x
    )

    # -----------------------------------------------------
    # Current prototype assumes 5m source DEM
    # -----------------------------------------------------

    if not np.isclose(
        source_pixel_size,
        5.0,
        atol=1e-6,
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "Current terrain reconstruction pipeline "
                "expects a 5 m source DEM."
            ),
        )

    # -----------------------------------------------------
    # Tile complete DEM
    # -----------------------------------------------------

    try:
        tiles = tile_dem(
            elevation,
            tile_size=16,
            pixel_size_m=source_pixel_size,
        )

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unable to tile DEM: {exc}"
            ),
        ) from exc

    # -----------------------------------------------------
    # Analyze EVERY tile
    # -----------------------------------------------------

    try:
        tile_results = analyze_tiles(
            tiles
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Terrain tile analysis failed: {exc}"
            ),
        ) from exc

    # -----------------------------------------------------
    # Global terrain analysis
    # -----------------------------------------------------

    try:
        global_result = (
            analyze_global_terrain(
                tile_results,
                source_height=elevation.shape[0],
                source_width=elevation.shape[1],
                scale_factor=5,
                landing_window_size=10,
            )
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Global terrain analysis failed: {exc}"
            ),
        ) from exc

    # -----------------------------------------------------
    # Best landing zone
    # -----------------------------------------------------

    best = (
        global_result.best_landing_zone
    )

    # -----------------------------------------------------
    # Landing center
    # -----------------------------------------------------

    center_row = (
        best.row
        + (best.size_pixels - 1) / 2.0
    )

    center_col = (
        best.col
        + (best.size_pixels - 1) / 2.0
    )

    # -----------------------------------------------------
    # Source DEM coordinates
    #
    # Convert 1m-grid position back to source-pixel
    # coordinates.
    # -----------------------------------------------------

    source_center_row = (
        center_row / 5.0
    )

    source_center_col = (
        center_col / 5.0
    )

    # -----------------------------------------------------
    # Surface statistics
    # -----------------------------------------------------

    return {
        "status": "success",

        "system": {
            "name": "Lunar Landing Intelligence",
            "version": "3.0.0",
        },

        "input": {
            "filename": safe_name,
            "format": "GeoTIFF DEM",
            "width": metadata["width"],
            "height": metadata["height"],
            "crs": metadata["crs"],
            "pixel_size_x_m": source_pixel_x,
            "pixel_size_y_m": source_pixel_y,
        },

        "processing": {
            "tiles_generated": len(tiles),
            "tiles_analyzed": len(tile_results),
            "source_gsd_m": source_pixel_size,
            "output_gsd_m": 1.0,
            "global_grid": [
                int(
                    global_result.hazard_map.shape[0]
                ),
                int(
                    global_result.hazard_map.shape[1]
                ),
            ],
        },

        "global_hazard": {
            "mean": global_result.mean_hazard,
            "maximum": global_result.max_hazard,

            "safe_pixels": (
                global_result.safe_pixels
            ),

            "caution_pixels": (
                global_result.caution_pixels
            ),

            "hazard_pixels": (
                global_result.hazard_pixels
            ),

            "safe_percent": (
                global_result.safe_percent
            ),

            "caution_percent": (
                global_result.caution_percent
            ),

            "hazard_percent": (
                global_result.hazard_percent
            ),
        },

        "landing_analysis": {
            "decision": (
                "RECOMMENDED"
                if best.suitability == "SAFE"
                else (
                    "CONDITIONAL"
                    if best.suitability == "CAUTION"
                    else "NOT_RECOMMENDED"
                )
            ),

            "suitability": (
                best.suitability
            ),

            "landing_zone": {
                "row_1m_grid": int(
                    best.row
                ),

                "col_1m_grid": int(
                    best.col
                ),

                "center_row_1m_grid": float(
                    center_row
                ),

                "center_col_1m_grid": float(
                    center_col
                ),

                "source_row": float(
                    source_center_row
                ),

                "source_col": float(
                    source_center_col
                ),

                "size_m": float(
                    best.size_pixels
                ),

                "mean_hazard": float(
                    best.mean_hazard
                ),

                "max_hazard": float(
                    best.max_hazard
                ),
            },

            "reason": (
                "Selected region has the lowest "
                "evaluated terrain hazard across "
                "the complete uploaded DEM."
            ),
        },

        "terrain_statistics": {
            "elevation_min": float(
                elevation.min()
            ),

            "elevation_max": float(
                elevation.max()
            ),
        },

        "scientific_note": (
            "Crater detections represent "
            "crater-like terrain candidates "
            "derived from DEM morphology and "
            "are not scientifically confirmed "
            "lunar craters."
        ),
    }