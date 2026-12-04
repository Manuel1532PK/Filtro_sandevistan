"""Apertura, lectura y liberación de una fuente local de imágenes."""

from contextlib import contextmanager
from math import isfinite
from pathlib import Path
from typing import Iterator

import cv2
import numpy as np

BACKENDS = {"dshow": cv2.CAP_DSHOW, "msmf": cv2.CAP_MSMF}


@contextmanager
def open_capture(
    source: int | Path, backend: str = "dshow"
) -> Iterator[cv2.VideoCapture]:
    if isinstance(source, int):
        capture = cv2.VideoCapture(source, BACKENDS[backend])
    else:
        capture = cv2.VideoCapture(str(source))
    try:
        if not capture.isOpened():
            if isinstance(source, int):
                raise RuntimeError(
                    f"No se pudo abrir la cámara {source} con {backend}. "
                    "Comprueba que esté habilitada, tenga permisos y esté disponible."
                )
            raise RuntimeError(f"No se pudo abrir el video {source}.")
        if isinstance(source, int):
            capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            capture.set(cv2.CAP_PROP_FPS, 30)
        yield capture
    finally:
        capture.release()


def read_mirrored(capture: cv2.VideoCapture, source: int | Path) -> np.ndarray | None:
    ok, frame = capture.read()
    if ok and frame is not None:
        return cv2.flip(frame, 1)
    if isinstance(source, int):
        raise RuntimeError("La cámara dejó de entregar imágenes.")
    return None


def video_timestamp(capture, previous: float, fps: float) -> float:
    position = capture.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
    if isfinite(position) and position > previous:
        return position
    return max(0.0, previous + 1.0 / fps)
