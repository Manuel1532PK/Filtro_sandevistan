"""Conserva únicamente imágenes originales de la sesión activa."""

from collections import deque

import numpy as np

from gesture_filters.effects.base import FrameSample
from gesture_filters.effects.registry import create_effect
from gesture_filters.effects.sandevistan import TrailConfig
from gesture_filters.roi import ROI


class EffectEngine:
    def __init__(self, name: str, trails: TrailConfig = TrailConfig()) -> None:
        self.trails = trails
        self.history: deque[FrameSample] = deque(maxlen=12)
        self.shape = None
        self.name = name
        self.effect = create_effect(name, trails)

    def reset(self) -> None:
        self.history.clear()
        self.shape = None
        self.effect.reset()

    def select(self, name: str) -> None:
        if name != self.name:
            effect = create_effect(name, self.trails)
            self.reset()
            self.name = name
            self.effect = effect

    def patch(self, frame: np.ndarray, roi: ROI | None, timestamp: float) -> np.ndarray | None:
        if self.shape is not None and (roi is None or frame.shape != self.shape):
            self.reset()
        if roi is None:
            return None

        self.shape = frame.shape
        crop = self.effect.apply(frame, self.history, roi, timestamp)
        if self.name == "sandevistan":
            self.history.append(FrameSample(timestamp, frame.copy()))
        return crop
