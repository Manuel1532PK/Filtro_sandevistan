"""Parámetros del reconocimiento y del controlador de región."""

from dataclasses import dataclass
from pathlib import Path

DEFAULT_MODEL = Path("assets/hand_landmarker.task")
MAX_SILHOUETTES = 20


@dataclass(frozen=True)
class GestureConfig:
    min_size_at_480p: int = 80
    activation_seconds: float = 0.350
    loss_seconds: float = 0.250
    smoothing: float = 0.35
    stability_at_480p: int = 24
    lock_seconds: float | None = None
    expansion: float = 1.0

@dataclass(frozen=True)
class SandevistanOptions:
    speed: float = 1.0
    softness: float = 0.3


@dataclass(frozen=True)
class CyberOptions:
    echoes: int = 3
    speed: float = 1.0
    contours: float = 1.0
    trail_seconds: float = 0.6
    displacement: float = 1.0
