from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class TerrainGrid:
    """
    High-resolution terrain representation.

    The grid stores a spatially reconstructed terrain/relief
    representation. It does not claim absolute vertical accuracy
    unless the source data provides calibrated elevation.
    """

    array: np.ndarray
    pixel_size_m: float
    source_pixel_size_m: float
    scale_factor: int
    width_m: float
    height_m: float


def validate_5m_tile(
    array: np.ndarray,
    *,
    pixel_size_m: float = 5.0,
) -> None:
    if array.ndim != 2:
        raise ValueError("Terrain input must be a 2D array.")

    if array.shape[0] < 2 or array.shape[1] < 2:
        raise ValueError("Terrain input must be at least 2x2.")

    if not np.all(np.isfinite(array)):
        raise ValueError("Terrain input contains non-finite values.")

    if pixel_size_m <= 0:
        raise ValueError("Pixel size must be positive.")


def create_1m_grid(
    array: np.ndarray,
    *,
    source_pixel_size_m: float = 5.0,
) -> TerrainGrid:
    """
    Convert a 5 m spatial grid into a 1 m spatial grid.

    This function performs spatial interpolation only.

    It does NOT claim that the input/output values have
    1 m vertical accuracy.

    A 5x enlargement is required because:

        5 m / 1 m = 5

    Therefore:

        H x W -> (5H) x (5W)
    """

    validate_5m_tile(
        array,
        pixel_size_m=source_pixel_size_m,
    )

    target_pixel_size_m = 1.0

    scale_factor = int(
        round(source_pixel_size_m / target_pixel_size_m)
    )

    if scale_factor != 5:
        raise ValueError(
            "This SIH terrain pipeline expects a 5 m input "
            "and a 1 m output."
        )

    height, width = array.shape

    target_height = height * scale_factor
    target_width = width * scale_factor

    # Coordinate grids in source-pixel space.
    y = np.linspace(
        0,
        height - 1,
        target_height,
    )

    x = np.linspace(
        0,
        width - 1,
        target_width,
    )

    # Interpolate rows first.
    row_interpolated = np.empty(
        (target_height, width),
        dtype=np.float32,
    )

    source_rows = np.arange(height)

    for col in range(width):
        row_interpolated[:, col] = np.interp(
            y,
            source_rows,
            array[:, col],
        )

    # Interpolate columns.
    result = np.empty(
        (target_height, target_width),
        dtype=np.float32,
    )

    source_cols = np.arange(width)

    for row in range(target_height):
        result[row, :] = np.interp(
            x,
            source_cols,
            row_interpolated[row, :],
        )

    return TerrainGrid(
        array=result,
        pixel_size_m=target_pixel_size_m,
        source_pixel_size_m=source_pixel_size_m,
        scale_factor=scale_factor,
        width_m=width * source_pixel_size_m,
        height_m=height * source_pixel_size_m,
    )


if __name__ == "__main__":
    # Demonstration with an 80 m x 80 m TMC tile.
    demo = np.random.default_rng(42).normal(
        0,
        1,
        size=(16, 16),
    ).astype(np.float32)

    terrain = create_1m_grid(demo)

    print("5m INPUT:", demo.shape)
    print("1m OUTPUT:", terrain.array.shape)
    print("PIXEL SIZE:", terrain.pixel_size_m, "m")
    print("PHYSICAL SIZE:")
    print(
        f"{terrain.width_m:.1f}m x "
        f"{terrain.height_m:.1f}m"
    )