"""Geometría y máquina de estados de la región de interés."""

from dataclasses import dataclass
from enum import Enum

from gesture_filters.config import GestureConfig


@dataclass(frozen=True)
class ROI:
    x0: int
    y0: int
    x1: int
    y1: int

    @classmethod
    def from_corners(cls, first, second, frame_shape, min_size: int = 1) -> "ROI | None":
        height, width = frame_shape[:2]
        x0, x1 = sorted(round(float(point[0])) for point in (first, second))
        y0, y1 = sorted(round(float(point[1])) for point in (first, second))
        x0, x1 = max(0, x0), min(width, x1)
        y0, y1 = max(0, y0), min(height, y1)
        if x1 - x0 < min_size or y1 - y0 < min_size:
            return None
        return cls(x0, y0, x1, y1)

    def expanded(self, factor: float, frame_shape) -> "ROI":
        if factor == 1.0:
            return self
        x_margin = (self.x1 - self.x0) * (factor - 1.0) / 2
        y_margin = (self.y1 - self.y0) * (factor - 1.0) / 2
        return ROI.from_corners(
            (self.x0 - x_margin, self.y0 - y_margin),
            (self.x1 + x_margin, self.y1 + y_margin),
            frame_shape,
        )

    @property
    def bounds(self) -> tuple[int, int, int, int]:
        return self.x0, self.y0, self.x1, self.y1

    @property
    def slices(self) -> tuple[slice, slice]:
        return slice(self.y0, self.y1), slice(self.x0, self.x1)


class ROIState(Enum):
    IDLE = "inactivo"
    CANDIDATE = "candidato"
    ACTIVE = "activo"
    LOST = "perdido"
    FINISHED = "fijado"


class ROIController:
    def __init__(self, config: GestureConfig) -> None:
        self.config = config
        self.reset()

    def reset(self) -> None:
        self.state = ROIState.IDLE
        self.since = 0.0
        self.anchor = None
        self.selection: ROI | None = None
        self.smoothed = None
        self.locked_until: float | None = None
        self.waiting_release = False

    def clear(self) -> None:
        self.reset()
        self.waiting_release = True

    def remaining(self, timestamp: float) -> float:
        return max(0.0, self.locked_until - timestamp) if self.locked_until is not None else 0.0

    def update(
        self, candidate: ROI | None, timestamp: float, frame_shape, *, effect_seconds: float | None = None
    ) -> ROI | None:
        if self.waiting_release:
            if candidate is None:
                self.waiting_release = False
            return None

        if self.locked_until is not None:
            if self.remaining(timestamp) > 0:
                return self.selection
            self.state = ROIState.FINISHED
            return None

        if candidate is not None:
            candidate = candidate.expanded(self.config.expansion, frame_shape)

        if self.state is ROIState.LOST and timestamp >= self.since + self.config.loss_seconds:
            self.reset()

        if candidate is None:
            if self.state is ROIState.ACTIVE and self.config.loss_seconds > 0:
                self.state = ROIState.LOST
                self.since = timestamp
            elif self.state in (ROIState.ACTIVE, ROIState.CANDIDATE):
                self.reset()
        elif self.state in (ROIState.IDLE, ROIState.CANDIDATE):
            tolerance = max(1, self.config.stability_at_480p * min(frame_shape[:2]) / 480)
            if self.anchor is None or any(
                abs(current - initial) > tolerance
                for current, initial in zip(candidate.bounds, self.anchor.bounds)
            ):
                self.anchor = candidate
                self.state = ROIState.CANDIDATE
                self.since = timestamp
            if timestamp >= self.since + self.config.activation_seconds:
                self.state = ROIState.ACTIVE
                self.smoothed = candidate.bounds
                lock_seconds = self.config.lock_seconds if effect_seconds is None else effect_seconds
                if lock_seconds is not None:
                    self.locked_until = timestamp + lock_seconds
        else:
            self.state = ROIState.ACTIVE
            alpha = self.config.smoothing
            self.smoothed = tuple(
                previous + alpha * (current - previous)
                for previous, current in zip(self.smoothed, candidate.bounds)
            )

        if self.smoothed is None:
            self.selection = candidate
            return None
        x0, y0, x1, y1 = self.smoothed
        self.selection = ROI.from_corners((x0, y0), (x1, y1), frame_shape)
        return self.selection
