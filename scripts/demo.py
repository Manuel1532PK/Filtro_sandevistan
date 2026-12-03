"""Genera una comparación animada del efecto con una escena sintética."""

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from gesture_filters.compositor import compose
from gesture_filters.effects.engine import EffectEngine
from gesture_filters.roi import ROI


def make_demo(output: Path) -> None:
    width, height = 360, 224
    region = ROI(72, 41, 316, 182)
    background = np.full((height, width, 3), (27, 22, 17), dtype=np.uint8)
    for x in range(0, width, 24):
        cv2.line(background, (x, 0), (x, height), (45, 39, 31), 1)
    for y in range(0, height, 24):
        cv2.line(background, (0, y), (width, y), (45, 39, 31), 1)

    engine = EffectEngine("sandevistan")
    canvas = np.full((height + 54, 2 * width + 36, 3), (23, 19, 16), dtype=np.uint8)
    cv2.putText(canvas, "Original", (14, 24), cv2.FONT_HERSHEY_DUPLEX, 0.52, (235, 236, 240), 1, cv2.LINE_AA)
    cv2.putText(canvas, "Sandevistan", (width + 23, 24), cv2.FONT_HERSHEY_DUPLEX, 0.52,
                (235, 236, 240), 1, cv2.LINE_AA)
    cv2.putText(canvas, "Escena sintetica  /  el borde marca la region del efecto", (14, height + 46),
                cv2.FONT_HERSHEY_SIMPLEX, 0.40, (181, 183, 192), 1, cv2.LINE_AA)
    frames = []
    for tick in range(72):
        original = background.copy()
        x = 84 + round(212 * (1 - abs(tick - 36) / 36))
        y = 113 + round(22 * np.sin(tick * np.pi / 24))
        cv2.circle(original, (x, y), 15, (38, 201, 255), -1, cv2.LINE_AA)
        cv2.circle(original, (x - 4, y - 4), 4, (211, 245, 255), -1, cv2.LINE_AA)
        cv2.circle(original, (width - 8, y), 6, (255, 143, 76), -1, cv2.LINE_AA)

        crop = engine.patch(original, region, tick / 24)
        processed = compose(original, region, crop, feather=8)
        for panel in (original, processed):
            cv2.rectangle(panel, (region.x0, region.y0), (region.x1 - 1, region.y1 - 1), (103, 133, 125), 1)
        canvas[32:32 + height, 12:12 + width] = original
        canvas[32:32 + height, 24 + width:24 + 2 * width] = processed
        frames.append(Image.fromarray(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)))

    frames[0].save(output, save_all=True, append_images=frames[1:], duration=42, loop=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Ruta del GIF de salida.")
    make_demo(parser.parse_args().output)
