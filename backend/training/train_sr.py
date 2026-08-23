from __future__ import annotations

import random
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, random_split

from backend.datasets.sr_dataset import SRDataset
from backend.models.super_resolution.sr_model import create_sr_model


SEED = 42
BATCH_SIZE = 4
EPOCHS = 30
LEARNING_RATE = 1e-4
VALIDATION_SPLIT = 0.2

DATA_ROOT = Path("data/paired/lroc_tmc")
CHECKPOINT_DIR = Path("checkpoints")
BEST_MODEL = CHECKPOINT_DIR / "best_sr_model.pth"


def set_seed(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def psnr(
    prediction: torch.Tensor,
    target: torch.Tensor,
) -> float:
    mse = torch.mean(
        (prediction - target) ** 2
    ).item()

    if mse <= 1e-12:
        return float("inf")

    return 10.0 * np.log10(1.0 / mse)


def main() -> None:
    set_seed()

    device = torch.device(
        "cuda"
        if torch.cuda.is_available()
        else "cpu"
    )

    print("DEVICE:", device)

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

    train_dataset, validation_dataset = random_split(
        dataset,
        [training_size, validation_size],
        generator=generator,
    )

    print("TOTAL SAMPLES:", total)
    print("TRAIN SAMPLES:", len(train_dataset))
    print("VALIDATION SAMPLES:", len(validation_dataset))

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0,
    )

    validation_loader = DataLoader(
        validation_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    model = create_sr_model().to(device)

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=LEARNING_RATE,
    )

    mse_loss = nn.MSELoss()
    l1_loss = nn.L1Loss()

    CHECKPOINT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    best_validation_loss = float("inf")

    print()
    print("STARTING TRAINING")
    print("-" * 60)

    for epoch in range(1, EPOCHS + 1):

        # -------------------------
        # Training
        # -------------------------

        model.train()

        training_loss = 0.0

        for inputs, targets in train_loader:

            inputs = inputs.to(device)
            targets = targets.to(device)

            optimizer.zero_grad()

            predictions = model(inputs)

            mse = mse_loss(
                predictions,
                targets,
            )

            l1 = l1_loss(
                predictions,
                targets,
            )

            loss = mse + 0.1 * l1

            loss.backward()

            optimizer.step()

            training_loss += (
                loss.item()
                * inputs.size(0)
            )

        training_loss /= len(train_dataset)

        # -------------------------
        # Validation
        # -------------------------

        model.eval()

        validation_loss = 0.0
        validation_psnr = 0.0

        with torch.no_grad():

            for inputs, targets in validation_loader:

                inputs = inputs.to(device)
                targets = targets.to(device)

                predictions = model(inputs)

                mse = mse_loss(
                    predictions,
                    targets,
                )

                l1 = l1_loss(
                    predictions,
                    targets,
                )

                loss = mse + 0.1 * l1

                validation_loss += (
                    loss.item()
                    * inputs.size(0)
                )

                validation_psnr += (
                    psnr(
                        predictions,
                        targets,
                    )
                    * inputs.size(0)
                )

        validation_loss /= len(
            validation_dataset
        )

        validation_psnr /= len(
            validation_dataset
        )

        print(
            f"Epoch {epoch:02d}/{EPOCHS} | "
            f"Train Loss: {training_loss:.6f} | "
            f"Val Loss: {validation_loss:.6f} | "
            f"PSNR: {validation_psnr:.2f} dB"
        )

        # -------------------------
        # Save best model
        # -------------------------

        if validation_loss < best_validation_loss:

            best_validation_loss = validation_loss

            torch.save(
                {
                    "epoch": epoch,
                    "model_state_dict": model.state_dict(),
                    "optimizer_state_dict": optimizer.state_dict(),
                    "validation_loss": validation_loss,
                    "validation_psnr": validation_psnr,
                },
                BEST_MODEL,
            )

            print(
                f"  ✓ Saved best model → {BEST_MODEL}"
            )

    print()
    print("=" * 60)
    print("TRAINING COMPLETE")
    print("BEST VALIDATION LOSS:", best_validation_loss)
    print("CHECKPOINT:", BEST_MODEL)
    print("=" * 60)


if __name__ == "__main__":
    main()