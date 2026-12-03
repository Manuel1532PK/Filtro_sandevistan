from pathlib import Path

import cv2
import numpy as np
import pytest

from gesture_filters import probe

MODEL = Path(__file__).resolve().parents[1] / "assets" / "hand_landmarker.task"


def test_model_loads_and_detects_no_hands_on_blank_image(tmp_path, capsys):
    image_path = tmp_path / "vacío.png"
    encoded, image = cv2.imencode(".png", np.zeros((64, 64, 3), dtype=np.uint8))
    assert encoded
    image_path.write_bytes(image.tobytes())

    probe.probe_image(MODEL, image_path)

    assert "manos detectadas: 0" in capsys.readouterr().out


def test_unavailable_camera_is_released(monkeypatch):
    class UnavailableCamera:
        released = False

        def isOpened(self):
            return False

        def release(self):
            self.released = True

    camera = UnavailableCamera()
    monkeypatch.setattr(probe.cv2, "VideoCapture", lambda index, backend: camera)

    with pytest.raises(RuntimeError, match="No se pudo abrir la cámara"):
        probe.probe_camera(MODEL, camera_index=0, backend="dshow", seconds=60)

    assert camera.released
