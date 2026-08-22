from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import Dataset


class SRDataset(Dataset):
    """
    Dataset for paired TMC -> LROC super-resolution training.

    Input:
        16 x 16 TMC patch

    Target:
        80 x 80 LROC patch

    The original LROC patches are 102 x 102. They are resized
    to 80 x 80 so they match the 5x SR model output.
    """

    def __init__(
        self,
        root: str | Path = "data/paired/lroc_tmc",
        input_size: int = 16,
        scale: int = 5,
    ) -> None:

        self.root = Path(root)
        self.input_size = input_size
        self.scale = scale
        self.target_size = input_size * scale

        self.tmc_files = sorted(
            self.root.glob("tmc_*.npy")
        )

        if not self.tmc_files:
            raise FileNotFoundError(
                f"No TMC patches found in {self.root}"
            )

        self.samples: list[tuple[Path, Path]] = []

        for tmc_file in self.tmc_files:
            sample_id = tmc_file.stem.replace(
                "tmc_", ""
            )

            lroc_file = self.root / (
                f"lroc_{sample_id}.npy"
            )

            if lroc_file.exists():
                self.samples.append(
                    (tmc_file, lroc_file)
                )

        if not self.samples:
            raise FileNotFoundError(
                "No matching TMC/LROC pairs found."
            )

    def __len__(self) -> int:
        return len(self.samples)

    @staticmethod
    def _normalize(
        array: np.ndarray,
    ) -> np.ndarray:
        """
        Normalize one patch independently to [0, 1].
        """

        array = array.astype(
            np.float32,
            copy=False,
        )

        minimum = np.min(array)
        maximum = np.max(array)

        if maximum - minimum < 1e-8:
            return np.zeros_like(array)

        return (
            (array - minimum)
            / (maximum - minimum)
        )

    def __getitem__(
        self,
        index: int,
    ) -> tuple[torch.Tensor, torch.Tensor]:

        tmc_path, lroc_path = self.samples[index]

        tmc = np.load(tmc_path).astype(
            np.float32
        )

        lroc = np.load(lroc_path).astype(
            np.float32
        )

        if tmc.shape != (
            self.input_size,
            self.input_size,
        ):
            raise ValueError(
                f"Unexpected TMC shape "
                f"{tmc.shape} in {tmc_path}"
            )

        if lroc.ndim != 2:
            raise ValueError(
                f"LROC patch must be 2D: "
                f"{lroc.shape}"
            )

        tmc = self._normalize(tmc)
        lroc = self._normalize(lroc)

        tmc_tensor = torch.from_numpy(
            tmc
        ).float()

        lroc_tensor = torch.from_numpy(
            lroc
        ).float()

        # [H,W] -> [1,H,W]
        tmc_tensor = tmc_tensor.unsqueeze(0)
        lroc_tensor = lroc_tensor.unsqueeze(0)

        # Resize 102x102 LROC target to 80x80.
        lroc_tensor = F.interpolate(
            lroc_tensor.unsqueeze(0),
            size=(
                self.target_size,
                self.target_size,
            ),
            mode="bilinear",
            align_corners=False,
        ).squeeze(0)

        return tmc_tensor, lroc_tensor


def create_sr_dataset(
    root: str | Path = "data/paired/lroc_tmc",
) -> SRDataset:
    """Create the paired TMC/LROC SR dataset."""

    return SRDataset(root=root)