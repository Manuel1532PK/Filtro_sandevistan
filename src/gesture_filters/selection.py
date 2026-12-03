"""Vista del marco gestual en coordenadas del fotograma."""

import cv2
import numpy as np

from gesture_filters.roi import ROI


def selection_image(
    frame: np.ndarray, region: ROI | None, *, confirmed: bool
) -> np.ndarray:
    if region is None:
        return frame

    result = frame.copy()
    patch = result[region.slices]
    height, width = patch.shape[:2]
    grid = patch.copy()
    color = (245, 220, 95) if confirmed else (245, 175, 110)
    step = max(24, round(min(height, width) / 6))
    for x in range(step, width - 1, step):
        cv2.line(grid, (x, 0), (x, height - 1), color)
    for y in range(step, height - 1, step):
        cv2.line(grid, (0, y), (width - 1, y), color)
    cv2.addWeighted(grid, 0.22, patch, 0.78, 0, dst=patch)
    cv2.rectangle(patch, (0, 0), (width - 1, height - 1), color)
    return result
