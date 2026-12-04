"""Parámetros del reconocimiento y del controlador de región."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GestureConfig:
    min_size_at_480p: int = 80
    activation_seconds: float = 0.350
    loss_seconds: float = 0.250
    smoothing: float = 0.35
    stability_at_480p: int = 24
    lock_seconds: float | None = None
    expansion: float = 1.0
