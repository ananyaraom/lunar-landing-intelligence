from __future__ import annotations

import csv
import glob
import random
from pathlib import Path

import numpy as np
import rasterio

from .paired_data import (
    LROCFootprint,
    create_paired_patch,
)


TMC_PATH = glob.glob(
    r"data/raw/real_tmc_20241216/**/*.tif",
    recursive=True,
)[0]

LROC_PATH = str(
    Path.home() / "Downloads" / "M1254227532LC.IMG"
)

OUTPUT_DIR = Path("data/paired/lroc_tmc")

FOOTPRINT = LROCFootprint(
    upper_left_lat=-2.21,
    upper_left_lon=3.13,
    upper_right_lat=-2.21,
    upper_right_lon=3.26,
    lower_right_lat=-3.60,
    lower_right_lon=3.33,
    lower_left_lat=-3.61,
    lower_left_lon=3.20,
)


def tmc_bounds(path: str):
    """Return geographic bounds of the real TMC raster."""

    with rasterio.open(path) as src:
        return src.bounds


def inside_lroc_footprint(
    latitude: float,
    longitude: float,
) -> bool:
    """Check whether a point lies inside the published LROC footprint."""

    lat_min = min(
        FOOTPRINT.upper_left_lat,
        FOOTPRINT.upper_right_lat,
        FOOTPRINT.lower_left_lat,
        FOOTPRINT.lower_right_lat,
    )

    lat_max = max(
        FOOTPRINT.upper_left_lat,
        FOOTPRINT.upper_right_lat,
        FOOTPRINT.lower_left_lat,
        FOOTPRINT.lower_right_lat,
    )

    lon_min = min(
        FOOTPRINT.upper_left_lon,
        FOOTPRINT.lower_left_lon,
    )

    lon_max = max(
        FOOTPRINT.upper_right_lon,
        FOOTPRINT.lower_right_lon,
    )

    return (
        lat_min <= latitude <= lat_max
        and lon_min <= longitude <= lon_max
    )


def geographic_to_tmc_pixel(
    latitude: float,
    longitude: float,
) -> tuple[int, int]:

    with rasterio.open(TMC_PATH) as src:
        row, col = src.index(
            longitude,
            latitude,
        )

        if (
            row < 0
            or col < 0
            or row >= src.height
            or col >= src.width
        ):
            raise ValueError(
                "Coordinate falls outside TMC raster."
            )

    return int(row), int(col)


def next_sample_id() -> int:
    """Continue numbering after existing pairs."""

    existing = list(
        OUTPUT_DIR.glob("tmc_*.npy")
    )

    ids = []

    for path in existing:
        try:
            ids.append(
                int(path.stem.split("_")[1])
            )
        except (IndexError, ValueError):
            pass

    return max(ids, default=0) + 1


def generate_pairs(
    target_pairs: int = 25,
    max_attempts: int = 500,
    seed: int = 42,
) -> None:

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    random.seed(seed)

    bounds = tmc_bounds(TMC_PATH)

    print("TMC BOUNDS:")
    print("LEFT :", bounds.left)
    print("RIGHT:", bounds.right)
    print("TOP  :", bounds.top)
    print("BOTTOM:", bounds.bottom)
    print()

    # Intersect TMC bounds with the published LROC footprint.
    lat_min = max(
        bounds.bottom,
        min(
            FOOTPRINT.upper_left_lat,
            FOOTPRINT.upper_right_lat,
            FOOTPRINT.lower_left_lat,
            FOOTPRINT.lower_right_lat,
        ),
    )

    lat_max = min(
        bounds.top,
        max(
            FOOTPRINT.upper_left_lat,
            FOOTPRINT.upper_right_lat,
            FOOTPRINT.lower_left_lat,
            FOOTPRINT.lower_right_lat,
        ),
    )

    lon_min = max(
        bounds.left,
        min(
            FOOTPRINT.upper_left_lon,
            FOOTPRINT.lower_left_lon,
        ),
    )

    lon_max = min(
        bounds.right,
        max(
            FOOTPRINT.upper_right_lon,
            FOOTPRINT.lower_right_lon,
        ),
    )

    print("INTERSECTION:")
    print("LAT:", lat_min, "to", lat_max)
    print("LON:", lon_min, "to", lon_max)
    print()

    if lat_min >= lat_max or lon_min >= lon_max:
        raise RuntimeError(
            "TMC and LROC footprints do not overlap."
        )

    sample_id = next_sample_id()
    records = []

    attempts = 0

    while (
        len(records) < target_pairs
        and attempts < max_attempts
    ):

        attempts += 1

        latitude = random.uniform(
            lat_min,
            lat_max,
        )

        longitude = random.uniform(
            lon_min,
            lon_max,
        )

        if not inside_lroc_footprint(
            latitude,
            longitude,
        ):
            continue

        try:
            tmc_row, tmc_col = geographic_to_tmc_pixel(
                latitude,
                longitude,
            )

            pair = create_paired_patch(
                TMC_PATH,
                LROC_PATH,
                latitude=latitude,
                longitude=longitude,
                footprint=FOOTPRINT,
                tmc_row=tmc_row,
                tmc_col=tmc_col,
            )

        except Exception as exc:
            print(
                f"SKIP {latitude:.6f}, "
                f"{longitude:.6f}: {exc}"
            )
            continue

        tmc_file = OUTPUT_DIR / (
            f"tmc_{sample_id:04d}.npy"
        )

        lroc_file = OUTPUT_DIR / (
            f"lroc_{sample_id:04d}.npy"
        )

        np.save(
            tmc_file,
            pair.tmc_array,
        )

        np.save(
            lroc_file,
            pair.lroc_array,
        )

        records.append(
            {
                "id": sample_id,
                "latitude": latitude,
                "longitude": longitude,
                "tmc_row": pair.tmc_row,
                "tmc_col": pair.tmc_col,
                "lroc_row": pair.lroc_row,
                "lroc_col": pair.lroc_col,
                "tmc_file": tmc_file.name,
                "lroc_file": lroc_file.name,
            }
        )

        print(
            f"SAVED {sample_id:04d}: "
            f"lat={latitude:.6f} "
            f"lon={longitude:.6f} "
            f"TMC=({pair.tmc_row},{pair.tmc_col}) "
            f"LROC=({pair.lroc_row},{pair.lroc_col})"
        )

        sample_id += 1

    manifest_path = (
        OUTPUT_DIR / "manifest.csv"
    )

    with open(
        manifest_path,
        "a",
        newline="",
        encoding="utf-8",
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[
                "id",
                "latitude",
                "longitude",
                "tmc_row",
                "tmc_col",
                "lroc_row",
                "lroc_col",
                "tmc_file",
                "lroc_file",
            ],
        )

        if manifest_path.stat().st_size == 0:
            writer.writeheader()

        writer.writerows(records)

    print()
    print("GENERATED THIS RUN:", len(records))
    print("ATTEMPTS:", attempts)
    print("MANIFEST:", manifest_path)


if __name__ == "__main__":
    generate_pairs()