from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.utils.data import random_split

from backend.datasets.sr_dataset import SRDataset
from backend.models.super_resolution.sr_model import create_sr_model


SEED = 42
VALIDATION_SPLIT = 0.2

DATA_ROOT = Path("data/paired/lroc_tmc")
CHECKPOINT = Path("checkpoints/best_sr_model.pth")


def psnr(prediction: torch.Tensor, target: torch.Tensor) -> float:
    mse = torch.mean((prediction - target) ** 2).item()

    if mse <= 1e-12:
        return float("inf")

    return 10.0 * np.log10(1.0 / mse)


def bicubic_resize(
    image: torch.Tensor,
    height: int,
    width: int,
) -> torch.Tensor:

    array = image.squeeze().cpu().numpy()
    array = np.clip(array, 0.0, 1.0)

    image_uint8 = (array * 255).round().astype(np.uint8)

    pil_image = Image.fromarray(
        image_uint8,
        mode="L",
    )

    resized = pil_image.resize(
        (width, height),
        Image.Resampling.BICUBIC,
    )

    result = (
        np.asarray(resized)
        .astype(np.float32)
        / 255.0
    )

    return torch.from_numpy(result).unsqueeze(0)


def main() -> None:

    print("Loading dataset...")

    dataset = SRDataset(
        root=DATA_ROOT
    )

    total = len(dataset)

    validation_size = max(
        1,
        int(total * VALIDATION_SPLIT),
    )

    training_size = total - validation_size

    generator = torch.Generator().manual_seed(SEED)

    _, validation_dataset = random_split(
        dataset,
        [training_size, validation_size],
        generator=generator,
    )

    print("TOTAL SAMPLES:", total)
    print("VALIDATION SAMPLES:", len(validation_dataset))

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

    print("CHECKPOINT EPOCH:", checkpoint["epoch"])
    print()

    ai_scores = []
    bicubic_scores = []

    with torch.no_grad():

        for position in range(len(validation_dataset)):

            dataset_index = validation_dataset.indices[position]

            low_res, target = validation_dataset[position]

            prediction = model(
                low_res.unsqueeze(0)
            ).squeeze(0)

            prediction = torch.clamp(
                prediction,
                0.0,
                1.0,
            )

            bicubic = bicubic_resize(
                low_res,
                target.shape[-2],
                target.shape[-1],
            )

            ai_score = psnr(
                prediction,
                target,
            )

            bicubic_score = psnr(
                bicubic,
                target,
            )

            ai_scores.append(ai_score)
            bicubic_scores.append(bicubic_score)

            print(
                f"Validation sample "
                f"{position + 1:02d}/"
                f"{len(validation_dataset)} "
                f"(dataset index {dataset_index:02d}) | "
                f"AI: {ai_score:.2f} dB | "
                f"Bicubic: {bicubic_score:.2f} dB"
            )

    mean_ai = float(np.mean(ai_scores))
    mean_bicubic = float(np.mean(bicubic_scores))

    improvement = mean_ai - mean_bicubic

    print()
    print("=" * 60)
    print("HELD-OUT VALIDATION EVALUATION")
    print("=" * 60)

    print(
        f"AI MODEL PSNR:       {mean_ai:.2f} dB"
    )

    print(
        f"BICUBIC PSNR:        {mean_bicubic:.2f} dB"
    )

    print(
        f"IMPROVEMENT:         {improvement:+.2f} dB"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()