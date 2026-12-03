import csv

import cv2
import numpy as np

from gesture_filters.app import main


def test_app_reads_video_and_writes_only_gesture_metadata(tmp_path, capsys):
    path = tmp_path / "source.avi"
    log = tmp_path / "gestures.csv"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 30, (96, 72))
    try:
        assert writer.isOpened()
        for _ in range(5):
            writer.write(np.zeros((72, 96, 3), dtype=np.uint8))
    finally:
        writer.release()

    assert main(["--video", str(path), "--headless", "--profile", "--gesture-log", str(log)]) == 0
    output = capsys.readouterr().out
    assert "96x72, 5 frames" in output
    assert "Procesamiento sin captura p95" in output
    with log.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 5
    assert list(rows[0]) == ["t_ms", "estado", "manos", "x0", "y0", "x1", "y1"]
    assert all(row["estado"] == "inactivo" and row["manos"] == "0" for row in rows)
    assert float(rows[-1]["t_ms"]) > float(rows[0]["t_ms"])
