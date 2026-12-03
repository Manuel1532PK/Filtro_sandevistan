"""Estelas temporales con realce de movimiento y separación cromática."""

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class TrailConfig:
    delays: tuple[float, ...] = (0.070, 0.140, 0.210)
    weights: tuple[float, ...] = (0.65, 0.20, 0.10, 0.05)
    sample_tolerance: float = 0.050
    rgb_shift: int = 3
    tint_strength: float = 1.0


class Sandevistan:
    def __init__(self, config: TrailConfig = TrailConfig()) -> None:
        self.config = config

    def reset(self) -> None:
        pass

    def apply(self, frame, history, roi, timestamp):
        current = frame[roi.slices]
        available = [sample for sample in history if sample.timestamp < timestamp]
        if not available:
            return current

        total_weight = self.config.weights[0]
        mixed = current.astype(np.float32) * total_weight
        motion = np.zeros(current.shape[:2], dtype=np.uint8)
        for delay, weight in zip(self.config.delays, self.config.weights[1:], strict=True):
            if not available:
                break
            sample = min(available, key=lambda item: abs((timestamp - item.timestamp) - delay))
            if abs((timestamp - sample.timestamp) - delay) > self.config.sample_tolerance:
                continue
            available = [item for item in available if item is not sample]
            old = sample.frame[roi.slices]
            mixed += old * np.float32(weight)
            total_weight += weight
            blue_delta, green_delta, red_delta = cv2.split(cv2.absdiff(current, old))
            motion = cv2.max(motion, cv2.max(blue_delta, cv2.max(green_delta, red_delta)))

        if total_weight == self.config.weights[0]:
            return current
        mixed /= total_weight
        mask = np.clip((motion.astype(np.float32) - 9.0) / 45.0, 0.0, 1.0)
        mask = cv2.GaussianBlur(mask, (3, 3), 0, borderType=cv2.BORDER_REPLICATE)[..., None]

        width = current.shape[1]
        columns = np.arange(width)
        shift = self.config.rgb_shift
        blue = mixed[:, np.clip(columns - shift, 0, width - 1), 0]
        red = mixed[:, np.clip(columns + shift, 0, width - 1), 2]
        channels = np.stack((blue, mixed[:, :, 1], red), axis=2)
        gain = 1.0 + self.config.tint_strength * np.array((0.08, 0.15, -0.13), dtype=np.float32)
        chromatic = np.clip(channels * gain, 0, 255)
        return np.rint(current + mask * (chromatic - current)).astype(np.uint8)
