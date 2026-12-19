"""Siluetas de duración fija sobre el fondo real con iluminación verde."""

from collections import deque
from dataclasses import dataclass, field
from math import cos, floor, pi

import cv2
import numpy as np

from gesture_filters.config import MAX_SILHOUETTES, SandevistanOptions
from gesture_filters.effects.sandevistan import TrailConfig, blend_silhouette

LIVE_TRAILS = TrailConfig(duration=5.0, copies=MAX_SILHOUETTES)
PALETTE = np.array(((84, 192, 255), (197, 72, 247), (255, 99, 111), (237, 247, 75)), dtype=np.float32)
GREEN_AMOUNT = 0.36
EPSILON = 1e-9
POSE_FRAMES = 3
POSE_WINDOW = 0.14
ANIMATION_PERIOD = 0.75


@dataclass
class Silhouette:
    timestamp: float
    animation_start: float
    bounds: tuple[int, int, int, int]
    frames: list[np.ndarray] = field(default_factory=list)

    def animated_pose(self, animation_time):
        # Recorrer ida y vuelta las poses evita el salto al reiniciar.
        phase = (animation_time - self.animation_start) / ANIMATION_PERIOD
        position = (1 - cos(2 * pi * phase)) * .5 * (len(self.frames) - 1)
        left = int(position)
        right = min(left + 1, len(self.frames) - 1)
        fraction = position - left
        return cv2.addWeighted(self.frames[left], 1 - fraction, self.frames[right], fraction, 0)


def isolated_pose(frame, mask, size):
    # Premultiplicar antes de reducir evita arrastrar el color del fondo al borde.
    alpha = mask.astype(np.float32) / 255
    premultiplied = cv2.multiply(frame, cv2.merge((alpha, alpha, alpha)), dtype=cv2.CV_8U)
    rgba = cv2.merge((*cv2.split(premultiplied), mask))
    return cv2.resize(rgba, size, interpolation=cv2.INTER_AREA)


def anchored_pose(pose, source_bounds, destination_bounds):
    x, y, width, height = source_bounds
    _, _, target_width, target_height = destination_bounds
    scale = min(1.0, target_width / width, target_height / height)
    size = (min(target_width, max(1, round(width * scale))),
            min(target_height, max(1, round(height * scale))))
    crop = pose[y:y + height, x:x + width]
    fitted = cv2.resize(crop, size, interpolation=cv2.INTER_LINEAR)
    result = np.zeros((target_height, target_width, 4), dtype=np.uint8)
    left, top = (target_width - size[0]) // 2, (target_height - size[1]) // 2
    result[top:top + size[1], left:left + size[0]] = fitted
    return result


def blend_pose(result, pose, color, strength, opacity, shift):
    alpha = pose[:, :, 3]
    x, y, width, height = cv2.boundingRect(alpha)
    if not width:
        return
    bounds = np.s_[y:y + height, x:x + width]
    pixels = pose[bounds][:, :, :3]
    if shift:
        # El desfase cromático queda dentro de las zonas opacas.
        pixels = pixels.copy()
        columns = np.arange(x, x + width)
        for channel, offset in ((0, -shift), (2, shift)):
            shifted = np.clip(columns + offset, 0, pose.shape[1] - 1)
            valid = (alpha[bounds] >= 250) & (alpha[y:y + height, shifted] >= 250)
            np.copyto(pixels[:, :, channel], pose[y:y + height, shifted, channel], where=valid)
    if strength:
        luma = np.array((.114, .587, .299), dtype=np.float32)
        matrix = np.eye(3, dtype=np.float32) * (1 - strength)
        matrix += (strength / 255) * np.outer(color, luma)
        pixels = cv2.transform(pixels, matrix)
    remaining = 1 - alpha[bounds].astype(np.float32) * (opacity / 255)
    target = result[bounds]
    background = cv2.multiply(target, cv2.merge((remaining, remaining, remaining)), dtype=cv2.CV_32F)
    cv2.addWeighted(background, 1, pixels.astype(np.float32), opacity, 0, dst=target, dtype=cv2.CV_8U)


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
        self.animation_time = 0.0
        self.last_timestamp = None

    def _capture_if_ready(self, frame, mask, size, timestamp) -> None:
        if self.next_capture is None:
            self.next_capture = timestamp
        step = self.config.duration / self.config.copies
        if timestamp + EPSILON >= self.next_capture and len(self.history) < self.config.copies:
            slots = 1 + floor((timestamp + EPSILON - self.next_capture) / step)
            self.next_capture += slots * step
            if cv2.countNonZero(mask):
                pose = isolated_pose(frame, mask, size)
                bounds = cv2.boundingRect(pose[:, :, 3])
                x, y, width, height = bounds
                if width and height:
                    self.history.append(Silhouette(timestamp, self.animation_time, bounds,
                                                   [pose[y:y + height, x:x + width].copy()]))
            return
        if self.history:
            latest = self.history[-1]
            elapsed = timestamp - latest.timestamp
            window = min(POSE_WINDOW, step * .8)
            if 0 < elapsed <= window and len(latest.frames) < POSE_FRAMES and cv2.countNonZero(mask):
                pose = isolated_pose(frame, mask, size)
                bounds = cv2.boundingRect(pose[:, :, 3])
                if bounds[2] and bounds[3]:
                    latest.frames.append(anchored_pose(pose, bounds, latest.bounds))

    def render(self, frame, foreground, roi, timestamp, options=SandevistanOptions()):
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
        if self.last_timestamp is not None:
            self.animation_time += max(0.0, timestamp - self.last_timestamp) * options.speed
        self.last_timestamp = timestamp
        while self.history and timestamp + EPSILON >= self.history[0].timestamp + self.config.duration:
            self.history.popleft()

        background = cv2.addWeighted(current, 1.0 - GREEN_AMOUNT, self.tint, GREEN_AMOUNT, 0)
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
                opacity = 0.85 * (1.0 - age) ** 0.70
                pose = sample.animated_pose(self.animation_time)
                if options.softness > 0:
                    pose = cv2.GaussianBlur(pose, (0, 0), .45 + options.softness * 1.35,
                                            borderType=cv2.BORDER_CONSTANT)
                x, y, w, h = sample.bounds
                blend_pose(result[y:y + h, x:x + w], pose, color, strength, opacity, shift)

            # Ampliar solo la estela mantiene definidos los detalles del fondo.
            delta = cv2.subtract(result, base, dtype=cv2.CV_16S)
            delta = cv2.resize(delta, (width, height), interpolation=cv2.INTER_LINEAR)
            background = cv2.add(background, delta, dtype=cv2.CV_8U)

        self._capture_if_ready(current, mask, size, timestamp)
        blend_silhouette(background, current, mask, None, 0, 0)
        return background
