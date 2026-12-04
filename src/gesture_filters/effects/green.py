"""Estela de siluetas segmentadas sobre un degradado verde turquesa."""

from collections import deque
from dataclasses import dataclass
from math import floor

import cv2
import numpy as np

from gesture_filters.effects.sandevistan import TrailConfig, blend_silhouette, trail_samples

LIVE_TRAILS = TrailConfig(duration=1.2, copies=20)
PALETTE = np.array(((84, 192, 255), (197, 72, 247), (255, 99, 111), (237, 247, 75)), dtype=np.float32)


@dataclass(frozen=True)
class Silhouette:
    timestamp: float
    frame: np.ndarray
    alpha: np.ndarray


def green_gradient(width: int, height: int) -> np.ndarray:
    x = np.linspace(0, 1, width, dtype=np.float32)[None, :]
    y = np.linspace(0, 1, height, dtype=np.float32)[:, None]
    glow = np.clip(1.0 - ((x - 0.55) ** 2 + 0.9 * (y - 0.28) ** 2), 0, 1)
    return np.stack((35 + 112 * y + 35 * glow, 163 + 64 * glow, 6 + 33 * x + 6 * glow), axis=-1).astype(np.uint8)


class GreenTrail:
    def __init__(self, config: TrailConfig) -> None:
        self.config = config
        self.history: deque[Silhouette] = deque(maxlen=48)
        self.reset()

    def reset(self) -> None:
        self.history.clear()
        self.region = None
        self.background = None
        self.last_slot = None

    def render(self, frame, foreground, roi, timestamp):
        current = frame[roi.slices]
        mask = foreground[roi.slices]
        height, width = mask.shape
        scale = min(1.0, 224 / max(width, height))
        size = (max(1, round(width * scale)), max(1, round(height * scale)))
        if roi != self.region:
            self.reset()
            self.region = roi
            self.background = green_gradient(*size)
        while self.history and timestamp - self.history[0].timestamp > self.config.duration + 1e-9:
            self.history.popleft()

        result = self.background.copy()
        shift = round(self.config.rgb_shift * scale)
        strength = min(0.90, 0.62 * self.config.tint_strength)
        for sample in trail_samples(self.history, timestamp, self.config):
            age = min(1.0, (timestamp - sample.timestamp) / self.config.duration)
            hue = age * (len(PALETTE) - 1)
            index = min(int(hue), len(PALETTE) - 2)
            color = PALETTE[index] + (hue - index) * (PALETTE[index + 1] - PALETTE[index])
            alpha = cv2.convertScaleAbs(sample.alpha, alpha=0.26 + 0.59 * (1.0 - age))
            blend_silhouette(result, sample.frame, alpha, color, strength, shift)

        slot = floor(timestamp * 25 + 1e-7)
        if slot != self.last_slot:
            sample_image = cv2.resize(current, size, interpolation=cv2.INTER_LINEAR)
            sample_alpha = cv2.resize(mask, size, interpolation=cv2.INTER_LINEAR)
            self.history.append(Silhouette(timestamp, sample_image, sample_alpha))
            self.last_slot = slot

        result = cv2.resize(result, (width, height), interpolation=cv2.INTER_LINEAR)
        blend_silhouette(result, current, mask, None, 0, 0)
        return result
