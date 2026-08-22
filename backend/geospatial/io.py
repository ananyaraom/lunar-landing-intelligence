"""Geospatial raster I/O for lunar imagery.

This module wraps rasterio with a small, project-specific surface so the rest
of the pipeline does not need to know about CRS, transforms, or nodata
handling directly.

All inputs are assumed to be single-band raster products:
- Panchromatic TMC / TMC-2 imagery (5 m)
- LROC NAC imagery (0.5 - 1 m)
- LOLA / SLDEM DEMs (elevation in meters)

The loader returns a normalized float32 array plus the rasterio profile, so
downstream code can write back a GeoTIFF with the same georeferencing.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

import numpy as np
import rasterio
from rasterio.errors import RasterioIOError


@dataclass
class RasterLayer:
    """A loaded raster band plus its georeferencing metadata."""

    array: np.ndarray            # float32, normalized to [0, 1] for imagery
    profile: dict                # rasterio profile
    nodata_mask: np.ndarray      # True where pixel is invalid / nodata
    crs: Optional[str]
    transform: rasterio.Affine
    pixel_size_m: Tuple[float, float]  # (dx, dy) in meters if a projected CRS
    band_count: int
    description: str = ""

    @property
    def shape(self) -> Tuple[int, int]:
        return self.array.shape  # (rows, cols) = (height, width)

    @property
    def is_elevation(self) -> bool:
        return "elevation" in self.description.lower() or self.band_count > 1


def _pixel_size_meters(transform: rasterio.Affine) -> Tuple[float, float]:
    """Return (dx, dy) in meters. Falls back to absolute values for any CRS."""
    return abs(transform.a), abs(transform.e)


def load_raster(
    path: str | Path,
    *,
    normalize: bool = True,
    as_elevation: bool = False,
    description: str = "",
) -> RasterLayer:
    """Load a single-band raster.

    Parameters
    ----------
    path : path to a GeoTIFF (or any rasterio-readable format).
    normalize : for imagery, scale to [0, 1] using min/max of valid pixels.
    as_elevation : if True, treat values as elevation in meters and keep the
                   physical scale; nodata is set to NaN.
    description : free-text label used by downstream heuristics.

    Returns
    -------
    RasterLayer with the loaded data and metadata.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Raster not found: {p}")

    try:
        with rasterio.open(p) as src:
            if src.count < 1:
                raise ValueError(f"Raster has no bands: {p}")
            band = src.read(1).astype(np.float32)
            profile = src.profile.copy()
            nodata_value = src.nodata
            crs = src.crs.to_string() if src.crs is not None else None
            transform = src.transform
            band_count = src.count
    except RasterioIOError as e:
        raise RuntimeError(f"Failed to read raster {p}: {e}") from e

    # Build a nodata mask. The rasterio nodata attribute is the source of
    # truth; we also catch NaN/Inf which appear in some DEM products.
    if nodata_value is not None and not np.isnan(nodata_value):
        nodata_mask = np.isclose(band, nodata_value)
    else:
        nodata_mask = np.isnan(band) | np.isinf(band)

    if as_elevation:
        # Preserve physical units; invalid pixels become NaN.
        band = np.where(nodata_mask, np.nan, band)
    else:
        if normalize:
            valid = band[~nodata_mask]
            if valid.size == 0:
                raise ValueError(f"Raster has no valid pixels: {p}")
            lo, hi = float(valid.min()), float(valid.max())
            if hi > lo:
                band = (band - lo) / (hi - lo)
            else:
                band = np.zeros_like(band)
            band = np.clip(band, 0.0, 1.0)
        band = np.where(nodata_mask, np.nan, band)

    return RasterLayer(
        array=band,
        profile=profile,
        nodata_mask=nodata_mask,
        crs=crs,
        transform=transform,
        pixel_size_m=_pixel_size_meters(transform),
        band_count=band_count,
        description=description,
    )


def save_raster(layer: RasterLayer, path: str | Path) -> None:
    """Write a RasterLayer back to disk as a GeoTIFF, preserving metadata."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)

    profile = layer.profile.copy()
    profile.update(
        dtype="float32",
        count=1,
        nodata=np.nan,
        compress="deflate",
    )

    with rasterio.open(p, "w", **profile) as dst:
        dst.write(np.where(layer.nodata_mask, np.nan, layer.array).astype(np.float32), 1)


def elevation_stats(layer: RasterLayer) -> dict:
    """Convenience stats for an elevation layer (NaN-aware)."""
    a = layer.array
    valid = a[~np.isnan(a)]
    if valid.size == 0:
        return {"min": None, "max": None, "mean": None, "std": None, "count": 0}
    return {
        "min": float(valid.min()),
        "max": float(valid.max()),
        "mean": float(valid.mean()),
        "std": float(valid.std()),
        "count": int(valid.size),
    }
