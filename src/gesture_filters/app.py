"""Captura y procesa video local con Filvistan."""

import argparse
from contextlib import nullcontext
import csv
from math import isfinite
from pathlib import Path
from time import perf_counter

import cv2

from gesture_filters.camera import BACKENDS, open_capture, read_mirrored, video_timestamp
from gesture_filters.config import GestureConfig
from gesture_filters.effects.green import LIVE_TRAILS
from gesture_filters.effects.registry import EFFECTS
from gesture_filters.effects.sandevistan import TrailConfig
from gesture_filters.pipeline import FrameProcessor
from gesture_filters.segmentation import PersonSegmenter
from gesture_filters.face_tracking import FaceTracker
from gesture_filters.tracking import DEFAULT_MODEL, HandTracker

WINDOW = "Filvistan"
LOG_FIELDS = ("t_ms", "estado", "manos", "x0", "y0", "x1", "y1")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--backend", choices=BACKENDS, default="dshow")
    parser.add_argument("--video", type=Path, help="Usar un video local como entrada.")
    parser.add_argument("--seconds", type=float, help="Límite de tiempo de la sesión.")
    parser.add_argument("--headless", action="store_true", help="Ejecutar sin ventana.")
    parser.add_argument("--viewer-only", action="store_true", help="Mostrar solo la captura y los FPS.")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--tracking-size", type=int, default=0, help="Lado mayor para detección, 0 usa la imagen completa.")
    parser.add_argument("--debug", action="store_true", help="Mostrar puntos de las manos al iniciar.")
    parser.add_argument("--profile", action="store_true", help="Mostrar tiempos por etapa al terminar.")
    parser.add_argument("--gesture-log", type=Path, help="Crear un CSV de tiempos y coordenadas, sin imágenes.")
    parser.add_argument("--effect", choices=EFFECTS, default="sandevistan")
    parser.add_argument("--palette", choices=("neon", "roja"), default="neon")
    parser.add_argument("--intensity", type=float, default=1.0, help="Mezcla del efecto entre 0 y 1.")
    parser.add_argument("--feather", type=int, default=8, help="Ancho en píxeles del borde suave interior.")
    parser.add_argument("--rgb-shift", type=int, default=3, help="Desplazamiento cromático entre 0 y 12 px.")
    parser.add_argument("--tint", type=float, default=1.0, help="Intensidad de la progresión de color entre 0 y 2.")
    parser.add_argument("--trail-ms", type=float, default=5000, help="Vida de cada silueta en milisegundos (máximo 5000).")
    parser.add_argument("--effect-seconds", type=int, default=5, help="Segundos de efecto por activación (1 a 60).")
    parser.add_argument("--silhouettes", type=int, default=LIVE_TRAILS.copies, help="Siluetas simultáneas de 1 a 20.")
    parser.add_argument("--activation-ms", type=float, default=350)
    parser.add_argument("--loss-ms", type=float, default=250)
    parser.add_argument("--smoothing", type=float, default=0.35)
    parser.add_argument("--min-roi", type=int, default=80, help="Lado mínimo de la región a 640x480.")
    args = parser.parse_args(argv)
    if args.camera < 0:
        parser.error("--camera debe ser no negativo.")
    if args.seconds is not None and (not isfinite(args.seconds) or args.seconds <= 0):
        parser.error("--seconds debe ser positivo y finito.")
    if args.tracking_size != 0 and args.tracking_size < 128:
        parser.error("--tracking-size debe ser 0 o un valor de al menos 128.")
    if not 0 <= args.intensity <= 1 or not 0 <= args.tint <= 2:
        parser.error("--intensity debe estar entre 0 y 1 y --tint entre 0 y 2.")
    if not 0 <= args.rgb_shift <= 12 or args.feather < 0:
        parser.error("--rgb-shift debe estar entre 0 y 12 y --feather debe ser no negativo.")
    if not 1 <= args.effect_seconds <= 60:
        parser.error("--effect-seconds debe estar entre 1 y 60.")
    if not 1 <= args.silhouettes <= LIVE_TRAILS.copies:
        parser.error("--silhouettes debe estar entre 1 y 20.")
    if not 700 <= args.trail_ms <= 5000:
        parser.error("--trail-ms debe estar entre 700 y 5000.")
    if not 0 <= args.activation_ms < float("inf") or not 0 <= args.loss_ms < float("inf"):
        parser.error("Los tiempos del gesto deben ser no negativos y finitos.")
    if not 0 < args.smoothing <= 1 or args.min_roi < 1:
        parser.error("--smoothing debe ser mayor que 0 y como máximo 1 y --min-roi debe ser positivo.")
    return parser, args


