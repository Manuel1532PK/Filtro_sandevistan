"""Adaptador de MediaPipe. Los efectos no dependen de este módulo."""

from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np

DEFAULT_MODEL = Path("assets/hand_landmarker.task")


def create_detector(model_path: Path, mode: mp.tasks.vision.RunningMode):
    return mp.tasks.vision.HandLandmarker.create_from_options(
        mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_buffer=model_path.read_bytes()),
            running_mode=mode,
            num_hands=2,
        )
    )


def to_mp_image(frame: np.ndarray) -> mp.Image:
    return mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))


def pixel_landmarks(landmarks, width: int, height: int) -> np.ndarray:
    points = np.array([(point.x, point.y, point.z) for point in landmarks], dtype=np.float32)
    points *= (width - 1, height - 1, width - 1)
    points[:, :2] = np.clip(points[:, :2], (0, 0), (width - 1, height - 1))
    return points


class HandTracker:
    def __init__(self, model_path: Path, max_edge: int = 0) -> None:
        self.model_path = model_path
        self.max_edge = max_edge

    def __enter__(self):
        self.detector = create_detector(self.model_path, mp.tasks.vision.RunningMode.VIDEO)
        self.timestamp_ms = -1
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.detector.close()

    def detect(self, frame: np.ndarray, timestamp: float) -> list[np.ndarray]:
        self.timestamp_ms = max(self.timestamp_ms + 1, int(timestamp * 1000))
        height, width = frame.shape[:2]
        if self.max_edge and max(height, width) > self.max_edge:
            scale = self.max_edge / max(height, width)
            dimensions = (max(1, round(width * scale)), max(1, round(height * scale)))
            frame = cv2.resize(frame, dimensions, interpolation=cv2.INTER_AREA)
        result = self.detector.detect_for_video(to_mp_image(frame), self.timestamp_ms)
        return [pixel_landmarks(hand, width, height) for hand in result.hand_landmarks]


def draw_landmarks(frame: np.ndarray, hands: list[np.ndarray]) -> None:
    for hand in hands:
        for x, y, _ in hand:
            cv2.circle(frame, (round(float(x)), round(float(y))), 2, (0, 225, 255), -1)
