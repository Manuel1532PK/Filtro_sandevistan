"""Máscara local de la figura, incluso cuando está quieta."""

import cv2
import mediapipe as mp
import numpy as np


class PersonSegmenter:
    def __init__(self) -> None:
        self.model = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        if self.model is not None:
            self.model.close()

    def mask(self, frame: np.ndarray) -> np.ndarray:
        if self.model is None:
            self.model = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
        height, width = frame.shape[:2]
        scale = min(1.0, 320 / width)
        size = (max(1, round(width * scale)), max(1, round(height * scale)))
        image = cv2.resize(frame, size, interpolation=cv2.INTER_AREA) if scale < 1 else frame
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        confidence = self.model.process(rgb).segmentation_mask
        alpha = np.clip((confidence - 0.35) / 0.45, 0, 1)
        # Una transición suave elimina el halo de baja confianza del contorno.
        alpha = np.rint(255 * alpha * alpha * (3 - 2 * alpha)).astype(np.uint8)
        if scale < 1:
            return cv2.resize(alpha, (width, height), interpolation=cv2.INTER_LINEAR)
        return alpha
