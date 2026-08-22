import numpy as np
import pytest
from rasterio.transform import Affine

from backend.geospatial.io import RasterLayer
from backend.geospatial.preprocessing import (
    validate_tmc_layer,
    preprocess_tmc_layer,
)


def make_valid_raster() -> RasterLayer:
    array = np.array(
        [
            [100.0, 101.0],
            [102.0, 103.0],
        ],
        dtype=np.float32,
    )

    nodata_mask = np.array(
        [
            [False, False],
            [False, False],
        ],
        dtype=bool,
    )

    transform = Affine(
        5.0,
        0.0,
        0.0,
        0.0,
        -5.0,
        10.0,
    )

    profile = {
        "driver": "GTiff",
        "dtype": "float32",
        "width": 2,
        "height": 2,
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
        description="Valid 5 m TMC test raster",
    )


def test_validate_valid_tmc_layer():
    raster = make_valid_raster()

    validate_tmc_layer(raster)


def test_rejects_multiband_raster():
    raster = make_valid_raster()
    raster.band_count = 2

    with pytest.raises(ValueError, match="single-band"):
        validate_tmc_layer(raster)


def test_rejects_missing_crs():
    raster = make_valid_raster()
    raster.crs = None

    with pytest.raises(ValueError, match="CRS"):
        validate_tmc_layer(raster)


def test_rejects_invalid_transform():
    raster = make_valid_raster()
    raster.transform = None

    with pytest.raises(ValueError, match="affine transform"):
        validate_tmc_layer(raster)


def test_rejects_wrong_pixel_size():
    raster = make_valid_raster()
    raster.pixel_size_m = (10.0, 10.0)

    with pytest.raises(ValueError, match="5 m"):
        validate_tmc_layer(raster)


def test_rejects_non_numeric_data():
    raster = make_valid_raster()
    raster.array = np.array(
        [
            ["a", "b"],
            ["c", "d"],
        ],
        dtype=object,
    )

    with pytest.raises(ValueError, match="numeric"):
        validate_tmc_layer(raster)


def test_rejects_missing_nodata_mask():
    raster = make_valid_raster()
    raster.nodata_mask = None

    with pytest.raises(ValueError, match="nodata mask"):
        validate_tmc_layer(raster)


def test_rejects_wrong_nodata_mask_shape():
    raster = make_valid_raster()
    raster.nodata_mask = np.zeros((3, 3), dtype=bool)

    with pytest.raises(ValueError, match="same shape"):
        validate_tmc_layer(raster)


def test_rejects_all_nodata():
    raster = make_valid_raster()
    raster.nodata_mask = np.ones((2, 2), dtype=bool)

    with pytest.raises(ValueError, match="no valid pixels"):
        validate_tmc_layer(raster)


def test_rejects_non_finite_valid_pixels():
    raster = make_valid_raster()
    raster.array[0, 0] = np.nan

    with pytest.raises(ValueError, match="finite"):
        validate_tmc_layer(raster)


def test_nodata_pixels_are_allowed():
    raster = make_valid_raster()

    raster.nodata_mask[0, 0] = True
    raster.array[0, 0] = np.nan

    validate_tmc_layer(raster)


def test_preprocess_preserves_5m_data_and_metadata():
    raster = make_valid_raster()

    result = preprocess_tmc_layer(raster)

    assert np.array_equal(result.array, raster.array)
    assert np.array_equal(result.nodata_mask, raster.nodata_mask)

    assert result.crs == raster.crs
    assert result.transform == raster.transform
    assert result.pixel_size_m == raster.pixel_size_m
    assert result.band_count == raster.band_count
    assert result.profile == raster.profile
    assert result.description == raster.description


def test_preprocess_does_not_change_resolution():
    raster = make_valid_raster()

    result = preprocess_tmc_layer(raster)

    assert result.pixel_size_m == (5.0, 5.0)
    assert result.array.shape == raster.array.shape