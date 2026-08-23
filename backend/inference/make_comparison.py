from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


INPUT_DIR = Path("outputs/sr")
OUTPUT = INPUT_DIR / "sr_comparison.png"


def load_and_resize(path: Path, size: tuple[int, int]) -> Image.Image:
    image = Image.open(path).convert("L")
    return image.resize(size, Image.Resampling.NEAREST)


def main() -> None:
    panel_width = 400
    panel_height = 430

    canvas = Image.new(
        "RGB",
        (panel_width * 3, panel_height),
        "white",
    )

    images = [
        ("TMC Input\n16 × 16", INPUT_DIR / "tmc_input.png"),
        ("AI Super Resolution\n80 × 80", INPUT_DIR / "ai_super_resolution.png"),
        ("LROC Reference\n80 × 80", INPUT_DIR / "lroc_reference.png"),
    ]

    draw = ImageDraw.Draw(canvas)

    try:
        font = ImageFont.truetype("arial.ttf", 24)
    except OSError:
        font = ImageFont.load_default()

    image_size = (380, 380)

    for index, (title, path) in enumerate(images):
        image = load_and_resize(path, image_size)

        x = index * panel_width + 10
        y = 40

        canvas.paste(
            image.convert("RGB"),
            (x, y),
        )

        draw.text(
            (x + 5, 8),
            title,
            fill="black",
            font=font,
        )

    canvas.save(OUTPUT)

    print("SAVED:", OUTPUT)


if __name__ == "__main__":
    main()