from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.warp import (
    Resampling,
    calculate_default_transform,
    reproject,
)
from rasterio.windows import Window

from backend.geospatial.io import RasterLayer


@dataclass(frozen=True)
class TMCWindow:
    """A small window read from a real Chandrayaan-2 TMC-2 product."""

    array: np.ndarray
    row: int
    col: int
    transform: rasterio.Affine
    crs: str | None
    source_pixel_size: tuple[float, float]
    nodata_mask: np.ndarray


def read_tmc_window(
    path: str | Path,
    *,
    row: int = 0,
    col: int = 0,
    height: int = 256,
    width: int = 256,
) -> TMCWindow:
    """
    Read only a small window from the real TMC-2 GeoTIFF.

    The complete TMC product is several GB, so this function deliberately
    avoids loading the entire raster into memory.

    No interpolation, upsampling, or super-resolution is performed here.
    """

    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"TMC raster not found: {path}")

    if row < 0 or col < 0:
        raise ValueError("row and col must be non-negative.")

    if height <= 0 or width <= 0:
        raise ValueError("height and width must be positive.")

    with rasterio.open(path) as src:
        if src.count != 1:
            raise ValueError("TMC-2 product must be single-band.")

        if row >= src.height or col >= src.width:
            raise ValueError(
                "Requested window starts outside the raster."
            )

        actual_height = min(height, src.height - row)
        actual_width = min(width, src.width - col)

        window = Window(
            col_off=col,
            row_off=row,
            width=actual_width,
            height=actual_height,
        )

        array = src.read(1, window=window).astype(np.float32)

        nodata = src.nodata

        if nodata is None:
            nodata_mask = ~np.isfinite(array)
        else:
            nodata_mask = np.isclose(array, nodata)

        transform = src.window_transform(window)

        crs = (
            src.crs.to_string()
            if src.crs is not None
            else None
        )

        source_pixel_size = (
            abs(src.transform.a),
            abs(src.transform.e),
        )

    return TMCWindow(
        array=array,
        row=row,
        col=col,
        transform=transform,
        crs=crs,
        source_pixel_size=source_pixel_size,
        nodata_mask=nodata_mask,
    )


def tmc_window_to_raster_layer(
    window: TMCWindow,
) -> RasterLayer:
    """
    Convert a real TMC window into the project's RasterLayer.

    The source TMC product uses a lunar geographic CRS, so the native
    transform is expressed in degrees. This function preserves that
    original georeferencing and does not pretend the degree spacing
    is metres.
    """

    profile = {
        "driver": "GTiff",
        "dtype": "float32",
        "width": window.array.shape[1],
        "height": window.array.shape[0],
        "count": 1,
        "crs": window.crs,
        "transform": window.transform,
    }

    return RasterLayer(
        array=window.array,
        profile=profile,
        nodata_mask=window.nodata_mask,
        crs=window.crs,
        transform=window.transform,
        pixel_size_m=window.source_pixel_size,
        band_count=1,
        description="Real Chandrayaan-2 TMC-2 5 m ortho window",
    )


# Lunar metric CRS based on the Moon radius used by the ISRO
# TMC metadata: 1,737,400 metres.
#
# This is a local metric representation using a spherical Moon
# and Transverse Mercator projection.
MOON_TMC_CRS = CRS.from_string(
    "+proj=tmerc "
    "+lat_0=0 "
    "+lon_0=0 "
    "+k=1 "
    "+x_0=0 "
    "+y_0=0 "
    "+a=1737400 "
    "+b=1737400 "
    "+units=m "
    "+no_defs"
)


def reproject_tmc_window_to_5m(
    window: TMCWindow,
) -> RasterLayer:
    """
    Reproject a small TMC-2 window into a lunar metric CRS.

    The source product is an ISRO 5 m TMC-2 ortho product.

    This function changes the coordinate representation to metres
    and creates a 5 m × 5 m output grid.

    It is NOT the super-resolution step.
    """

    if window.crs is None:
        raise ValueError("TMC window must have a CRS.")

    source_crs = CRS.from_wkt(window.crs)

    # Calculate the geographic bounds of the source window.
    left, bottom, right, top = rasterio.transform.array_bounds(
        window.array.shape[0],
        window.array.shape[1],
        window.transform,
    )

    # Create a destination grid with 5 m × 5 m spacing.
    dst_transform, dst_width, dst_height = (
        calculate_default_transform(
            source_crs,
            MOON_TMC_CRS,
            window.array.shape[1],
            window.array.shape[0],
            left=left,
            bottom=bottom,
            right=right,
            top=top,
            resolution=(5.0, 5.0),
        )
    )

    destination = np.zeros(
        (dst_height, dst_width),
        dtype=np.float32,
    )

    # Reproject the small window only.
    reproject(
        source=window.array,
        destination=destination,
        src_transform=window.transform,
        src_crs=source_crs,
        dst_transform=dst_transform,
        dst_crs=MOON_TMC_CRS,
        resampling=Resampling.bilinear,
    )

    nodata_mask = ~np.isfinite(destination)

    destination = np.where(
        nodata_mask,
        np.nan,
        destination,
    )

    profile = {
        "driver": "GTiff",
        "dtype": "float32",
        "width": dst_width,
        "height": dst_height,
        "count": 1,
        "crs": MOON_TMC_CRS,
        "transform": dst_transform,
    }

    return RasterLayer(
        array=destination,
        profile=profile,
        nodata_mask=nodata_mask,
        crs=MOON_TMC_CRS.to_string(),
        transform=dst_transform,
        pixel_size_m=(5.0, 5.0),
        band_count=1,
        description="Real Chandrayaan-2 TMC-2 5 m metric window",
    )