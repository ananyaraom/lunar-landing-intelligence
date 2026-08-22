from __future__ import annotations

import numpy as np
import torch
from rasterio.transform import from_origin

from backend.geospatial.io import RasterLayer
from backend.geospatial.patch_reconstruction_mosaic import (
    SRPrediction,
    reconstruct_1m_raster,
)
from backend.geospatial.sr_input_preparation import prepare_sr_input
from backend.models.super_resolution.sr_model import SRModel


def make_5m_raster(height: int = 32, width: int = 32) -> RasterLayer:
    """Create a small synthetic 5 m RasterLayer for software testing."""

    array = np.arange(
        height * width,
        dtype=np.float32,
    ).reshape(height, width)

    nodata_mask = np.zeros(
        (height, width),
        dtype=bool,
    )

    transform = from_origin(
        100.0,
        200.0,
        5.0,
        5.0,
    )

    profile = {
        "driver": "GTiff",
        "dtype": "float32",
        "width": width,
        "height": height,
        "count": 1,
        "crs": "EPSG:4326",
        "transform": transform,
    }

    return RasterLayer(
        array=array,
        profile=profile,
        nodata_mask=nodata_mask,
        crs="EPSG:4326",
        transform=transform,
        pixel_size_m=(5.0, 5.0),
        band_count=1,
        description="Phase 3 software test raster",
    )


def test_sr_model_has_correct_5x_output_shape() -> None:
    model = SRModel()

    x = torch.randn(
        1,
        1,
        16,
        16,
    )

    with torch.no_grad():
        y = model(x)

    assert y.shape == (1, 1, 80, 80)
    assert torch.isfinite(y).all()


def test_sr_input_preparation_preserves_5m_patch_geometry() -> None:
    raster = make_5m_raster()

    patches = prepare_sr_input(
        raster,
        patch_size=16,
    )

    assert len(patches) == 4

    for patch in patches:
        assert patch.array.shape == (16, 16)
        assert patch.nodata_mask.shape == (16, 16)
        assert patch.valid_height == 16
        assert patch.valid_width == 16


def test_reconstruction_produces_1m_raster() -> None:
    raster = make_5m_raster()

    prediction = np.ones(
        (80, 80),
        dtype=np.float32,
    )

    sr_prediction = SRPrediction(
        array=prediction,
        row=0,
        col=0,
        valid_height=16,
        valid_width=16,
    )

    output = reconstruct_1m_raster(
        [sr_prediction],
        raster,
        scale_factor=5,
    )

    assert output.array.shape == (160, 160)
    assert output.pixel_size_m == (1.0, 1.0)
    assert output.band_count == 1
    assert output.crs == raster.crs
    assert output.transform.a == 1.0
    assert output.transform.e == -1.0


def test_reconstruction_preserves_geographic_origin() -> None:
    raster = make_5m_raster()

    prediction = np.ones(
        (80, 80),
        dtype=np.float32,
    )

    sr_prediction = SRPrediction(
        array=prediction,
        row=0,
        col=0,
        valid_height=16,
        valid_width=16,
    )

    output = reconstruct_1m_raster(
        [sr_prediction],
        raster,
    )

    assert output.transform.c == raster.transform.c
    assert output.transform.f == raster.transform.f
    assert output.crs == raster.crs


def test_reconstruction_contains_finite_values_where_predicted() -> None:
    raster = make_5m_raster()

    prediction = np.full(
        (80, 80),
        42.0,
        dtype=np.float32,
    )

    sr_prediction = SRPrediction(
        array=prediction,
        row=0,
        col=0,
        valid_height=16,
        valid_width=16,
    )

    output = reconstruct_1m_raster(
        [sr_prediction],
        raster,
    )

    valid = ~output.nodata_mask

    assert np.any(valid)
    assert np.all(np.isfinite(output.array[valid]))