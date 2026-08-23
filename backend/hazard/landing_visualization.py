import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from backend.hazard.terrain_analysis import analyze_terrain
from backend.hazard.landing_zone import select_best_landing_zone
from backend.hazard.landing_coordinates import landing_zone_coordinates


INPUT = Path("outputs/sr/ai_super_resolution.png")
OUTPUT = Path("outputs/hazard/final_landing_site.png")


def load_font(size):
    try:
        return ImageFont.truetype(
            "arial.ttf",
            size,
        )
    except OSError:
        return ImageFont.load_default()


def main():
    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not INPUT.exists():
        raise FileNotFoundError(
            f"Missing input: {INPUT}"
        )

    elevation = (
        np.asarray(
            Image.open(INPUT).convert("L"),
            dtype=np.float32,
        )
        / 255.0
    )

    terrain = analyze_terrain(
        elevation
    )

    best = select_best_landing_zone(
        terrain.hazard_score,
        window_size=10,
    )

    if best is None:
        raise RuntimeError(
            "No suitable landing zone found."
        )

    center_row, center_col = (
        best.row + (best.size - 1) / 2.0,
        best.col + (best.size - 1) / 2.0,
    )

    latitude, longitude = (
        landing_zone_coordinates(
            center_row,
            center_col,
        )
    )

    suitability = terrain.suitability

    height, width = suitability.shape

    scale = 8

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

    image = Image.fromarray(
        image,
        mode="RGB",
    ).resize(
        (
            width * scale,
            height * scale,
        ),
        Image.Resampling.NEAREST,
    )

    draw = ImageDraw.Draw(image)

    font_title = load_font(30)
    font_info = load_font(22)

    # Landing-zone rectangle
    x1 = best.col * scale
    y1 = best.row * scale
    x2 = (
        best.col + best.size
    ) * scale
    y2 = (
        best.row + best.size
    ) * scale

    draw.rectangle(
        [x1, y1, x2, y2],
        outline="white",
        width=5,
    )

    # Landing-zone center
    cx = int(center_col * scale)
    cy = int(center_row * scale)

    radius = 10

    draw.ellipse(
        [
            cx - radius,
            cy - radius,
            cx + radius,
            cy + radius,
        ],
        fill="white",
        outline="black",
        width=3,
    )

    title = "LUNAR LANDING SITE ANALYSIS"

    draw.rectangle(
        [0, 0, image.width, 105],
        fill="black",
    )

    draw.text(
        (20, 12),
        title,
        fill="white",
        font=font_title,
    )

    info = (
        f"SAFE | "
        f"Lat: {latitude:.6f}° | "
        f"Lon: {longitude:.6f}° | "
        f"Hazard: {best.mean_hazard:.3f}"
    )

    draw.text(
        (20, 58),
        info,
        fill="white",
        font=font_info,
    )

    # Legend
    legend_y = image.height - 70

    legend_items = [
        ("SAFE", "green"),
        ("CAUTION", "yellow"),
        ("HAZARD", "red"),
    ]

    x = 20

    for label, fill in legend_items:

        draw.rectangle(
            [x, legend_y, x + 22, legend_y + 22],
            fill=fill,
        )

        draw.text(
            (x + 30, legend_y - 2),
            label,
            fill="white",
            font=font_info,
        )

        x += 150

    image.save(
        OUTPUT
    )

    print()
    print("=" * 60)
    print("FINAL LANDING SITE VISUALIZATION")
    print("=" * 60)
    print(
        f"LATITUDE:       {latitude:.8f}°"
    )
    print(
        f"LONGITUDE:      {longitude:.8f}°"
    )
    print(
        f"MEAN HAZARD:    {best.mean_hazard:.6f}"
    )
    print(
        f"MAX HAZARD:     {best.max_hazard:.6f}"
    )
    print(
        f"STATUS:         {best.suitability}"
    )
    print()
    print(
        f"SAVED: {OUTPUT}"
    )


if __name__ == "__main__":
    main()