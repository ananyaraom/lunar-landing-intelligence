# SIH260008 — Lunar Hazard Map & Lander Navigation

**SIH Problem Statement ID:** SIH260008
**Title:** Generation of Hazard map at 1m grid spacing (1m height resolution) using 5m spatial resolution data for safely navigating a Lander to a safe landing site using Super Resolution techniques.

> ⚠️ This is a **research-grade prototype / decision-support demonstrator**.
> It is **not** a flight-ready lander GNC system and is **not** certified for spacecraft control.
> All terrain elevation values produced by the super-resolution model are **estimates**, not measurements.

---

## What this project does

1. Ingests a **5 m lunar image tile** (Chandrayaan-2 TMC-2 where available, or LROC NAC down-sampled to 5 m as a public proxy for development).
2. Applies an **AI super-resolution** model (EDSR-lite, primary; SwinIR-light as comparison) to produce a finer representation.
3. Derives a **terrain / DEM-style representation** with slope, roughness, and curvature.
4. Detects **craters, boulders, and shadows** using computer vision + DEM morphology.
5. Fuses hazards into a **1 m-grid hazard map** with classes `SAFE / CAUTION / HAZARDOUS / CRITICAL / UNCERTAIN`.
6. Searches for and **ranks candidate landing zones** (with a minimum area requirement, not a single pixel).
7. Runs a **simulated lander** that plans an A\* trajectory on the hazard-cost map and reaches the safest feasible zone, or refuses if none qualifies.

The official SIH hazard thresholds are used:

- Slope **> 10°** → hazardous
- Crater / boulder depth or height **≥ 1 m** → hazardous
- Crater distribution, shadow, terrain roughness → contribute to hazard score

---

## Repository layout

```
sih260008/
├── backend/
│   ├── api/                  REST routes
│   ├── services/             orchestration (pipeline runner)
│   ├── models/
│   │   ├── super_resolution/ EDSR / SwinIR-lite training + inference
│   │   ├── crater_detection/
│   │   ├── boulder_detection/
│   │   └── shadow_detection/
│   ├── terrain/              slope, roughness, curvature
│   ├── hazard/               fusion engine
│   ├── navigation/           A* on cost map
│   ├── geospatial/           rasterio/GDAL tiling
│   └── evaluation/           PSNR/SSIM/LPIPS, mAP, F1, IoU
├── frontend/                 React + TS dashboard
├── data/
│   ├── raw/                  original lunar imagery (e.g. LROC NAC, TMC-2)
│   ├── processed/            tiles, normalized arrays
│   ├── train/                SR training pairs (LR 5m / HR 1m)
│   ├── validation/           held-out validation tiles
│   └── test/                 demo tiles
├── notebooks/                exploration & training experiments
├── scripts/                  CLI entry points
├── tests/                    unit tests
├── docs/                     references, hazard formulation, data card
├── configs/                  YAML configs (hazard weights, model params)
└── README.md
```

---

## Quickstart (Phase 1: data ingestion + viz)

```bash
cd ~/sih260008
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt

# Run the Phase-1 ingestion demo on the bundled synthetic tile:
python scripts/run_phase1.py
```

---

## Development phases

| # | Phase | Status |
|---|---|---|
| 1 | Data ingestion + visualization | 🚧 in progress |
| 2 | Super-resolution baseline | pending |
| 3 | Terrain / DEM processing | pending |
| 4 | Slope hazard | pending |
| 5 | Crater detection | pending |
| 6 | Boulder detection | pending |
| 7 | Shadow detection | pending |
| 8 | Hazard fusion | pending |
| 9 | 1 m-grid hazard map | pending |
| 10 | Landing-site selection | pending |
| 11 | Lander navigation | pending |
| 12 | Web dashboard | pending |
| 13 | Evaluation + uncertainty | pending |
| 14 | Judge demo mode | pending |

Each phase is reviewed and tested before moving on. See `docs/` for phase notes.

---

## Data sources (all credited)

- **LROC NAC** (NASA PDS) — primary HR training reference (public).
- **LRO LOLA** (NASA PDS) — DEM baseline / slope truth (public).
- **Chandrayaan-2 TMC-2 / OHRC** (ISRO PRADAN) — optional real input where accessible (registration required).
- All AI-enhanced details are clearly labeled as estimates.

See `docs/references.md` for the full source list.

---

## License

MIT for code; data attribution per source license (NASA PDS, ISRO PRADAN).