def run_session(args, capture, source, tracker, log_file, segmenter=None, face_tracker=None) -> None:
    config = GestureConfig(
        min_size_at_480p=args.min_roi,
        activation_seconds=args.activation_ms / 1000,
        loss_seconds=args.loss_ms / 1000,
        smoothing=args.smoothing,
        lock_seconds=args.effect_seconds,
        expansion=1.25,
    )
    trails = TrailConfig(duration=args.trail_ms / 1000, copies=args.silhouettes, rgb_shift=args.rgb_shift, tint_strength=args.tint)
    processor = FrameProcessor(args.effect, config, trails, args.feather, segmenter, face_tracker)
    processor.select(args.effect, palette=args.palette)
    metrics = processor.metrics
    source_fps = capture.get(cv2.CAP_PROP_FPS)
    if not isfinite(source_fps) or source_fps <= 0:
        source_fps = 30.0

    log = None if log_file is None else csv.writer(log_file)
    if log is not None:
        log.writerow(LOG_FIELDS)

    intensity, debug = args.intensity, args.debug
    first_timestamp = None
    last_timestamp = -1.0
    last_title = 0.0
    start = perf_counter()
    while True:
        before_capture = perf_counter()
        frame = read_mirrored(capture, source)
        if frame is None:
            break
        captured = perf_counter()
        timestamp = captured if args.video is None else video_timestamp(capture, last_timestamp, source_fps)
        if first_timestamp is None:
            first_timestamp = timestamp
        last_timestamp = timestamp

        result = processor.process(frame, timestamp, tracker, before_capture, captured, intensity)
        composed = perf_counter()

        if log is not None:
            bounds = result.region.bounds if result.region is not None else ("", "", "", "")
            log.writerow((f"{(timestamp - first_timestamp) * 1000:.1f}", processor.controller.state.value, len(result.hands), *bounds))
        if not args.headless:
            cv2.imshow(WINDOW, result.preview(debug))
            wait = 1
            if args.video is not None:
                wait = max(1, round(1000 / source_fps - 1000 * (perf_counter() - before_capture)))
            key = cv2.waitKey(wait) & 0xFF
            if key == 27 or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            if not args.viewer_only:
                if key == ord("1"):
                    processor.select("sandevistan")
                elif key == ord("2"):
                    processor.select("gris")
                elif key == ord("3"):
                    processor.select("cyberpsychosis")
                elif key == ord("p"):
                    processor.select(processor.engine.name, palette="roja" if processor.palette == "neon" else "neon")
                elif key in (ord("+"), ord("=")):
                    intensity = round(min(1.0, intensity + 0.1), 2)
                elif key in (ord("-"), ord("_")):
                    intensity = round(max(0.0, intensity - 0.1), 2)
                elif key in (ord("r"), ord("R")):
                    processor.clear_selection()
                elif key in (ord("d"), ord("D")):
                    debug = not debug
            if composed - last_title >= 0.25:
                fps = metrics.frames / (composed - start)
                status = f"{WINDOW} | {fps:.1f} FPS"
                if not args.viewer_only:
                    status += f" | {processor.engine.name} {intensity:.0%} | {processor.controller.state.value}"
                cv2.setWindowTitle(WINDOW, status)
                last_title = composed
        if args.seconds is not None and perf_counter() - start >= args.seconds:
            break

    if metrics.frames == 0:
        raise RuntimeError("La fuente de video no entregó imágenes.")
    elapsed = perf_counter() - start
    height, width = processor.shape[:2]
    print(f"{width}x{height}, {metrics.frames} frames en {elapsed:.2f} s, {metrics.frames / elapsed:.2f} FPS.")
    if not args.viewer_only:
        print(f"Dos manos en {metrics.two_hands} frames. Región activa en {metrics.active}.")
    if args.profile:
        print(*metrics.details(), sep="\n")


def main(argv=None) -> int:
    parser, args = parse_args(argv)
    cv2.setNumThreads(1)
    source = args.camera if args.video is None else args.video
    tracker = nullcontext() if args.viewer_only else HandTracker(args.model, args.tracking_size)
    window_open = False
    try:
        segmentation = nullcontext() if args.viewer_only else PersonSegmenter()
        with open_capture(source, args.backend) as capture, tracker as hands, segmentation as segmenter, FaceTracker() as face_tracker:
            if not args.headless:
                cv2.namedWindow(WINDOW)
                window_open = True
                if not args.viewer_only:
                    print("1 Sandevistan | 2 Gris | +/- Intensidad | D Depuración | R Redefinir cuadro | Esc Salir")
            log = nullcontext() if args.gesture_log is None else args.gesture_log.open(
                "x", encoding="utf-8", newline=""
            )
            with log as log_file:
                run_session(args, capture, source, hands, log_file, segmenter, face_tracker)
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
