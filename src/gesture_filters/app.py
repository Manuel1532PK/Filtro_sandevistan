"""Captura y procesa video local con Filtro Sandevistan."""

import argparse
from math import isfinite
from pathlib import Path
from time import monotonic

import cv2

from gesture_filters.camera import BACKENDS, open_capture, read_mirrored
from gesture_filters.compositor import compose
from gesture_filters.config import GestureConfig
from gesture_filters.effects.engine import EffectEngine
from gesture_filters.gestures import recognize_rectangle
from gesture_filters.metrics import FrameMetrics
from gesture_filters.roi import ROIController
from gesture_filters.tracking import DEFAULT_MODEL, HandTracker, draw_landmarks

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
    parser.add_argument("--profile", action="store_true", help="Mostrar tiempos por etapa al terminar.")
    args = parser.parse_args()
    if args.camera < 0:
        parser.error("--camera debe ser no negativo.")
    if args.seconds is not None and (not isfinite(args.seconds) or args.seconds <= 0):
        parser.error("--seconds debe ser positivo y finito.")

    source = args.camera if args.video is None else args.video
    config = GestureConfig()
    controller = ROIController(config)
    engine = EffectEngine("sandevistan")
    metrics = FrameMetrics()
    window_open = False
    last_shape = None
    last_timestamp = -1.0
    last_title = 0.0

    try:
        with open_capture(source, args.backend) as capture, HandTracker(args.model) as tracker:
            source_fps = capture.get(cv2.CAP_PROP_FPS)
            if not isfinite(source_fps) or source_fps <= 0:
                source_fps = 30.0
            if not args.headless:
                cv2.namedWindow(WINDOW)
                window_open = True
            start = monotonic()

            while True:
                before_capture = monotonic()
                frame = read_mirrored(capture, source)
                if frame is None:
                    break
                captured = monotonic()
                timestamp = captured
                if args.video is not None:
                    timestamp = capture.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
                    if not isfinite(timestamp) or timestamp <= last_timestamp:
                        timestamp = last_timestamp + 1.0 / source_fps
                last_timestamp = timestamp

                hands = tracker.detect(frame, timestamp)
                detected = monotonic()
                if frame.shape != last_shape:
                    controller.reset()
                    last_shape = frame.shape
                candidate = recognize_rectangle(hands, frame.shape, config)
                roi = controller.update(candidate, timestamp, frame.shape)
                recognized = monotonic()
                crop = engine.patch(frame, roi, timestamp)
                effected = monotonic()
                display = compose(frame, roi, crop)
                composed = monotonic()

                metrics.record(
                    (before_capture, captured, detected, recognized, effected, composed),
                    active=roi is not None, two_hands=len(hands) == 2,
                )
                if not args.headless:
                    if args.debug:
                        display = display.copy()
                        draw_landmarks(display, hands)
                        if roi is not None:
                            cv2.rectangle(display, (roi.x0, roi.y0), (roi.x1 - 1, roi.y1 - 1), (0, 225, 255), 1)
                    cv2.imshow(WINDOW, display)
                    wait = max(1, round(1000 / source_fps - 1000 * (monotonic() - before_capture))) if args.video else 1
                    if cv2.waitKey(wait) & 0xFF == 27 or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                        break
                    if composed - last_title >= 0.25:
                        cv2.setWindowTitle(WINDOW, f"{WINDOW} | {metrics.frames / (composed - start):.1f} FPS")
                        last_title = composed
                if args.seconds is not None and monotonic() - start >= args.seconds:
                    break

        if metrics.frames == 0:
            raise RuntimeError("La fuente de video no entregó imágenes.")
        height, width = last_shape[:2]
        elapsed = monotonic() - start
        print(f"{width}x{height}, {metrics.frames} frames en {elapsed:.2f} s, {metrics.frames / elapsed:.2f} FPS.")
        print(f"Dos manos en {metrics.two_hands} frames. Región activa en {metrics.active}.")
        if args.profile:
            print(*metrics.details(), sep="\n")
    except (OSError, RuntimeError, ValueError, cv2.error) as exc:
        parser.exit(1, f"Error de ejecución: {exc}\n")
    except KeyboardInterrupt:
        return 130
    finally:
        if window_open:
            cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
