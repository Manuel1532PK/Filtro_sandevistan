"""Visor local para Filtro Sandevistan."""

import argparse
from math import isfinite
from pathlib import Path
from time import monotonic

import cv2

from gesture_filters.camera import BACKENDS, open_capture, read_mirrored

from gesture_filters.tracking import DEFAULT_MODEL, HandTracker, draw_landmarks

from gesture_filters.config import GestureConfig
from gesture_filters.gestures import recognize_rectangle
from gesture_filters.roi import ROIController

from gesture_filters.compositor import compose
from gesture_filters.effects.registry import create_effect

WINDOW = "Filtro Sandevistan"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--backend", choices=BACKENDS, default="dshow")
    parser.add_argument("--video", type=Path, help="Usar un video local como entrada.")
    parser.add_argument("--seconds", type=float, help="Detener la sesión después de este tiempo.")
    parser.add_argument("--headless", action="store_true", help="Ejecutar sin ventana.")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()
    if args.camera < 0:
        parser.error("--camera debe ser no negativo.")
    if args.seconds is not None and (not isfinite(args.seconds) or args.seconds <= 0):
        parser.error("--seconds debe ser positivo y finito.")

    source = args.camera if args.video is None else args.video
    config = GestureConfig()
    controller = ROIController(config)
    effect = create_effect("gris")
    count = 0
    window_open = False
    try:
        with open_capture(source, args.backend) as capture, HandTracker(args.model) as tracker:
            start = monotonic()
            if not args.headless:
                cv2.namedWindow(WINDOW)
                window_open = True
            while (frame := read_mirrored(capture, source)) is not None:
                hands = tracker.detect(frame, monotonic())
                candidate = recognize_rectangle(hands, frame.shape, config)
                roi = controller.update(candidate, monotonic(), frame.shape)
                if roi is not None:
                    crop = effect.apply(frame, (), roi, monotonic())
                    frame = compose(frame, roi, crop)
                if args.debug and not args.headless:
                    draw_landmarks(frame, hands)
                    if roi is not None:
                        cv2.rectangle(frame, (roi.x0, roi.y0), (roi.x1 - 1, roi.y1 - 1), (0, 225, 255), 1)
                frame_size = frame.shape[:2]
                count += 1
                elapsed = monotonic() - start
                if not args.headless:
                    cv2.putText(frame, f"{count / elapsed:.1f} FPS", (12, 28),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (80, 255, 100), 2)
                    cv2.imshow(WINDOW, frame)
                    if cv2.waitKey(1) & 0xFF == 27 or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                        break
                if args.seconds is not None and elapsed >= args.seconds:
                    break
        if not count:
            raise RuntimeError("La fuente de video no entregó imágenes.")
        height, width = frame_size
        print(f"{width}x{height}, {count} frames, {count / (monotonic() - start):.2f} FPS.")
    except (OSError, RuntimeError, cv2.error) as exc:
        parser.exit(1, f"Error de ejecución: {exc}\n")
    except KeyboardInterrupt:
        return 130
    finally:
        if window_open:
            cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
