from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import rasterio

from .lroc import read_lroc_window


@dataclass(frozen=True)
class LROCFootprint:
    """Approximate geographic footprint of an LROC NAC image."""

    upper_left_lat: float
    upper_left_lon: float

    upper_right_lat: float
    upper_right_lon: float

    lower_right_lat: float
    lower_right_lon: float

    lower_left_lat: float
    lower_left_lon: float


@dataclass(frozen=True)
class PairedPatch:
    """One approximate TMC/LROC training pair."""

    tmc_array: np.ndarray
    lroc_array: np.ndarray

    tmc_row: int
    tmc_col: int

    lroc_row: int
    lroc_col: int

    tmc_pixel_size_m: float
    lroc_pixel_size_m: float


LROC_RESOLUTION_M = 0.7818222247121416


def geographic_to_lroc_pixel(
    latitude: float,
    longitude: float,
    footprint: LROCFootprint,
    *,
    lines: int,
    samples: int,
) -> tuple[int, int]:
    """
    Approximate geographic coordinate -> LROC row/column.

    Uses inverse bilinear interpolation over the four published
    LROC footprint corners.

    This is approximate registration and is NOT a replacement
    for full LROC/SPICE geometric correction.
    """

    ul = np.array(
        [
            footprint.upper_left_lon,
            footprint.upper_left_lat,
        ],
        dtype=np.float64,
    )

    ur = np.array(
        [
            footprint.upper_right_lon,
            footprint.upper_right_lat,
        ],
        dtype=np.float64,
    )

    lr = np.array(
        [
            footprint.lower_right_lon,
            footprint.lower_right_lat,
        ],
        dtype=np.float64,
    )

    ll = np.array(
        [
            footprint.lower_left_lon,
            footprint.lower_left_lat,
        ],
        dtype=np.float64,
    )

    target = np.array(
        [longitude, latitude],
        dtype=np.float64,
    )

    # Normalized image coordinates:
    #
    # u = 0 -> left
    # u = 1 -> right
    #
    # v = 0 -> top
    # v = 1 -> bottom

    u = 0.5
    v = 0.5

    for _ in range(30):

        point = (
            (1.0 - u) * (1.0 - v) * ul
            + u * (1.0 - v) * ur
            + u * v * lr
            + (1.0 - u) * v * ll
        )

        error = target - point

        if np.linalg.norm(error) < 1e-10:
            break

        du = (
            (1.0 - v) * (ur - ul)
            + v * (lr - ll)
        )

        dv = (
            (1.0 - u) * (ll - ul)
            + u * (lr - ur)
        )

        jacobian = np.column_stack((du, dv))

        try:
            delta = np.linalg.solve(
                jacobian,
                error,
            )
        except np.linalg.LinAlgError as exc:
            raise ValueError(
                "LROC footprint is degenerate."
            ) from exc

        u += float(delta[0])
        v += float(delta[1])

        u = float(np.clip(u, 0.0, 1.0))
        v = float(np.clip(v, 0.0, 1.0))

    row = int(round(v * (lines - 1)))
    col = int(round(u * (samples - 1)))

    return row, col


def extract_tmc_patch(
    path: str,
    *,
    row: int,
    col: int,
    size: int = 16,
) -> np.ndarray:
    """Read a square TMC patch centered on a pixel."""

    if size <= 0:
        raise ValueError("size must be positive.")

    half = size // 2

    with rasterio.open(path) as src:

        if src.count != 1:
            raise ValueError(
                "TMC raster must be single-band."
            )

        if row - half < 0 or col - half < 0:
            raise ValueError(
                "TMC patch would extend outside raster."
            )

        if row + half > src.height:
            raise ValueError(
                "TMC patch would extend outside raster."
            )

        if col + half > src.width:
            raise ValueError(
                "TMC patch would extend outside raster."
            )

        array = src.read(
            1,
            window=(
                (row - half, row - half + size),
                (col - half, col - half + size),
            ),
        ).astype(np.float32)

    return array


def create_paired_patch(
    tmc_path: str,
    lroc_path: str,
    *,
    latitude: float,
    longitude: float,
    footprint: LROCFootprint,
    tmc_row: int,
    tmc_col: int,
    lroc_lines: int = 52224,
    lroc_samples: int = 5064,
    tmc_patch_size: int = 16,
) -> PairedPatch:
    """
    Create an approximate TMC/LROC pair around the same
    geographic lunar location.
    """

    lroc_row, lroc_col = geographic_to_lroc_pixel(
        latitude,
        longitude,
        footprint,
        lines=lroc_lines,
        samples=lroc_samples,
    )

    tmc_array = extract_tmc_patch(
        tmc_path,
        row=tmc_row,
        col=tmc_col,
        size=tmc_patch_size,
    )

    lroc_size = int(
        round(
            tmc_patch_size
            * 5.0
            / LROC_RESOLUTION_M
        )
    )

    half = lroc_size // 2

    lroc_patch = read_lroc_window(
        lroc_path,
        row=lroc_row - half,
        col=lroc_col - half,
        height=lroc_size,
        width=lroc_size,
    )

    if np.any(lroc_patch.nodata_mask):
        raise ValueError(
            "LROC training patch contains nodata pixels."
        )

    return PairedPatch(
        tmc_array=tmc_array,
        lroc_array=lroc_patch.array,
        tmc_row=tmc_row,
        tmc_col=tmc_col,
        lroc_row=lroc_row,
        lroc_col=lroc_col,
        tmc_pixel_size_m=5.0,
        lroc_pixel_size_m=LROC_RESOLUTION_M,
    )