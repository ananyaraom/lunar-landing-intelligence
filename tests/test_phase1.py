"""Smoke tests for Phase 1 — data ingestion + visualization.

These are intentionally minimal: they verify that the synthetic tile
generator, the I/O round-trip, and the tiler all work end-to-end on
small inputs. They do NOT validate scientific correctness — that comes
in later phases.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.geospatial.io import load_raster  # noqa: E402
from backend.geospatial.synth_tile import generate_synthetic_tile  # noqa: E402
from backend.geospatial.tiling import list_tiles, tile_layer  # noqa: E402


@pytest.fixture()
def small_tile(tmp_path: Path) -> tuple[Path, Path]:
    intensity, dem, _ = generate_synthetic_tile(
        tmp_path / "tiny.tif",
        width_m=200.0,
        height_m=200.0,
        input_resolution_m=5.0,
        n_craters=3,
        boulder_density=0.01,
        shadow_fraction=0.05,
        seed=7,
    )
    return intensity, dem


def test_synthetic_tile_shape(small_tile: tuple[Path, Path]) -> None:
    intensity_path, _ = small_tile

    layer = load_raster(intensity_path, normalize=False)

    assert layer.shape == (40, 40)
    assert layer.array.dtype == np.float32
    assert layer.nodata_mask.sum() == 0  # no nodata in synthetic tile


def test_synthetic_tile_metadata_sidecar(
    small_tile: tuple[Path, Path],
) -> None:
    intensity_path, _ = small_tile

    sidecar = intensity_path.with_suffix(".json")
    assert sidecar.exists()

    import json

    meta = json.loads(sidecar.read_text())

    assert meta["is_synthetic"] is True
    assert meta["n_craters"] == 3
    assert len(meta["craters"]) == 3


def test_synthetic_tile_dem_written(
    small_tile: tuple[Path, Path],
) -> None:
    _, dem_path = small_tile

    assert dem_path.exists()

    layer = load_raster(
        dem_path,
        normalize=False,
        as_elevation=True,
    )

    valid = layer.array[~layer.nodata_mask]

    assert valid.size > 0

    # The DEM should have both positive and negative values
    # because the synthetic craters go down.
    assert valid.max() > 0
    assert valid.min() < 0


def test_tiling_round_trip(
    small_tile: tuple[Path, Path],
    tmp_path: Path,
) -> None:
    intensity_path, _ = small_tile

    layer = load_raster(
        intensity_path,
        normalize=False,
    )

    tile_dir = tmp_path / "tiles"

    paths = tile_layer(
        layer,
        tile_dir,
        tile_h=20,
        tile_w=20,
        overlap=4,
    )

    assert len(paths) > 1

    # First and last tiles should be loadable.
    for p in paths[:2] + paths[-2:]:
        t = load_raster(
            p,
            normalize=False,
        )

        assert t.array.shape == (20, 20)

    # list_tiles should see them all.
    assert len(list_tiles(tile_dir)) == len(paths)