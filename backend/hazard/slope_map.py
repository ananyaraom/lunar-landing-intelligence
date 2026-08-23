from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import rasterio

from backend.hazard.slope_analysis import analyze_slope
from backend.terrain.resolution import create_1m_grid


DEM_PATH = Path("data/raw/synthetic_5m_dem.tif")
OUTPUT_DIR = Path("outputs/hazard")

TILE_ROW = 176
TILE_COL = 112
TILE_SIZE = 16


def load_dem_tile() -> np.ndarray:
    with rasterio.open(DEM_PATH) as src:
        dem = src.read(1)

    return dem[
        TILE_ROW:TILE_ROW + TILE_SIZE,
        TILE_COL:TILE_COL + TILE_SIZE,
    ]


def save_slope_map(
    slope: np.ndarray,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    plt.figure(figsize=(8, 7))

    image = plt.imshow(
        slope,
        origin="upper",
    )

    plt.colorbar(
        image,
        label="Slope (degrees)",
    )

    plt.title(
        "Lunar Terrain Slope Map"
    )

    plt.xlabel("1 m grid column")
    plt.ylabel("1 m grid row")

    plt.tight_layout()
    plt.savefig(
        output_path,
        dpi=150,
    )

    plt.close()


def save_slope_hazard_map(
    slope: np.ndarray,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    hazard = slope >= 10.0

    plt.figure(figsize=(8, 7))

    image = plt.imshow(
        hazard,
        origin="upper",
    )

    plt.colorbar(
        image,
        label="Slope Hazard",
    )

    plt.title(
        "Slope Hazard Map (≥10°)"
    )

    plt.xlabel("1 m grid column")
    plt.ylabel("1 m grid row")

    plt.tight_layout()
    plt.savefig(
        output_path,
        dpi=150,
    )

    plt.close()


def main() -> None:

    print("Loading DEM...")

    tile = load_dem_tile()

    print(
        "5m TILE:",
        tile.shape,
    )

    terrain = create_1m_grid(
        tile
    )

    print(
        "1m TERRAIN:",
        terrain.array.shape,
    )

    result = analyze_slope(
        terrain.array,
        pixel_size_m=terrain.pixel_size_m,
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    slope_path = (
        OUTPUT_DIR /
        "slope_map.png"
    )

    hazard_path = (
        OUTPUT_DIR /
        "slope_hazard_map.png"
    )

    save_slope_map(
        result.slope_degrees,
        slope_path,
    )

    save_slope_hazard_map(
        result.slope_degrees,
        hazard_path,
    )

    print()
    print("=" * 55)
    print("SLOPE ANALYSIS")
    print("=" * 55)

    print(
        f"MEAN SLOPE:     "
        f"{result.mean_slope_degrees:.3f}°"
    )

    print(
        f"MAX SLOPE:      "
        f"{result.max_slope_degrees:.3f}°"
    )

    print(
        f"HAZARD ≥10°:    "
        f"{int(result.hazard_mask.sum())}"
    )

    print(
        f"CAUTION 5–10°:  "
        f"{int(result.caution_mask.sum())}"
    )

    print(
        f"SAFE <5°:       "
        f"{int(result.safe_mask.sum())}"
    )

    print(
        f"HAZARD:         "
        f"{result.hazard_percent:.2f}%"
    )

    print("=" * 55)

    print()
    print("GENERATED:")
    print(
        f"  {slope_path}"
    )
    print(
        f"  {hazard_path}"
    )


if __name__ == "__main__":
    main()
    