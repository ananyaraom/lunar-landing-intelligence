from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from rasterio.transform import Affine

from .io import RasterLayer
from .sr_input_preparation import SRPatch


@dataclass(frozen=True)
class SRPrediction:
    """A 1 m prediction corresponding to one 5 m source patch."""

    array: np.ndarray
    row: int
    col: int
    valid_height: int
    valid_width: int


def reconstruct_1m_raster(
    predictions: list[SRPrediction],
    source_raster: RasterLayer,
    scale_factor: int = 5,
) -> RasterLayer:
    """
    Reconstruct a complete 1 m RasterLayer from overlapping/non-overlapping
    5 m source-patch predictions.

    Each source pixel represents 5 m, while each SR prediction pixel
    represents 1 m.

    No interpolation is performed here.
    """

    if scale_factor != 5:
        raise ValueError("SIH260008 Phase 3 requires a 5x scale factor.")

    if not predictions:
        raise ValueError("At least one SR prediction is required.")

    source_array = source_raster.array

    if source_array.ndim != 2:
        raise ValueError("Source raster must contain a 2D single-band array.")

    source_height, source_width = source_array.shape

    output_height = source_height * scale_factor
    output_width = source_width * scale_factor

    output_sum = np.zeros(
        (output_height, output_width),
        dtype=np.float64,
    )

    output_weights = np.zeros(
        (output_height, output_width),
        dtype=np.float64,
    )

    for prediction in predictions:
        prediction_array = np.asarray(
            prediction.array,
            dtype=np.float32,
        )

        if prediction_array.ndim == 3:
            if prediction_array.shape[0] != 1:
                raise ValueError(
                    "Prediction must contain exactly one output band."
                )
            prediction_array = prediction_array[0]

        if prediction_array.ndim != 2:
            raise ValueError(
                "Each SR prediction must be a 2D single-band array."
            )

        expected_height = prediction.valid_height * scale_factor
        expected_width = prediction.valid_width * scale_factor

        if (
            prediction_array.shape[0] < expected_height
            or prediction_array.shape[1] < expected_width
        ):
            raise ValueError(
                "SR prediction is smaller than the required output region."
            )

        row_start = prediction.row * scale_factor
        col_start = prediction.col * scale_factor

        row_end = row_start + expected_height
        col_end = col_start + expected_width

        if row_end > output_height or col_end > output_width:
            raise ValueError(
                "SR prediction falls outside the source raster extent."
            )

        valid_prediction = prediction_array[
            :expected_height,
            :expected_width,
        ]

        finite_mask = np.isfinite(valid_prediction)

        output_sum[
            row_start:row_end,
            col_start:col_end,
        ][finite_mask] += valid_prediction[finite_mask]

        output_weights[
            row_start:row_end,
            col_start:col_end,
        ][finite_mask] += 1.0

    valid_output = output_weights > 0

    if not np.any(valid_output):
        raise ValueError("No finite SR predictions were reconstructed.")

    output = np.full(
        (output_height, output_width),
        np.nan,
        dtype=np.float32,
    )

    output[valid_output] = (
        output_sum[valid_output] / output_weights[valid_output]
    ).astype(np.float32)

    # Preserve the source CRS and geographic extent.
    source_transform = source_raster.transform

    if not isinstance(source_transform, Affine):
        raise ValueError("Source raster must have an Affine transform.")

    output_transform = Affine(
        source_transform.a / scale_factor,
        source_transform.b,
        source_transform.c,
        source_transform.d,
        source_transform.e / scale_factor,
        source_transform.f,
    )

    profile = source_raster.profile.copy()
    profile.update(
        width=output_width,
        height=output_height,
        count=1,
        dtype="float32",
        transform=output_transform,
    )

    nodata_mask = ~valid_output

    return RasterLayer(
        array=output,
        profile=profile,
        nodata_mask=nodata_mask,
        crs=source_raster.crs,
        transform=output_transform,
        pixel_size_m=(1.0, 1.0),
        band_count=1,
        description="Phase 3 1 m SR prediction",
    )