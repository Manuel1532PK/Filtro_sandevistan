"""Genera una comparación animada del efecto con una figura original."""

import argparse
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from gesture_filters.compositor import compose
from gesture_filters.config import GestureConfig
from gesture_filters.effects.engine import EffectEngine
from gesture_filters.effects.green import LIVE_TRAILS
from gesture_filters.roi import ROI, ROIController
from gesture_filters.selection import selection_image

WIDTH, HEIGHT = 360, 216
REGION = ROI(30, 17, 330, 192)


def demonstration_frame(tick):
    frame = np.full((HEIGHT, WIDTH, 3), (33, 43, 56), dtype=np.uint8)
    for x in range(0, WIDTH, 24):
        cv2.line(frame, (x, 0), (x, HEIGHT), (51, 60, 75))
    for y in range(0, HEIGHT, 24):
        cv2.line(frame, (0, y), (WIDTH, y), (51, 60, 75))
    cv2.line(frame, (0, 185), (WIDTH, 185), (90, 100, 113))
    cv2.rectangle(frame, (46, 38), (126, 155), (94, 81, 61), -1)
    cv2.rectangle(frame, (51, 43), (121, 150), (63, 61, 51), -1)
    for level in (72, 106, 140):
        cv2.line(frame, (47, level), (125, level), (144, 119, 94), 3)
        for book in range(4):
            x = 58 + book * 13
            cv2.rectangle(frame, (x, level - 17 - (book % 2) * 4), (x + 9, level - 2),
                          (91 + book * 14, 68 + book * 11, 142 - book * 16), -1)
    cv2.ellipse(frame, (286, 112), (23, 33), 23, 0, 360, (72, 122, 89), -1)
    cv2.ellipse(frame, (309, 120), (15, 29), -28, 0, 360, (88, 143, 108), -1)
    cv2.rectangle(frame, (280, 139), (310, 179), (80, 128, 177), -1)
    mask = np.zeros(frame.shape[:2], dtype=np.uint8)

    x = 67 + round(225 * (1.0 - abs((tick % 70) - 35) / 35))
    phase = tick * 0.43
    step = round(27 * np.sin(phase))
    for target, colors in (
        (frame, ((143, 173, 198), (117, 142, 183), (80, 196, 250), (136, 219, 255), (140, 197, 236))),
        (mask, (255,) * 5),
    ):
        for index, foot in enumerate((x - step, x + step)):
            knee = (x + (foot - x) // 2, 153)
            cv2.line(target, (x, 125), knee, colors[index], 10, cv2.LINE_AA)
            cv2.line(target, knee, (foot, 177), colors[index], 9, cv2.LINE_AA)
            cv2.line(target, (foot - 3, 180), (foot + 9, 180), colors[index], 5, cv2.LINE_AA)
        cv2.ellipse(target, (x, 105), (14, 25), 8, 0, 360, colors[2], -1, cv2.LINE_AA)
        cv2.line(target, (x - 5, 92), (x + step // 2, 121), colors[3], 7, cv2.LINE_AA)
        cv2.circle(target, (x + 2, 69), 12, colors[4], -1, cv2.LINE_AA)
    return frame, mask


def make_demo(output: Path) -> None:
    engine = EffectEngine("sandevistan", replace(LIVE_TRAILS, copies=12))
    controller = ROIController(GestureConfig(activation_seconds=0, lock_seconds=8.0))
    canvas = np.full((HEIGHT + 60, WIDTH * 2 + 36, 3), (28, 22, 18), dtype=np.uint8)
    for x, label in ((12, "Toma original"), (WIDTH + 24, "Cuadro fijo / 12 siluetas")):
        cv2.putText(canvas, label, (x, 24), cv2.FONT_HERSHEY_DUPLEX, 0.54, (233, 239, 251), 1, cv2.LINE_AA)
    frames = []
    for tick in range(216):
        timestamp = tick / 24
        original, mask = demonstration_frame(tick)
        region = controller.update(REGION if tick == 8 else None, timestamp, original.shape)
        crop = engine.patch(original, region, timestamp, mask)
        remaining = controller.remaining(timestamp)
        rendered = compose(original, region, crop, intensity=min(1.0, remaining / 0.35), feather=3)
        rendered = selection_image(rendered, controller.selection, confirmed=controller.selection is not None)
        canvas[34:34 + HEIGHT, 12:12 + WIDTH] = original
        canvas[34:34 + HEIGHT, WIDTH + 24:WIDTH * 2 + 24] = rendered
        canvas[HEIGHT + 37:] = (28, 22, 18)
        label = f"Efecto activo   {remaining:.1f} s" if remaining else "Seleccion fija" if controller.selection else "Listo"
        cv2.putText(canvas, label, (WIDTH + 24, HEIGHT + 52), cv2.FONT_HERSHEY_DUPLEX,
                    0.44, (148, 230, 205), 1, cv2.LINE_AA)
        frames.append(Image.fromarray(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)))
    frames[0].save(output, save_all=True, append_images=frames[1:], duration=42, loop=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Ruta del GIF de salida.")
    make_demo(parser.parse_args().output)
