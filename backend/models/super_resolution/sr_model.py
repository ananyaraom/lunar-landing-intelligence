from __future__ import annotations

import torch
from torch import nn


class ResidualBlock(nn.Module):
    """Small residual block for terrain super-resolution."""

    def __init__(self, channels: int = 32) -> None:
        super().__init__()

        self.block = nn.Sequential(
            nn.Conv2d(channels, channels, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(channels, channels, kernel_size=3, padding=1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x + self.block(x)


class SRModel(nn.Module):
    """
    Lightweight 5x residual CNN super-resolution model.

    Input:
        [B, 1, H, W]

    Output:
        [B, 1, 5H, 5W]

    This is an untrained architecture prototype.
    """

    def __init__(
        self,
        channels: int = 32,
        num_residual_blocks: int = 4,
    ) -> None:
        super().__init__()

        self.feature_extractor = nn.Conv2d(
            1,
            channels,
            kernel_size=3,
            padding=1,
        )

        self.residual_blocks = nn.Sequential(
            *[
                ResidualBlock(channels)
                for _ in range(num_residual_blocks)
            ]
        )

        self.residual_projection = nn.Conv2d(
            channels,
            channels,
            kernel_size=3,
            padding=1,
        )

        self.upsample = nn.Sequential(
            nn.Conv2d(
                channels,
                channels * 25,
                kernel_size=3,
                padding=1,
            ),
            nn.PixelShuffle(5),
        )

        self.reconstruction = nn.Conv2d(
            channels,
            1,
            kernel_size=3,
            padding=1,
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        features = self.feature_extractor(x)

        residual = self.residual_blocks(features)
        residual = self.residual_projection(residual)

        features = features + residual

        upsampled = self.upsample(features)

        return self.reconstruction(upsampled)


def create_sr_model() -> SRModel:
    """Create the Phase 3 super-resolution model."""
    return SRModel()