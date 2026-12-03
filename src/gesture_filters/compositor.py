"""Inserta un recorte procesado sin modificar ningún píxel exterior."""

import cv2
import numpy as np

from gesture_filters.roi import ROI


def compose(
    frame: np.ndarray, roi: ROI | None, processed: np.ndarray | None,
    *, intensity: float = 1.0, feather: int = 0,
) -> np.ndarray:
    if roi is None or intensity == 0:
        return frame

    height, width = frame.shape[:2]
    if not (0 <= roi.x0 < roi.x1 <= width and 0 <= roi.y0 < roi.y1 <= height):
        raise ValueError("La región del efecto debe estar dentro de la imagen.")
    original = frame[roi.slices]
    if processed is None or processed.shape != original.shape or processed.dtype != frame.dtype:
        raise ValueError("El efecto devolvió un recorte con dimensiones o tipo incorrectos.")

    if feather > 0:
        height, width = original.shape[:2]
        x = np.arange(width, dtype=np.float32)
        y = np.arange(height, dtype=np.float32)
        distance_x = np.minimum(x, width - 1 - x)
        distance_y = np.minimum(y, height - 1 - y)
        alpha = np.minimum(distance_y[:, None], distance_x[None, :])
        alpha = np.minimum(alpha / feather, 1.0) * intensity
        if frame.dtype == np.uint8:
            processed = cv2.blendLinear(processed, original, alpha, 1.0 - alpha)
        else:
            processed = np.rint(original + alpha[..., None] * (processed.astype(np.float32) - original)).astype(frame.dtype)
    elif intensity != 1.0:
        processed = cv2.addWeighted(original, 1.0 - intensity, processed, intensity, 0)

    result = frame.copy()
    result[roi.slices] = processed
    return result
