"""Seguimiento facial local con el Face Mesh incluido en MediaPipe."""
import cv2
import mediapipe as mp
import numpy as np


class FaceTracker:
    def __init__(self):
        self.model = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.reset()

    def reset(self):
        if self.model is not None:
            self.model.close()
            self.model = None

    def detect(self, frame):
        if self.model is None:
            self.model = mp.solutions.face_mesh.FaceMesh(static_image_mode=False, max_num_faces=1,
                                                       min_detection_confidence=.6, min_tracking_confidence=.6)
        height, width = frame.shape[:2]
        image = cv2.resize(frame, (min(480, width), max(1, round(height * min(1, 480 / width)))))
        result = self.model.process(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        if not result.multi_face_landmarks:
            return None
        return np.array([(p.x * width, p.y * height) for p in result.multi_face_landmarks[0].landmark], dtype=np.float32)
