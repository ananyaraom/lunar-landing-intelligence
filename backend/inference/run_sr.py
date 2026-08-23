from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from PIL import Image

from backend.datasets.sr_dataset import SRDataset
from backend.models.super_resolution.sr_model import create_sr_model


CHECKPOINT = Path("checkpoints/best_sr_model.pth")
OUTPUT_DIR = Path("outputs/sr")


def save_image(array: np.ndarray, path: Path) -> None:
    array = np.clip(array, 0.0, 1.0)
    image = (array * 255).round().astype(np.uint8)

    Image.fromarray(image, mode="L").save(path)


def main() -> None:

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("Loading model...")

    checkpoint = torch.load(
        CHECKPOINT,
        map_location="cpu",
        weights_only=False,
    )

    model = create_sr_model()

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.eval()

    print("Checkpoint epoch:", checkpoint["epoch"])
    print("Checkpoint PSNR:", checkpoint["validation_psnr"])

    print()
    print("Loading dataset...")

    dataset = SRDataset()

    print("Dataset size:", len(dataset))

    # Use the first paired sample.
    low_res, target = dataset[0]

    print("Input:", tuple(low_res.shape))
    print("Target:", tuple(target.shape))

    with torch.no_grad():

        prediction = model(
            low_res.unsqueeze(0)
        )

    prediction = torch.clamp(
        prediction,
        0.0,
        1.0,
    )

    input_array = low_res.squeeze().numpy()
    target_array = target.squeeze().numpy()
    prediction_array = prediction.squeeze().numpy()

    save_image(
        input_array,
        OUTPUT_DIR / "tmc_input.png",
    )

    save_image(
        prediction_array,
        OUTPUT_DIR / "ai_super_resolution.png",
    )

    save_image(
        target_array,
        OUTPUT_DIR / "lroc_reference.png",
    )

    print()
    print("GENERATED:")
    print("  outputs/sr/tmc_input.png")
    print("  outputs/sr/ai_super_resolution.png")
    print("  outputs/sr/lroc_reference.png")


if __name__ == "__main__":
    main()