"""Selección de efectos por identificador."""

import cv2

from gesture_filters.effects.base import Effect


class Grayscale:
    def apply(self, frame, history, roi, timestamp):
        gray = cv2.cvtColor(frame[roi.slices], cv2.COLOR_BGR2GRAY)
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    def reset(self) -> None:
        pass


EFFECTS = {"gris": Grayscale}


def create_effect(name: str) -> Effect:
    return EFFECTS[name]()
