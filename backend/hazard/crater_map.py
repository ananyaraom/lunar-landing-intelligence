from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import rasterio

from backend.hazard.crater_analysis import detect_craters
from backend.hazard.crater_regions import extract_crater_regions
from backend.terrain.resolution import create_1m_grid


DEM_PATH = Path(
    "data/raw/synthetic_5m_dem.tif"
)

OUTPUT_DIR = Path(
    "outputs/hazard"
)

TILE_ROW = 176
TILE_COL = 112
TILE_SIZE = 16


def load_tile() -> np.ndarray:
    with rasterio.open(DEM_PATH) as src:
        dem = src.read(1)

    return dem[
        TILE_ROW:TILE_ROW + TILE_SIZE,
        TILE_COL:TILE_COL + TILE_SIZE,
    ]


def create_crater_map(
    elevation: np.ndarray,
    regions,
    output_path: Path,
) -> None:

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    plt.figure(
        figsize=(9, 8)
    )

    image = plt.imshow(
        elevation,
        origin="upper",
    )

    plt.colorbar(
        image,
        label="Elevation",
    )

    for region in regions:

        plt.scatter(
            region.center_col,
            region.center_row,
            marker="x",
            s=100,
            linewidths=2,
        )

        radius = (
            region.diameter_m / 2.0
        )

        circle = plt.Circle(
            (
                region.center_col,
                region.center_row,
            ),
            radius,
            fill=False,
            linewidth=2,
        )

        plt.gca().add_patch(
            circle
        )

        plt.text(
            region.center_col,
            region.center_row,
            f"  C{region.region_id}",
            fontsize=9,
        )

    plt.title(
        "Crater-Like Terrain Candidates"
    )

    plt.xlabel(
        "1 m grid column"
    )

    plt.ylabel(
        "1 m grid row"
    )

    plt.tight_layout()

    plt.savefig(
        output_path,
        dpi=150,
    )

    plt.close()


def create_crater_hazard_map(
    crater_hazard: np.ndarray,
    output_path: Path,
) -> None:

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    plt.figure(
        figsize=(9, 8)
    )

    image = plt.imshow(
        crater_hazard,
        origin="upper",
        vmin=0.0,
        vmax=1.0,
    )

    plt.colorbar(
        image,
        label="Crater Hazard",
    )

    plt.title(
        "Crater Depression Hazard"
    )

    plt.xlabel(
        "1 m grid column"
    )

    plt.ylabel(
        "1 m grid row"
    )

    plt.tight_layout()

    plt.savefig(
        output_path,
        dpi=150,
    )

    plt.close()


def main() -> None:

    print(
        "Loading DEM..."
    )

    tile = load_tile()

    terrain = create_1m_grid(
        tile
    )

    analysis = detect_craters(
        terrain.array,
        neighborhood_radius=5,
        minimum_depth_m=1.0,
    )

    regions = extract_crater_regions(
        analysis.crater_mask,
        analysis.depression_depth,
        pixel_size_m=terrain.pixel_size_m,
        min_area_pixels=8,
        max_area_pixels=2500,
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    candidate_map = (
        OUTPUT_DIR
        / "crater_map.png"
    )

    hazard_map = (
        OUTPUT_DIR
        / "crater_hazard_map.png"
    )

    create_crater_map(
        terrain.array,
        regions,
        candidate_map,
    )

    create_crater_hazard_map(
        analysis.crater_hazard,
        hazard_map,
    )

    print()
    print("=" * 55)
    print("CRATER-LIKE TERRAIN ANALYSIS")
    print("=" * 55)

    print(
        f"CANDIDATE PIXELS: "
        f"{analysis.crater_count}"
    )

    print(
        f"REGIONS: "
        f"{len(regions)}"
    )

    print()

    for i, region in enumerate(
        regions,
        start=1,
    ):

        print(
            f"CANDIDATE {i}"
        )

        print(
            f"  CENTER: "
            f"({region.center_row:.1f}, "
            f"{region.center_col:.1f})"
        )

        print(
            f"  DIAMETER: "
            f"{region.diameter_m:.2f} m"
        )

        print(
            f"  DEPTH: "
            f"{region.depth_m:.2f} m"
        )

        print(
            f"  CONFIDENCE: "
            f"{region.confidence:.2f}"
        )

    print()
    print("=" * 55)

    print(
        "GENERATED:"
    )

    print(
        f"  {candidate_map}"
    )

    print(
        f"  {hazard_map}"
    )


if __name__ == "__main__":
    main()