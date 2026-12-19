"""Procesamiento de fotogramas compartido por la consola y la ventana."""

from dataclasses import dataclass
from time import perf_counter

import numpy as np

from gesture_filters.compositor import compose
from gesture_filters.config import CyberOptions, GestureConfig, SandevistanOptions
from gesture_filters.effects.engine import EffectEngine
from gesture_filters.effects.sandevistan import TrailConfig
from gesture_filters.gestures import recognize_rectangle
from gesture_filters.metrics import FrameMetrics
from gesture_filters.roi import ROI, ROIController
from gesture_filters.selection import selection_image
from gesture_filters.tracking import draw_landmarks


@dataclass
class ProcessedFrame:
    image: np.ndarray
    hands: list[np.ndarray]
    region: ROI | None

    def preview(self, debug: bool) -> np.ndarray:
        if not debug:
            return self.image
        display = self.image.copy()
        draw_landmarks(display, self.hands)
        return display


class FrameProcessor:
    def __init__(
        self, effect: str, config: GestureConfig, trails: TrailConfig, feather: int = 8, segmenter=None, face_tracker=None
    ) -> None:
        self.config = config
        self.controller = ROIController(config)
        self.engine = EffectEngine(effect, trails)
        self.metrics = FrameMetrics()
        self.feather = feather
        self.segmenter = segmenter
        self.face_tracker = face_tracker
        self.palette = "neon"
        self.cyber = CyberOptions()
        self.sandevistan = SandevistanOptions()
        self.shape = None

    def select(self, name: str, trails: TrailConfig | None = None, *, palette=None, cyber=None, sandevistan=None) -> None:
        if cyber is not None:
            self.cyber = cyber
        if sandevistan is not None:
            self.sandevistan = sandevistan
        if palette is not None:
            self.palette = palette
        if self.face_tracker is not None and name != self.engine.name:
            self.face_tracker.reset()
        if trails is not None and trails != self.engine.trails:
            self.engine = EffectEngine(name, trails)
        else:
            self.engine.select(name)

    def clear_selection(self) -> None:
        self.controller.clear()
        if self.face_tracker is not None:
            self.face_tracker.reset()
        self.engine.reset()

    def process(
        self, frame, timestamp, tracker, before_capture, captured, intensity, *, effect_seconds=None
    ) -> ProcessedFrame:
        hands = [] if tracker is None else tracker.detect(frame, timestamp)
        detected = perf_counter()
        if frame.shape != self.shape:
            self.controller.reset()
            if self.face_tracker is not None:
                self.face_tracker.reset()
            self.shape = frame.shape
        candidate = recognize_rectangle(hands, frame.shape, self.config)
        region = self.controller.update(candidate, timestamp, frame.shape, effect_seconds=effect_seconds)
        recognized = perf_counter()
        foreground = None
        if region is not None and self.segmenter is not None and self.engine.name == "sandevistan":
            foreground = self.segmenter.mask(frame)
        face = None
        if self.face_tracker is not None:
            if region is not None and self.engine.name == "cyberpsychosis":
                face = self.face_tracker.detect(frame)
            else:
                self.face_tracker.reset()
        crop = self.engine.patch(frame, region, timestamp, foreground, face=face, palette=self.palette, cyber=self.cyber, sandevistan=self.sandevistan)
        if self.controller.locked_until is not None:
            intensity *= min(1.0, self.controller.remaining(timestamp) / 0.35)
        effected = perf_counter()
        display = compose(frame, region, crop, intensity=intensity, feather=self.feather)
        display = selection_image(display, self.controller.selection, confirmed=self.controller.locked_until is not None or region is not None)
        composed = perf_counter()
        self.metrics.record(
            (before_capture, captured, detected, recognized, effected, composed),
            active=region is not None, two_hands=len(hands) == 2,
        )
        return ProcessedFrame(display, hands, region)
