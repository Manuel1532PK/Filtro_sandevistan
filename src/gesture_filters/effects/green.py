"""Siluetas de duración fija sobre el fondo real con iluminación verde."""

from collections import deque
from dataclasses import dataclass
from math import floor

import cv2
import numpy as np

from gesture_filters.config import MAX_SILHOUETTES
from gesture_filters.effects.sandevistan import TrailConfig, blend_silhouette

LIVE_TRAILS = TrailConfig(duration=5.0, copies=MAX_SILHOUETTES)
PALETTE = np.array(((84, 192, 255), (197, 72, 247), (255, 99, 111), (237, 247, 75)), dtype=np.float32)
GREEN_AMOUNT = 0.36
EPSILON = 1e-9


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
        self.history: deque[Silhouette] = deque()
        self.reset()

    def reset(self) -> None:
        self.history.clear()
        self.geometry = None
        self.tint = None
        self.next_capture = None

    def _capture_if_ready(self, frame, mask, size, timestamp) -> None:
        if self.next_capture is None:
            self.next_capture = timestamp
        if timestamp + EPSILON < self.next_capture or len(self.history) >= self.config.copies:
            return
        step = self.config.duration / self.config.copies
        slots = 1 + floor((timestamp + EPSILON - self.next_capture) / step)
        self.next_capture += slots * step
        alpha = cv2.resize(mask, size, interpolation=cv2.INTER_LINEAR)
        if cv2.countNonZero(alpha):
            self.history.append(Silhouette(timestamp, frame, alpha))

    def render(self, frame, foreground, roi, timestamp):
        current = frame[roi.slices]
        mask = foreground[roi.slices]
        height, width = mask.shape
        scale = min(1.0, 224 / max(width, height))
        size = (max(1, round(width * scale)), max(1, round(height * scale)))
        geometry = (roi, height, width)
        if self.geometry != geometry:
            self.reset()
            self.geometry = geometry
            self.tint = green_gradient(width, height)
        while self.history and timestamp + EPSILON >= self.history[0].timestamp + self.config.duration:
            self.history.popleft()

        background = cv2.addWeighted(current, 1.0 - GREEN_AMOUNT, self.tint, GREEN_AMOUNT, 0)
        original_small = cv2.resize(current, size, interpolation=cv2.INTER_LINEAR)
        if self.history:
            base = cv2.resize(background, size, interpolation=cv2.INTER_LINEAR)
            result = base.copy()
            shift = round(self.config.rgb_shift * scale)
            strength = min(0.90, 0.62 * self.config.tint_strength)
            for sample in self.history:
                age = max(0.0, min(1.0, (timestamp - sample.timestamp) / self.config.duration))
                hue = age * (len(PALETTE) - 1)
                index = min(int(hue), len(PALETTE) - 2)
                color = PALETTE[index] + (hue - index) * (PALETTE[index + 1] - PALETTE[index])
                alpha = cv2.convertScaleAbs(sample.alpha, alpha=0.85 * (1.0 - age) ** 0.70)
                blend_silhouette(result, sample.frame, alpha, color, strength, shift)

            # Ampliar solo la estela mantiene definidos los detalles del fondo.
            delta = cv2.subtract(result, base, dtype=cv2.CV_16S)
            delta = cv2.resize(delta, (width, height), interpolation=cv2.INTER_LINEAR)
            background = cv2.add(background, delta, dtype=cv2.CV_8U)

        self._capture_if_ready(original_small, mask, size, timestamp)
        blend_silhouette(background, current, mask, None, 0, 0)
        return background
