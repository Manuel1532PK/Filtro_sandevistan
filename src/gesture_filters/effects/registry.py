"""Selección de efectos por identificador."""

import cv2
from gesture_filters.effects.cyberpsychosis import Cyberpsychosis

from gesture_filters.effects.base import Effect
from gesture_filters.effects.sandevistan import Sandevistan, TrailConfig


class Grayscale:
    def apply(self, frame, history, roi, timestamp):
        gray = cv2.cvtColor(frame[roi.slices], cv2.COLOR_BGR2GRAY)
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    def reset(self) -> None:
        pass


EFFECTS = {"sandevistan": Sandevistan, "gris": Grayscale, "cyberpsychosis": Cyberpsychosis}


def create_effect(name: str, trails: TrailConfig = TrailConfig()) -> Effect:
    factory = EFFECTS[name]
    if factory is Sandevistan:
        return factory(trails)
    return factory()
