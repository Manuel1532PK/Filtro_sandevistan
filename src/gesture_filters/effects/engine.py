"""Conserva muestras originales en un historial acotado."""

from collections import deque

import numpy as np

from gesture_filters.config import CyberOptions, SandevistanOptions
from gesture_filters.effects.base import FrameSample
from gesture_filters.effects.green import GreenTrail
from gesture_filters.effects.registry import create_effect
from gesture_filters.effects.sandevistan import TrailConfig
from gesture_filters.roi import ROI

SAMPLE_INTERVAL = 1.0 / 15.0
MAX_SAMPLES = 18


class EffectEngine:
    def __init__(self, name: str, trails: TrailConfig = TrailConfig()) -> None:
        self.trails = trails
        self.green = GreenTrail(trails)
        self.history: deque[FrameSample] = deque(maxlen=MAX_SAMPLES)
        self.shape = None
        self.name = name
        self.effect = create_effect(name, trails)

    def reset(self) -> None:
        self.history.clear()
        self.green.reset()
        self.shape = None
        self.effect.reset()

    def select(self, name: str) -> None:
        if name != self.name:
            effect = create_effect(name, self.trails)
            self.reset()
            self.name = name
            self.effect = effect

    def patch(
        self, frame: np.ndarray, roi: ROI | None, timestamp: float, foreground: np.ndarray | None = None, *, face=None, palette="neon", cyber=CyberOptions(), sandevistan=SandevistanOptions()
    ) -> np.ndarray | None:
        if self.shape is not None and (roi is None or frame.shape != self.shape):
            self.reset()
        if roi is None:
            return None

        self.shape = frame.shape
        if foreground is not None and self.name == "sandevistan":
            return self.green.render(frame, foreground, roi, timestamp, sandevistan)
        while self.history and timestamp - self.history[0].timestamp > self.trails.duration + 1e-9:
            self.history.popleft()
        if self.name == "cyberpsychosis":
            return self.effect.apply(frame, self.history, roi, timestamp, face=face, palette=palette, options=cyber)
        crop = self.effect.apply(frame, self.history, roi, timestamp)
        if self.name == "sandevistan" and (
            not self.history or timestamp - self.history[-1].timestamp >= SAMPLE_INTERVAL - 1e-9
        ):
            self.history.append(FrameSample(timestamp, frame.copy()))
        return crop
