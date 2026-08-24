from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class TerrainTile:
    """
    A spatial tile extracted from a larger DEM.
    """

    array: np.ndarray

    row: int
    col: int

    height: int
    width: int

    pixel_size_m: float

    source_height: int
    source_width: int


def tile_dem(
    elevation: np.ndarray,
    *,
    tile_size: int = 16,
    pixel_size_m: float = 5.0,
    include_partial: bool = False,
) -> list[TerrainTile]:
    """
    Divide a DEM into deterministic square tiles.

    Parameters
    ----------
    elevation:
        2D elevation array.

    tile_size:
        Number of source DEM pixels per tile.

        With a 5 m DEM and tile_size=16:

            16 × 5 m = 80 m

        Therefore each tile represents an
        80 m × 80 m terrain region.

    pixel_size_m:
        Source DEM ground sampling distance.

    include_partial:
        If False, incomplete edge tiles are ignored.

        If True, edge tiles smaller than tile_size
        are also returned.

    Returns
    -------
    list[TerrainTile]
    """

    elevation = np.asarray(
        elevation,
        dtype=np.float32,
    )

    if elevation.ndim != 2:
        raise ValueError(
            "Elevation data must be a 2D array."
        )

    if elevation.size == 0:
        raise ValueError(
            "Elevation data cannot be empty."
        )

    if tile_size <= 0:
        raise ValueError(
            "tile_size must be positive."
        )

    if pixel_size_m <= 0:
        raise ValueError(
            "pixel_size_m must be positive."
        )

    source_height, source_width = (
        elevation.shape
    )

    tiles: list[TerrainTile] = []

    if include_partial:
        row_positions = range(
            0,
            source_height,
            tile_size,
        )

        col_positions = range(
            0,
            source_width,
            tile_size,
        )

    else:
        row_positions = range(
            0,
            source_height - tile_size + 1,
            tile_size,
        )

        col_positions = range(
            0,
            source_width - tile_size + 1,
            tile_size,
        )

    for row in row_positions:

        for col in col_positions:

            tile = elevation[
                row:row + tile_size,
                col:col + tile_size,
            ]

            height, width = tile.shape

            if (
                not include_partial
                and (
                    height != tile_size
                    or width != tile_size
                )
            ):
                continue

            tiles.append(
                TerrainTile(
                    array=tile.copy(),
                    row=row,
                    col=col,
                    height=height,
                    width=width,
                    pixel_size_m=float(
                        pixel_size_m
                    ),
                    source_height=source_height,
                    source_width=source_width,
                )
            )

    if not tiles:
        raise ValueError(
            "DEM is smaller than the requested "
            "tile size."
        )

    return tiles


def tile_count(
    elevation: np.ndarray,
    *,
    tile_size: int = 16,
) -> int:
    """
    Return the number of complete tiles
    available in a DEM.
    """

    elevation = np.asarray(
        elevation
    )

    if elevation.ndim != 2:
        raise ValueError(
            "Elevation data must be a 2D array."
        )

    height, width = (
        elevation.shape
    )

    rows = height // tile_size
    cols = width // tile_size

    return rows * cols


if __name__ == "__main__":
    print("Terrain tiling module loaded.")