from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window


@dataclass(frozen=True)
class LROCPatch:
    """A small patch read from an LROC NAC CDR PDS3 image."""

    array: np.ndarray
    row: int
    col: int
    nodata_mask: np.ndarray


@dataclass(frozen=True)
class LROCMetadata:
    """Metadata extracted from the PDS3 label."""

    product_id: str
    product_type: str
    lines: int
    samples: int
    sample_bits: int
    sample_type: str
    scaling_factor: float
    valid_minimum: int
    null_value: int
    unit: str
    record_bytes: int
    image_record: int


def parse_lroc_label(path: str | Path) -> LROCMetadata:
    """
    Parse the PDS3 label embedded at the beginning of an LROC CDR .IMG file.
    """

    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"LROC file not found: {path}")

    with open(path, "rb") as f:
        raw = f.read(200_000)

    text = raw.decode("ascii", errors="replace")

    if "PDS_VERSION_ID" not in text:
        raise ValueError("File does not contain a recognizable PDS3 label.")

    def get_value(key: str) -> str:
        for line in text.splitlines():
            stripped = line.strip()

            if stripped.startswith(key):
                if "=" not in stripped:
                    continue

                value = stripped.split("=", 1)[1].strip()

                # Remove comments.
                if "/*" in value:
                    value = value.split("/*", 1)[0].strip()

                # Remove PDS units such as <nm>, <ms>, etc.
                if "<" in value:
                    value = value.split("<", 1)[0].strip()

                # Remove quotes.
                value = value.strip('"')

                return value

        raise KeyError(f"PDS label field not found: {key}")

    return LROCMetadata(
        product_id=get_value("PRODUCT_ID"),
        product_type=get_value("PRODUCT_TYPE"),
        lines=int(get_value("LINES")),
        samples=int(get_value("LINE_SAMPLES")),
        sample_bits=int(get_value("SAMPLE_BITS")),
        sample_type=get_value("SAMPLE_TYPE"),
        scaling_factor=float(get_value("SCALING_FACTOR")),
        valid_minimum=int(get_value("VALID_MINIMUM")),
        null_value=int(get_value("NULL")),
        unit=get_value("UNIT"),
        record_bytes=int(get_value("RECORD_BYTES")),
        image_record=int(get_value("^IMAGE")),
    )


def read_lroc_window(
    path: str | Path,
    *,
    row: int = 0,
    col: int = 0,
    height: int = 512,
    width: int = 512,
) -> LROCPatch:
    """
    Read a small LROC NAC CDR window.

    The raw PDS integer samples are converted to scaled I/F values
    using the SCALING_FACTOR from the PDS label.

    Invalid PDS values are converted to NaN.
    """

    path = Path(path)

    metadata = parse_lroc_label(path)

    if row < 0 or col < 0:
        raise ValueError("row and col must be non-negative.")

    if height <= 0 or width <= 0:
        raise ValueError("height and width must be positive.")

    if row >= metadata.lines or col >= metadata.samples:
        raise ValueError("Requested window starts outside the LROC image.")

    actual_height = min(height, metadata.lines - row)
    actual_width = min(width, metadata.samples - col)

    with rasterio.open(path) as src:

        window = Window(
            col_off=col,
            row_off=row,
            width=actual_width,
            height=actual_height,
        )

        raw = src.read(1, window=window).astype(np.float32)

    nodata_mask = (
        raw == metadata.null_value
    ) | (
        raw < metadata.valid_minimum
    )

    array = raw * metadata.scaling_factor

    array = np.where(
        nodata_mask,
        np.nan,
        array,
    ).astype(np.float32)

    return LROCPatch(
        array=array,
        row=row,
        col=col,
        nodata_mask=nodata_mask,
    )