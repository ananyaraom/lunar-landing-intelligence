"""Synthetic lunar tile generator.

Generates a clearly-labeled synthetic 5 m-resolution lunar surface for
hackathon development. This is NOT real lunar imagery. The output is a
single-band reflectance/intensity raster plus a metadata sidecar.

The generator seeds:
- gently rolling terrain from low-frequency Perlin-like noise,
- N circular craters of varying diameter and depth,
- sparse boulder patches (small bright/dark blobs),
- a fraction of shadowed pixels on the western side of positive relief
  (rough illumination proxy).

All of the above are deterministic given the seed. The output is written
to a GeoTIFF in the project's raw data directory.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Tuple

import numpy as np
import rasterio
from rasterio.transform import from_origin


@dataclass
class CraterSpec:
    cx_m: float
    cy_m: float
    radius_m: float
    depth_m: float


@dataclass
class TileMetadata:
    width_m: float
    height_m: float
    input_resolution_m: float
    output_grid_m: float
    n_craters: int
    boulder_density: float
    shadow_fraction: float
    seed: int
    craters: List[CraterSpec]
    is_synthetic: bool = True
    label: str = "synthetic lunar tile (NOT real TMC data)"


def _make_rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def _smooth_noise(rng: np.random.Generator, shape: Tuple[int, int], octaves: int = 4) -> np.ndarray:
    """Cheap multi-octave noise (sum of upsampled random fields)."""
    field = np.zeros(shape, dtype=np.float32)
    base_h, base_w = shape
    for o in range(octaves):
        scale = 2 ** o
        sh = max(2, base_h // (16 * scale))
        sw = max(2, base_w // (16 * scale))
        small = rng.standard_normal((sh, sw)).astype(np.float32)
        # Bilinear upsample to base size using simple repeat (good enough for terrain base).
        rep_h = (base_h + sh - 1) // sh
        rep_w = (base_w + sw - 1) // sw
        upsampled = np.kron(small, np.ones((rep_h, rep_w), dtype=np.float32))
        upsampled = upsampled[:base_h, :base_w]
        field += upsampled / (2 ** o)
    field -= field.mean()
    std = field.std() + 1e-8
    return field / std


def _add_craters(
    terrain: np.ndarray,
    craters: List[CraterSpec],
    pixel_size_m: float,
) -> None:
    """Stamp circular crater bowls into a terrain array (in-place).

    Also returns a per-pixel "crater bowl depth" map (in meters) that can
    be used downstream to modulate reflectance without recomputing crater
    geometry.
    """
    rows, cols = terrain.shape
    bowl_map = np.zeros_like(terrain)
    rim_map = np.zeros_like(terrain)
    for c in craters:
        cx_px = c.cx_m / pixel_size_m
        cy_px = c.cy_m / pixel_size_m
        r_px = c.radius_m / pixel_size_m
        y0 = max(0, int(cy_px - r_px - 1))
        y1 = min(rows, int(cy_px + r_px + 2))
        x0 = max(0, int(cx_px - r_px - 1))
        x1 = min(cols, int(cx_px + r_px + 2))
        if y0 >= y1 or x0 >= x1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.sqrt((yy - cy_px) ** 2 + (xx - cx_px) ** 2) / max(r_px, 1e-6)
        # Bowl profile: 0 at rim, deepest at center, raised rim slightly outside.
        bowl = -c.depth_m * np.exp(-3.0 * d ** 2)
        rim = 0.15 * c.depth_m * np.exp(-((d - 1.05) ** 2) / 0.02)
        rim = np.where(d < 1.0, 0.0, rim)
        terrain[y0:y1, x0:x1] += bowl + rim
        bowl_map[y0:y1, x0:x1] += bowl
        rim_map[y0:y1, x0:x1] += rim
    return bowl_map, rim_map


def _add_boulders(
    intensity: np.ndarray,
    rng: np.random.Generator,
    density_per_m2: float,
    pixel_size_m: float,
    *,
    delta: float = 0.10,
    r_min_px: int = 1,
    r_max_px: int = 2,
    negative_only: bool = False,
) -> np.ndarray:
    """Add boulder blobs and return a boolean boulder mask.

    Defaults are conservative so boulders modulate rather than saturate the
    intensity image. The visible boulder size is small (1-2 px ~= 5-10 m),
    matching the SIH-relevant hazard scale.

    If `negative_only` is True, all boulders subtract from intensity (dark
    deposits); this is useful for synthetic scenes where bright boulders
    would otherwise push the intensity histogram against the upper bound.
    """
    rows, cols = intensity.shape
    total_m2 = rows * cols * pixel_size_m * pixel_size_m
    n_boulders = int(density_per_m2 * total_m2)
    mask = np.zeros_like(intensity, dtype=bool)
    if n_boulders == 0:
        return mask
    cy = rng.integers(0, rows, size=n_boulders)
    cx = rng.integers(0, cols, size=n_boulders)
    radii = rng.integers(r_min_px, r_max_px + 1, size=n_boulders)
    if negative_only:
        signs = np.full(n_boulders, -1.0, dtype=np.float32)
    else:
        bright = rng.random(n_boulders) > 0.3
        signs = np.where(bright, 1.0, -1.0).astype(np.float32)
    for i in range(n_boulders):
        y0 = max(0, cy[i] - radii[i])
        y1 = min(rows, cy[i] + radii[i] + 1)
        x0 = max(0, cx[i] - radii[i])
        x1 = min(cols, cx[i] + radii[i] + 1)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.sqrt((yy - cy[i]) ** 2 + (xx - cx[i]) ** 2)
        inside = d <= radii[i]
        patch = intensity[y0:y1, x0:x1]
        patch = np.where(inside, np.clip(patch + signs[i] * delta, 0, 1), patch)
        intensity[y0:y1, x0:x1] = patch
        mask[y0:y1, x0:x1] |= inside
    return mask


def _add_shadow(
    intensity: np.ndarray,
    terrain: np.ndarray,
    rng: np.random.Generator,
    shadow_fraction: float,
) -> np.ndarray:
    """Roughly simulate illumination: shadow on west side of positive relief.

    Returns a boolean shadow mask. This is an intentionally simple proxy —
    real illumination requires solar incidence geometry and a true DEM.

    Shadowed pixels are attenuated only moderately (0.7) so the overall
    intensity histogram stays in a visible mid-range rather than piling
    near zero.
    """
    rows, cols = intensity.shape
    # Approximate gradient: bright pixels that have higher terrain to the east
    # cast shadow to the west.
    grad_y, grad_x = np.gradient(terrain)
    # Shadow = strong gradient in x (terrain rises toward east) and original
    # intensity below median.
    intensity_thresh = np.percentile(intensity, shadow_fraction * 100)
    shadow_mask = (grad_x > np.percentile(grad_x, 90)) & (intensity < intensity_thresh + 0.05)
    # Sprinkle some random noise to look less synthetic.
    noise = rng.random(intensity.shape) < 0.02
    shadow_mask |= noise & (intensity < 0.25)
    intensity = np.where(shadow_mask, intensity * 0.7, intensity)
    return intensity, shadow_mask


def generate_synthetic_tile(
    out_path: str | Path,
    *,
    width_m: float = 1000.0,
    height_m: float = 1000.0,
    input_resolution_m: float = 5.0,
    n_craters: int = 5,
    crater_radius_m_min: float = 30.0,
    crater_radius_m_max: float = 80.0,
    crater_depth_m_min: float = 0.5,
    crater_depth_m_max: float = 2.5,
    boulder_density: float = 0.02,
    boulder_delta: float = 0.10,
    boulder_radius_px_min: int = 1,
    boulder_radius_px_max: int = 2,
    shadow_fraction: float = 0.08,
    seed: int = 42,
) -> Tuple[Path, Path, TileMetadata]:
    """Generate a synthetic lunar tile and write two GeoTIFFs:

    * `<stem>.tif`            — panchromatic intensity, normalized to [0, 1]
    * `<stem>_dem.tif`        — terrain DEM proxy in meters (NaN for nodata)

    A JSON sidecar with the same stem as the intensity file contains
    the metadata.

    Returns (intensity_path, dem_path, metadata).
    """
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)

    rows = int(round(height_m / input_resolution_m))
    cols = int(round(width_m / input_resolution_m))
    rng = _make_rng(seed)

    # 1. Base terrain (elevation proxy in meters)
    terrain = _smooth_noise(rng, (rows, cols), octaves=4) * 8.0  # +/- ~8 m relief

    # 2. Seeded craters. Radii are drawn from a user-configurable range so
    #    that the resulting craters are large enough to be visually
    #    recognizable in the 5 m/px synthetic tile (default range: 30-80 m,
    #    i.e. 6-16 px radius). Real crater detection belongs to Phase 5.
    crater_specs: List[CraterSpec] = []
    for _ in range(n_craters):
        crater_specs.append(
            CraterSpec(
                cx_m=float(rng.uniform(50, width_m - 50)),
                cy_m=float(rng.uniform(50, height_m - 50)),
                radius_m=float(rng.uniform(crater_radius_m_min, crater_radius_m_max)),
                depth_m=float(rng.uniform(crater_depth_m_min, crater_depth_m_max)),
            )
        )
    bowl_map, rim_map = _add_craters(terrain, crater_specs, input_resolution_m)

    # 3. Intensity is derived from a moderate albedo baseline with two
    #    physically defensible modulations:
    #      - bowl darkening: crater interiors receive less back-scattered
    #        light, so reflectance drops by an amount proportional to the
    #        bowl depth (in meters) divided by a reference depth.
    #      - rim brightening: raised rims slightly increase reflectance.
    #    Gains are tuned so the histogram stays centered around the mid
    #    range (~0.5) and the low-frequency crater modulation is the
    #    dominant visual feature, without pasting arbitrary circles.
    bowl_darken_per_m = 0.05   # per meter of bowl depth (kept small to avoid clip-to-0)
    rim_brighten_per_m = 0.20  # per meter of rim height (smaller area -> higher gain)
    albedo = 0.55 + _smooth_noise(rng, (rows, cols), octaves=2) * 0.04  # ~0.51..0.59
    intensity = (
        albedo
        + bowl_darken_per_m * bowl_map       # bowl_map is negative -> subtracts
        + rim_brighten_per_m * rim_map       # rim_map is positive -> adds
    )

    # 4. Boulders — dark deposits only, with a small delta. Avoid pushing
    #    pixels toward 1.0 which would saturate the histogram.
    boulder_sign_negative_only = True
    boulder_mask = _add_boulders(
        intensity,
        rng,
        boulder_density,
        input_resolution_m,
        delta=boulder_delta,
        r_min_px=boulder_radius_px_min,
        r_max_px=boulder_radius_px_max,
        negative_only=boulder_sign_negative_only,
    )

    # 5. Shadows — gentle attenuation so shadowed pixels do not pile at 0.
    intensity, shadow_mask = _add_shadow(intensity, terrain, rng, shadow_fraction)

    # 6. Clamp and write
    intensity = np.clip(intensity, 0, 1).astype(np.float32)

    transform = from_origin(0.0, height_m, input_resolution_m, input_resolution_m)
    profile_intensity = {
        "driver": "GTiff",
        "dtype": "float32",
        "nodata": np.nan,
        "width": cols,
        "height": rows,
        "count": 1,
        "crs": "EPSG:4326",  # placeholder; this is synthetic
        "transform": transform,
        "compress": "deflate",
    }

    intensity_path = p
    dem_path = p.with_name(p.stem + "_dem.tif")

    with rasterio.open(intensity_path, "w", **profile_intensity) as dst:
        dst.write(intensity, 1)
        dst.set_band_description(1, "intensity_0to1_synthetic")

    profile_dem = profile_intensity.copy()
    with rasterio.open(dem_path, "w", **profile_dem) as dst:
        dst.write(terrain.astype(np.float32), 1)
        dst.set_band_description(1, "terrain_elevation_m_synthetic")

    meta = TileMetadata(
        width_m=width_m,
        height_m=height_m,
        input_resolution_m=input_resolution_m,
        output_grid_m=1.0,
        n_craters=n_craters,
        boulder_density=boulder_density,
        shadow_fraction=shadow_fraction,
        seed=seed,
        craters=crater_specs,
    )

    sidecar = p.with_suffix(".json")
    with open(sidecar, "w", encoding="utf-8") as f:
        json.dump(asdict(meta), f, indent=2)

    return intensity_path, dem_path, meta
