from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from backend.hazard.terrain_analysis import analyze_terrain


INPUT = Path("outputs/sr/ai_super_resolution.png")
OUTPUT_DIR = Path("outputs/hazard")


def normalize(array: np.ndarray) -> np.ndarray:
    minimum = float(array.min())
    maximum = float(array.max())

    if maximum - minimum < 1e-12:
        return np.zeros_like(array)

    return (array - minimum) / (maximum - minimum)


def save_grayscale(
    array: np.ndarray,
    path: Path,
) -> None:
    normalized = normalize(array)

    image = (
        normalized * 255.0
    ).clip(0, 255).astype(np.uint8)

    Image.fromarray(
        image,
        mode="L",
    ).save(path)


def save_suitability_map(
    suitability: np.ndarray,
    path: Path,
) -> None:
    """
    Create a simple RGB landing suitability map.

    SAFE     = green
    CAUTION  = yellow
    HAZARD   = red
    """

    height, width = suitability.shape

    image = np.zeros(
        (height, width, 3),
        dtype=np.uint8,
    )

    safe = suitability == 0
    caution = suitability == 1
    hazard = suitability == 2

    image[safe] = [40, 180, 80]
    image[caution] = [240, 210, 40]
    image[hazard] = [220, 50, 50]

    Image.fromarray(
        image,
        mode="RGB",
    ).resize(
        (width * 5, height * 5),
        Image.Resampling.NEAREST,
    ).save(path)


def main() -> None:
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not INPUT.exists():
        raise FileNotFoundError(
            f"Input image not found: {INPUT}"
        )

    print("Loading AI terrain...")

    elevation = (
        np.asarray(
            Image.open(INPUT).convert("L"),
            dtype=np.float32,
        )
        / 255.0
    )

    print("Terrain shape:", elevation.shape)

    result = analyze_terrain(
        elevation
    )

    print()
    print("Generating maps...")

    save_grayscale(
        result.slope_degrees,
        OUTPUT_DIR / "slope_map.png",
    )

    save_grayscale(
        result.roughness,
        OUTPUT_DIR / "roughness_map.png",
    )

    save_grayscale(
        result.hazard_score,
        OUTPUT_DIR / "hazard_score.png",
    )

    save_suitability_map(
        result.suitability,
        OUTPUT_DIR / "landing_suitability.png",
    )

    print()
    print("============================================================")
    print("LANDING HAZARD ANALYSIS")
    print("============================================================")
    print(
        f"SAFE:     {(result.suitability == 0).sum()}"
    )
    print(
        f"CAUTION:  {(result.suitability == 1).sum()}"
    )
    print(
        f"HAZARD:   {(result.suitability == 2).sum()}"
    )
    print()
    print("GENERATED:")
    print("  outputs/hazard/slope_map.png")
    print("  outputs/hazard/roughness_map.png")
    print("  outputs/hazard/hazard_score.png")
    print("  outputs/hazard/landing_suitability.png")


if __name__ == "__main__":
    main()