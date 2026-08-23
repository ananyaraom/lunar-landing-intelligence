from pathlib import Path

import numpy as np
from fastapi import FastAPI
from PIL import Image

from backend.hazard.terrain_analysis import analyze_terrain
from backend.hazard.landing_zone import (
    find_landing_zones,
    select_best_landing_zone,
    landing_zone_center,
)
from backend.hazard.landing_coordinates import (
    landing_zone_coordinates,
)


app = FastAPI(
    title="Lunar Landing Intelligence API",
    description="AI-assisted lunar terrain and landing-site analysis",
    version="1.0.0",
)


TERRAIN_IMAGE = Path(
    "outputs/sr/ai_super_resolution.png"
)


@app.get("/")
def root():
    return {
        "system": "Lunar Landing Intelligence",
        "status": "online",
        "pipeline": [
            "AI Super Resolution",
            "Terrain Analysis",
            "Hazard Analysis",
            "Landing Zone Selection",
            "Lunar Coordinate Conversion",
        ],
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "terrain_available": TERRAIN_IMAGE.exists(),
    }


@app.get("/analyze")
def analyze():
    if not TERRAIN_IMAGE.exists():
        return {
            "status": "error",
            "message": (
                f"Terrain image not found: "
                f"{TERRAIN_IMAGE}"
            ),
        }

    # Load AI-generated terrain.
    elevation = (
        np.asarray(
            Image.open(TERRAIN_IMAGE).convert("L"),
            dtype=np.float32,
        )
        / 255.0
    )

    # Terrain analysis.
    terrain = analyze_terrain(elevation)

    # Search candidate landing zones.
    zones = find_landing_zones(
        terrain.hazard_score,
        window_size=10,
    )

    # Select best zone.
    best = select_best_landing_zone(
        terrain.hazard_score,
        window_size=10,
    )

    if best is None:
        return {
            "status": "no_landing_zone",
            "message": "No suitable landing zone found.",
        }

    # Landing-zone center.
    center_row, center_col = landing_zone_center(
        best
    )

    # Convert to lunar coordinates.
    latitude, longitude = landing_zone_coordinates(
        center_row,
        center_col,
    )

    total_pixels = terrain.suitability.size

    safe_pixels = int(
        (terrain.suitability == 0).sum()
    )

    caution_pixels = int(
        (terrain.suitability == 1).sum()
    )

    hazard_pixels = int(
        (terrain.suitability == 2).sum()
    )

    return {
        "status": "success",

        "terrain": {
            "height": int(elevation.shape[0]),
            "width": int(elevation.shape[1]),
        },

        "landing_analysis": {
            "candidate_zones": len(zones),
            "selected_zone": {
                "top_left_row": int(best.row),
                "top_left_col": int(best.col),
                "size": int(best.size),
                "center_row": float(center_row),
                "center_col": float(center_col),
                "suitability": best.suitability,
                "mean_hazard": float(
                    best.mean_hazard
                ),
                "max_hazard": float(
                    best.max_hazard
                ),
            },
        },

        "lunar_coordinates": {
            "latitude": float(latitude),
            "longitude": float(longitude),
        },

        "terrain_statistics": {
            "slope_min": float(
                terrain.slope_degrees.min()
            ),
            "slope_max": float(
                terrain.slope_degrees.max()
            ),
            "roughness_min": float(
                terrain.roughness.min()
            ),
            "roughness_max": float(
                terrain.roughness.max()
            ),
            "hazard_min": float(
                terrain.hazard_score.min()
            ),
            "hazard_max": float(
                terrain.hazard_score.max()
            ),
        },

        "surface_distribution": {
            "safe_pixels": safe_pixels,
            "caution_pixels": caution_pixels,
            "hazard_pixels": hazard_pixels,
            "safe_percent": (
                safe_pixels / total_pixels * 100
            ),
            "caution_percent": (
                caution_pixels / total_pixels * 100
            ),
            "hazard_percent": (
                hazard_pixels / total_pixels * 100
            ),
        },

        "recommendation": {
            "decision": "RECOMMENDED",
            "reason": (
                "Selected zone has the lowest "
                "landing hazard among evaluated "
                "candidate zones."
            ),
        },
    }