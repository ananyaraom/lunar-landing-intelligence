from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .io import RasterLayer
from .preprocessing import preprocess_tmc_layer


@dataclass(frozen=True)
class SRPatch:
    """A deterministic 5 m input patch for the SR model."""

    array: np.ndarray
    row: int
    col: int
    valid_height: int
    valid_width: int
    nodata_mask: np.ndarray


def prepare_sr_input(
    raster: RasterLayer,
    patch_size: int = 16,
) -> list[SRPatch]:
    """
    Validate a 5 m TMC RasterLayer and split it into deterministic
    fixed-size patches.

    Edge patches are padded to the requested patch size so that the
    complete source raster can be processed.

    This function does NOT perform upsampling, interpolation,
    resizing, or super-resolution.
    """

    processed = preprocess_tmc_layer(raster)

    if patch_size <= 0:
        raise ValueError("patch_size must be positive.")

    array = processed.array

    if array.ndim != 2:
        raise ValueError("TMC raster array must be two-dimensional.")

    height, width = array.shape
    patches: list[SRPatch] = []

    for row in range(0, height, patch_size):
        for col in range(0, width, patch_size):
            row_end = min(row + patch_size, height)
            col_end = min(col + patch_size, width)

            valid_height = row_end - row
            valid_width = col_end - col

            patch = array[row:row_end, col:col_end]
            mask = processed.nodata_mask[row:row_end, col:col_end]

            pad_bottom = patch_size - valid_height
            pad_right = patch_size - valid_width

            if pad_bottom or pad_right:
                patch = np.pad(
                    patch,
                    ((0, pad_bottom), (0, pad_right)),
                    mode="edge",
                )

                mask = np.pad(
                    mask,
                    ((0, pad_bottom), (0, pad_right)),
                    mode="constant",
                    constant_values=True,
                )

            patches.append(
                SRPatch(
                    array=patch.copy(),
                    row=row,
                    col=col,
                    valid_height=valid_height,
                    valid_width=valid_width,
                    nodata_mask=mask.copy(),
                )
            )

    if not patches:
        raise ValueError(
            "Raster does not contain any pixels for SR processing."
        )

    return patches