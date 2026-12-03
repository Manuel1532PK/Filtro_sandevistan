"""Contrato de los efectos y tipos de datos que reciben."""

from dataclasses import dataclass
from typing import Protocol, Sequence

import numpy as np

from gesture_filters.roi import ROI


@dataclass(frozen=True)
class FrameSample:
    timestamp: float
    frame: np.ndarray


class Effect(Protocol):
    def apply(
        self, frame: np.ndarray, history: Sequence[FrameSample], roi: ROI, timestamp: float
    ) -> np.ndarray:
        """Devuelve solo el recorte procesado sin modificar las imágenes de entrada."""

    def reset(self) -> None:
        """Descarta cualquier estado privado del efecto."""
