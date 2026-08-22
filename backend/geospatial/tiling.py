"""Tiling utilities for large lunar rasters.

Large lunar tiles (a single 1 km x 1 km scene at 1 m grid spacing is
already 1000 x 1000 px; at 5 m it is 200 x 200) are split into smaller
patches for training and inference. Each patch preserves the georeferencing
so a tiled mosaic can be reconstructed later.

For Phase 1 we keep this minimal: a single rasterio-backed tiler with
configurable tile size and optional overlap. Reconstruction is handled
by simple averaging in the overlap region.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Tuple

import numpy as np
import rasterio
from rasterio.windows import Window

from .io import RasterLayer, load_raster, save_raster


def _sliding_windows(
    rows: int,
    cols: int,
    tile_h: int,
    tile_w: int,
    overlap: int,
) -> Iterable[Tuple[int, int, int, int]]:
    """Yield (row_off, col_off, height, width) windows covering the raster."""
    step_h = max(1, tile_h - overlap)
    step_w = max(1, tile_w - overlap)
    for r0 in range(0, max(1, rows - tile_h + 1), step_h):
        for c0 in range(0, max(1, cols - tile_w + 1), step_w):
            h = min(tile_h, rows - r0)
            w = min(tile_w, cols - c0)
            yield r0, c0, h, w


def tile_layer(
    layer: RasterLayer,
    out_dir: str | Path,
    *,
    tile_h: int = 256,
    tile_w: int = 256,
    overlap: int = 32,
    name_prefix: str = "tile",
) -> List[Path]:
    """Tile a RasterLayer into overlapping GeoTIFF patches.

    Each tile is written with its own transform so it can be loaded
    independently later. The function returns the list of paths.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    rows, cols = layer.shape
    paths: List[Path] = []
    base_profile = layer.profile.copy()
    base_profile.update(compress="deflate", dtype="float32", count=1, nodata=np.nan)

    for idx, (r0, c0, h, w) in enumerate(_sliding_windows(rows, cols, tile_h, tile_w, overlap)):
        window = Window(c0, r0, w, h)
        chunk = layer.array[r0 : r0 + h, c0 : c0 + w]
        nodata_chunk = layer.nodata_mask[r0 : r0 + h, c0 : c0 + w]

        # Per-tile transform = base transform shifted to the tile origin.
        tile_transform = layer.transform * rasterio.Affine.translation(c0, r0)

        profile = base_profile.copy()
        profile.update(width=w, height=h, transform=tile_transform)
        path = out / f"{name_prefix}_{idx:05d}_r{r0}_c{c0}.tif"

        with rasterio.open(path, "w", **profile) as dst:
            data = np.where(nodata_chunk, np.nan, chunk).astype(np.float32)
            dst.write(data, 1)
            dst.set_band_description(1, layer.description or "tile")
        paths.append(path)

    return paths


def list_tiles(tile_dir: str | Path) -> List[Path]:
    """Return all .tif files in a tile directory, sorted by name."""
    return sorted(Path(tile_dir).glob("*.tif"))


def load_tile(path: str | Path) -> RasterLayer:
    """Convenience loader for a single tile (delegates to io.load_raster)."""
    return load_raster(path, normalize=False, description="tile")
