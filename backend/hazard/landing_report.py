import numpy as np
from pathlib import Path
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


INPUT = Path("outputs/sr/ai_super_resolution.png")
OUTPUT_DIR = Path("outputs/hazard")
REPORT_FILE = OUTPUT_DIR / "landing_report.txt"


def main():
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not INPUT.exists():
        raise FileNotFoundError(
            f"Missing input: {INPUT}"
        )

    print("Loading AI terrain...")

    elevation = (
        np.asarray(
            Image.open(INPUT).convert("L"),
            dtype=np.float32,
        )
        / 255.0
    )

    terrain = analyze_terrain(elevation)

    zones = find_landing_zones(
        terrain.hazard_score,
        window_size=10,
    )

    best = select_best_landing_zone(
        terrain.hazard_score,
        window_size=10,
    )

    if best is None:
        print("NO SUITABLE LANDING ZONE FOUND")
        return

    center_row, center_col = landing_zone_center(
        best
    )

    latitude, longitude = landing_zone_coordinates(
        center_row,
        center_col,
    )

    report = f"""
LUNAR LANDING SITE ANALYSIS
============================

TERRAIN
-------
Raster size: {elevation.shape[0]} x {elevation.shape[1]}

LANDING ZONE SEARCH
-------------------
Window size: {best.size} x {best.size}
Candidate zones: {len(zones)}

BEST LANDING ZONE
-----------------
Top-left pixel: ({best.row}, {best.col})
Center pixel: ({center_row:.1f}, {center_col:.1f})

LUNAR COORDINATES
-----------------
Latitude:  {latitude:.8f} degrees
Longitude: {longitude:.8f} degrees

Mean hazard score: {best.mean_hazard:.6f}
Maximum hazard score: {best.max_hazard:.6f}

Suitability: {best.suitability}

TERRAIN STATISTICS
------------------
Slope minimum: {terrain.slope_degrees.min():.4f}
Slope maximum: {terrain.slope_degrees.max():.4f}

Roughness minimum: {terrain.roughness.min():.6f}
Roughness maximum: {terrain.roughness.max():.6f}

Hazard minimum: {terrain.hazard_score.min():.6f}
Hazard maximum: {terrain.hazard_score.max():.6f}

SAFE pixels: {(terrain.suitability == 0).sum()}
CAUTION pixels: {(terrain.suitability == 1).sum()}
HAZARD pixels: {(terrain.suitability == 2).sum()}

NOTE
----
The current terrain raster is an AI-derived normalized
terrain representation. Geographic coordinates are
approximated from the LROC footprint. This result is
not a flight-certified navigation solution.
""".strip()

    REPORT_FILE.write_text(
        report,
        encoding="utf-8",
    )

    print()
    print("=" * 60)
    print("BEST LANDING ZONE")
    print("=" * 60)

    print(
        f"PIXEL CENTER:   "
        f"({center_row:.1f}, {center_col:.1f})"
    )

    print(
        f"LATITUDE:       "
        f"{latitude:.8f}°"
    )

    print(
        f"LONGITUDE:      "
        f"{longitude:.8f}°"
    )

    print(
        f"MEAN HAZARD:    "
        f"{best.mean_hazard:.6f}"
    )

    print(
        f"MAX HAZARD:     "
        f"{best.max_hazard:.6f}"
    )

    print(
        f"SUITABILITY:    "
        f"{best.suitability}"
    )

    print(
        f"CANDIDATES:     "
        f"{len(zones)}"
    )

    print("=" * 60)
    print()

    print(
        f"REPORT: {REPORT_FILE}"
    )


if __name__ == "__main__":
    main()