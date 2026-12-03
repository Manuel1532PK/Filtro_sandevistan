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
    patch = source[bounds]
    if shift:
        patch = patch.copy()
        columns = np.arange(x, x + width)
        patch[:, :, 0] = source[y:y + height, np.maximum(0, columns - shift), 0]
        patch[:, :, 2] = source[y:y + height, np.minimum(source.shape[1] - 1, columns + shift), 2]
    if strength:
        luma = np.array((0.114, 0.587, 0.299), dtype=np.float32)
        matrix = np.eye(3, dtype=np.float32) * (1.0 - strength)
        matrix += (strength / 255.0) * np.outer(color, luma)
        patch = cv2.transform(patch, matrix)
    target = result[bounds]
    mix = alpha[bounds].astype(np.float32) / 255.0
    cv2.blendLinear(patch, target, mix, 1.0 - mix, dst=target)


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

        height, width = current.shape[:2]
        ratio = min(1.0, 280 / max(height, width))
        mask_size = (max(1, round(width * ratio)), max(1, round(height * ratio)))
        small_current = current if ratio == 1.0 else cv2.resize(current, mask_size, interpolation=cv2.INTER_LINEAR)
        sample_crops = [sample.frame[roi.slices] for sample in samples]
        mask_crops = sample_crops
        if ratio < 1.0:
            mask_crops = [cv2.resize(crop, mask_size, interpolation=cv2.INTER_LINEAR) for crop in sample_crops]
        background = background_reference(small_current, mask_crops[0], mask_crops[len(samples) // 2])
        current_alpha = foreground_opacity(small_current, background)
        result = small_current.copy()
        shift = round(self.config.rgb_shift * ratio)
        for sample, old in zip(samples, mask_crops, strict=True):
            age = min(1.0, (timestamp - sample.timestamp) / self.config.duration)
            position = age * (len(PALETTE_BGR) - 1)
            left = int(position)
            right = min(left + 1, len(PALETTE_BGR) - 1)
            color = PALETTE_BGR[left] + (position - left) * (PALETTE_BGR[right] - PALETTE_BGR[left])
            opacity = 0.22 + 0.53 * (1.0 - age)
            alpha = cv2.convertScaleAbs(foreground_opacity(old, background), alpha=opacity)
            blend_silhouette(result, old, alpha, color, 0.36 * self.config.tint_strength, shift)

        blend_silhouette(result, small_current, current_alpha, None, 0, 0)
        if ratio == 1.0:
            return result

        # Reescalar solo el cambio de color conserva el detalle de la toma actual.
        delta = cv2.subtract(result, small_current, dtype=cv2.CV_16S)
        delta = cv2.resize(delta, (width, height), interpolation=cv2.INTER_LINEAR)
        return cv2.add(current, delta, dtype=cv2.CV_8U)
