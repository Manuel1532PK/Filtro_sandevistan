"""Siluetas temporales sobre una referencia de fondo estimada."""

from dataclasses import dataclass

import cv2
import numpy as np


PALETTE_BGR = np.array(((76, 158, 255), (181, 76, 224), (255, 108, 75), (240, 235, 95)), dtype=np.float32)
MOTION_ALPHA = np.clip((np.arange(256, dtype=np.int16) - 12) * 8, 0, 255).astype(np.uint8)


@dataclass(frozen=True)
class TrailConfig:
    duration: float = 0.850
    copies: int = 8
    rgb_shift: int = 3
    tint_strength: float = 1.0


def trail_samples(history, timestamp: float, config: TrailConfig):
    available = [item for item in history if 0 < timestamp - item.timestamp <= config.duration + 1e-9]
    step = config.duration / config.copies
    for index in range(config.copies, 0, -1):
        if not available:
            break
        target = timestamp - index * step
        pick = min(range(len(available)), key=lambda pos: abs(available[pos].timestamp - target))
        if abs(available[pick].timestamp - target) <= step * 0.60:
            yield available[pick]
            available = available[pick + 1:]


def background_reference(current: np.ndarray, oldest: np.ndarray, middle: np.ndarray) -> np.ndarray:
    # Mediana de tres momentos: conserva lo que coincide en al menos dos vistas.
    low = cv2.min(oldest, middle)
    high = cv2.max(oldest, middle)
    return cv2.max(low, cv2.min(high, current))


def foreground_opacity(frame: np.ndarray, background: np.ndarray) -> np.ndarray:
    blue, green, red = cv2.split(cv2.absdiff(frame, background))
    alpha = cv2.LUT(cv2.max(blue, cv2.max(green, red)), MOTION_ALPHA)
    return cv2.GaussianBlur(alpha, (3, 3), 0, borderType=cv2.BORDER_REPLICATE)


def blend_silhouette(result, source, alpha, color, strength, shift) -> None:
    x, y, width, height = cv2.boundingRect(alpha)
    if width == 0:
        return
    bounds = np.s_[y:y + height, x:x + width]
    patch = source[bounds].astype(np.float32)
    if shift:
        columns = np.arange(x, x + width)
        patch[:, :, 0] = source[y:y + height, np.maximum(0, columns - shift), 0]
        patch[:, :, 2] = source[y:y + height, np.minimum(source.shape[1] - 1, columns + shift), 2]
    if strength:
        luminance = patch.max(axis=2, keepdims=True) / 255.0
        patch = patch * (1.0 - strength) + strength * luminance * color
    target = result[bounds]
    mix = alpha[bounds][..., None].astype(np.float32) / 255.0
    target[:] = np.rint(target + mix * (patch - target)).astype(np.uint8)


class Sandevistan:
    def __init__(self, config: TrailConfig = TrailConfig()) -> None:
        self.config = config

    def reset(self) -> None:
        pass

    def apply(self, frame, history, roi, timestamp):
        current = frame[roi.slices]
        samples = list(trail_samples(history, timestamp, self.config))
        if len(samples) < 2:
            return current

        oldest = samples[0].frame[roi.slices]
        middle = samples[len(samples) // 2].frame[roi.slices]
        background = background_reference(current, oldest, middle)
        current_alpha = foreground_opacity(current, background)
        result = current.copy()
        for sample in samples:
            age = min(1.0, (timestamp - sample.timestamp) / self.config.duration)
            position = age * (len(PALETTE_BGR) - 1)
            left = int(position)
            right = min(left + 1, len(PALETTE_BGR) - 1)
            color = PALETTE_BGR[left] + (position - left) * (PALETTE_BGR[right] - PALETTE_BGR[left])
            opacity = 0.22 + 0.53 * (1.0 - age)
            old = sample.frame[roi.slices]
            alpha = cv2.convertScaleAbs(foreground_opacity(old, background), alpha=opacity)
            blend_silhouette(result, old, alpha, color, 0.36 * self.config.tint_strength, self.config.rgb_shift)

        blend_silhouette(result, current, current_alpha, None, 0, 0)
        return result
