"""Validation and conservative preprocessing for real 5 m TMC data."""

from __future__ import annotations

import numpy as np
from rasterio.transform import Affine

from .io import RasterLayer


def validate_tmc_layer(raster: RasterLayer) -> None:
    """Validate a real 5 m TMC RasterLayer."""

    # Must contain exactly one raster band.
    if raster.band_count != 1:
        raise ValueError("TMC raster must be single-band.")

    # Real TMC input must be georeferenced.
    if raster.crs is None:
        raise ValueError("TMC raster must have a CRS.")

    # Transform must be a valid rasterio affine transform.
    if not isinstance(raster.transform, Affine):
        raise ValueError("TMC raster must have a valid affine transform.")

    # Check actual pixel spacing.
    dx, dy = raster.pixel_size_m

    if not np.isfinite(dx) or not np.isfinite(dy):
        raise ValueError("TMC raster has invalid pixel size.")

    # SIH input is 5 m spatial-resolution TMC data.
    if not np.isclose(dx, 5.0, atol=0.5):
        raise ValueError(
            "TMC raster must have approximately 5 m pixel spacing."
        )

    if not np.isclose(dy, 5.0, atol=0.5):
        raise ValueError(
            "TMC raster must have approximately 5 m pixel spacing."
        )

    # Pixel values must be numeric.
    if not np.issubdtype(raster.array.dtype, np.number):
        raise ValueError("TMC raster data must be numeric.")

    # Existing RasterLayer must have a nodata mask.
    if raster.nodata_mask is None:
        raise ValueError("TMC raster must have a nodata mask.")

    # Mask must correspond exactly to the raster dimensions.
    if raster.nodata_mask.shape != raster.array.shape:
        raise ValueError(
            "Nodata mask must have the same shape as the raster."
        )

    # At least some pixels must contain usable data.
    if np.all(raster.nodata_mask):
        raise ValueError("TMC raster contains no valid pixels.")

    valid = raster.array[~raster.nodata_mask]

    if valid.size == 0:
        raise ValueError("TMC raster contains no valid pixels.")

    # Valid pixels must contain finite numeric values.
    if not np.all(np.isfinite(valid)):
        raise ValueError("Valid TMC pixels must contain finite values.")


def preprocess_tmc_layer(raster: RasterLayer) -> RasterLayer:
    """
    Validate and conservatively prepare a 5 m TMC RasterLayer.

    Phase 2 deliberately does not:
    - upscale
    - interpolate
    - resample
    - convert 5 m to 1 m
    - perform super-resolution
    - modify terrain measurements
    """

    validate_tmc_layer(raster)

    # Preserve the 5 m data and all spatial metadata.
    # Super-resolution belongs to Phase 3.
    return RasterLayer(
        array=raster.array.copy(),
        profile=raster.profile.copy(),
        nodata_mask=raster.nodata_mask.copy(),
        crs=raster.crs,
        transform=raster.transform,
        pixel_size_m=raster.pixel_size_m,
        band_count=raster.band_count,
        description=raster.description,
    )
