from pathlib import Path
from time import monotonic, sleep

import cv2
import numpy as np
import pytest

pytest.importorskip("tkinter")
from gesture_filters.gui import PreviewSession, Settings

MODEL = Path(__file__).resolve().parents[1] / "assets" / "hand_landmarker.task"


def test_video_can_be_opened_again_after_stopping_preview(tmp_path):
    source = tmp_path / "preview.avi"
    writer = cv2.VideoWriter(str(source), cv2.VideoWriter_fourcc(*"MJPG"), 30, (96, 72))
    try:
        assert writer.isOpened()
        for _ in range(45):
            writer.write(np.full((72, 96, 3), 64, dtype=np.uint8))
    finally:
        writer.release()

    for effect in ("sandevistan", "gris"):
        session = PreviewSession(source, "dshow", MODEL, Settings(effect, 1.0, 5, False, 20))
        session.thread.start()
        try:
            deadline = monotonic() + 5
            frame = None
            while frame is None and session.thread.is_alive() and monotonic() < deadline:
                frame, status = session.take_latest()
                sleep(0.01)
            assert frame is not None
            assert frame.shape == (72, 96, 3)
            assert "FPS" in status
            session.configure(Settings("gris", 0.5, 10, True, 12))
        finally:
            session.stop()
            session.thread.join(timeout=5)
        assert not session.thread.is_alive()
        pending, message = session.take_latest()
        assert pending is None
        assert message == "Vista detenida."
