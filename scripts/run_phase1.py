"""Phase 1 entry script — end-to-end data ingestion + visualization.

Pipeline:
  1. Generate a synthetic 5 m lunar tile (clearly labeled as synthetic)
     and an accompanying terrain DEM proxy.
  2. Load both through the geospatial I/O module.
  3. Print raster metadata.
  4. Tile the intensity raster into overlapping patches.
  5. Render a 2x2 figure: intensity, DEM, histogram, tile mosaic grid.

Run:
    python scripts/run_phase1.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # headless backend
import matplotlib.pyplot as plt
import numpy as np
import yaml

# Make the project importable when running from any CWD.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.geospatial.io import load_raster  # noqa: E402
from backend.geospatial.synth_tile import generate_synthetic_tile  # noqa: E402
from backend.geospatial.tiling import list_tiles, tile_layer  # noqa: E402


def _load_config() -> dict:
    cfg_path = PROJECT_ROOT / "configs" / "phase1.yaml"
    with open(cfg_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _canon_config(cfg: dict) -> dict:
    """Flatten the YAML config into something with simple keys we can splat."""
    synth = dict(cfg["synthetic_tile"])
    paths = dict(cfg["paths"])
    viz = dict(cfg["viz"])
    return {"synth": synth, "paths": paths, "viz": viz}


def main() -> int:
    cfg = _load_config()
    C = _canon_config(cfg)

    raw_dir = PROJECT_ROOT / C["paths"]["raw_dir"]
    processed_dir = PROJECT_ROOT / C["paths"]["processed_dir"]
    tile_dir = processed_dir / "tiles"
    fig_dir = PROJECT_ROOT / C["paths"]["fig_dir"]
    fig_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("PHASE 1 — Data ingestion + visualization")
    print("=" * 70)

    synth = C["synth"]

    # ---- 1. Generate synthetic lunar tile + DEM -------------------------
    t0 = time.perf_counter()
    intensity_path, dem_path, tile_meta = generate_synthetic_tile(
        raw_dir / "synthetic_5m.tif",
        **synth,
    )
    t_gen = time.perf_counter() - t0
    print(f"[1] Synthetic tile generated:")
    print(f"    intensity: {intensity_path}")
    print(f"    DEM:       {dem_path}")
    print(f"    size: {synth['width_m']} m x {synth['height_m']} m")
    print(f"    resolution: {synth['input_resolution_m']} m/px")
    print(f"    craters seeded: {tile_meta.n_craters}")
    print(f"    time: {t_gen*1000:.1f} ms")

    # ---- 2. Load through ingestion module -------------------------------
    t0 = time.perf_counter()
    intensity_layer = load_raster(
        intensity_path, normalize=False, description="synthetic_intensity"
    )
    dem_layer = load_raster(
        dem_path, normalize=False, as_elevation=True, description="synthetic_dem"
    )
    t_load = time.perf_counter() - t0
    print(f"[2] Loaded via backend.geospatial.io:")
    print(f"    intensity shape: {intensity_layer.shape}")
    print(f"    DEM shape:       {dem_layer.shape}")
    print(f"    intensity CRS: {intensity_layer.crs}, pixel size: {intensity_layer.pixel_size_m}")
    valid_intensity = (~intensity_layer.nodata_mask).sum()
    valid_dem = (~dem_layer.nodata_mask).sum()
    print(f"    valid intensity pixels: {valid_intensity} / {intensity_layer.array.size}")
    print(f"    valid DEM pixels:       {valid_dem} / {dem_layer.array.size}")
    print(f"    DEM range (m): {np.nanmin(dem_layer.array):.2f} .. {np.nanmax(dem_layer.array):.2f}")
    print(f"    load time: {t_load*1000:.2f} ms")

    # ---- 3. Tile -------------------------------------------------------
    # Pick a tile size that produces a meaningful number of tiles from a
    # 200x200 image. 64x64 with overlap=16 yields 16 tiles in a 4x4 grid.
    tile_h = tile_w = 64
    overlap = 16
    t0 = time.perf_counter()
    tile_paths = tile_layer(
        intensity_layer,
        tile_dir,
        tile_h=tile_h,
        tile_w=tile_w,
        overlap=overlap,
        name_prefix="phase1",
    )
    t_tile = time.perf_counter() - t0
    print(f"[3] Tiled into {len(tile_paths)} patches of {tile_h}x{tile_w} (overlap={overlap})")
    print(f"    tile time: {t_tile*1000:.1f} ms")

    # ---- 4. Visualize --------------------------------------------------
    viz = C["viz"]
    arr = intensity_layer.array
    dem = dem_layer.array
    valid = arr[~np.isnan(arr)]

    fig, axes = plt.subplots(2, 2, figsize=(12, 11), dpi=viz["dpi"])
    ax = axes.ravel()

    ax[0].imshow(arr, cmap=viz["cmap"], vmin=0, vmax=1)
    ax[0].set_title("Synthetic 5 m intensity (NOT real TMC)")
    ax[0].set_xlabel(f"cols ({intensity_layer.pixel_size_m[0]:.1f} m/px)")
    ax[0].set_ylabel(f"rows ({intensity_layer.pixel_size_m[1]:.1f} m/px)")

    # DEM: use a diverging colormap centered on zero so crater bowls are obvious.
    dem_abs_max = float(np.nanmax(np.abs(dem))) + 1e-6
    im1 = ax[1].imshow(dem, cmap="RdBu_r", vmin=-dem_abs_max, vmax=dem_abs_max)
    ax[1].set_title("Terrain DEM proxy (meters, AI-estimated)")
    ax[1].set_xlabel("cols (5 m/px)")
    ax[1].set_ylabel("rows (5 m/px)")
    fig.colorbar(im1, ax=ax[1], fraction=0.046, pad=0.04, label="elevation (m)")

    ax[2].hist(valid, bins=60, color="0.4", edgecolor="white")
    ax[2].set_title("Intensity histogram (valid pixels)")
    ax[2].set_xlabel("normalized intensity")
    ax[2].set_ylabel("count")

    # Tile mosaic preview: lay tiles into a spatial canvas that reflects
    # the actual (row_off, col_off) used by tile_layer. Tiles overlap, so
    # later tiles are written on top of earlier ones (no blending). The
    # goal is to faithfully represent where the tiles came from, not to
    # claim any particular grid count.
    import re

    _tile_re = re.compile(r"_r(?P<r>\d+)_c(?P<c>\d+)\.tif$")

    all_tiles = list_tiles(tile_dir)
    if all_tiles:
        positions = []
        for tp in all_tiles:
            m = _tile_re.search(tp.name)
            if m:
                positions.append((int(m.group("r")), int(m.group("c")), tp))
            else:
                positions.append((0, 0, tp))
        max_r = max(r0 + tile_h for r0, _, _ in positions)
        max_c = max(c0 + tile_w for _, c0, _ in positions)
        canvas = np.full((max_r, max_c), np.nan, dtype=np.float32)
        # Place tiles in deterministic order (by row, then col) so the
        # overlap painting is reproducible.
        for r0, c0, tp in sorted(positions):
            t = load_raster(tp, normalize=False)
            h, w = t.array.shape
            canvas[r0 : r0 + h, c0 : c0 + w] = t.array
        ax[3].imshow(canvas, cmap=viz["cmap"], vmin=0, vmax=1)
        ax[3].set_title(
            f"Tiled mosaic: {len(all_tiles)} tiles, "
            f"{tile_h}x{tile_w}, overlap={overlap}"
        )
        ax[3].set_xlabel("col offset (px)")
        ax[3].set_ylabel("row offset (px)")
    else:
        ax[3].text(0.5, 0.5, "no tiles", ha="center", va="center")
        ax[3].set_axis_off()

    fig.tight_layout()
    out_png = fig_dir / "phase1_overview.png"
    fig.savefig(out_png, dpi=viz["dpi"])
    plt.close(fig)
    print(f"[4] Figure written: {out_png}")

    print("=" * 70)
    print("Phase 1 complete.")
    print("Outputs:")
    print(f"  - {intensity_path}")
    print(f"  - {dem_path}")
    print(f"  - {intensity_path.with_suffix('.json')} (metadata sidecar)")
    print(f"  - {tile_dir}/  ({len(tile_paths)} tiles)")
    print(f"  - {out_png}")
    print("=" * 70)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
