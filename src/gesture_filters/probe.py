"""Diagnóstico de cámara y detección de manos para la fase de viabilidad."""

import argparse
from math import isfinite
from pathlib import Path
from time import monotonic, monotonic_ns

import cv2
import mediapipe as mp
import numpy as np

WINDOW = "Filtro Sandevistan - Viabilidad (Esc para salir)"
BACKENDS = {"dshow": cv2.CAP_DSHOW, "msmf": cv2.CAP_MSMF}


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


def probe_image(model_path: Path, image_path: Path) -> None:
    frame = cv2.imdecode(np.frombuffer(image_path.read_bytes(), dtype=np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        raise ValueError(f"No se pudo decodificar la imagen {image_path}.")
    with create_detector(model_path, mp.tasks.vision.RunningMode.IMAGE) as detector:
        hands = detector.detect(to_mp_image(frame)).hand_landmarks
    height, width = frame.shape[:2]
    counts = ", ".join(str(len(hand)) for hand in hands) or "ninguno"
    print(f"Imagen {width}x{height}, manos detectadas: {len(hands)}, puntos por mano: {counts}.")


def probe_camera(model_path: Path, camera_index: int, backend: str, seconds: float) -> None:
    with create_detector(model_path, mp.tasks.vision.RunningMode.VIDEO) as detector:
        camera = cv2.VideoCapture(camera_index, BACKENDS[backend])
        window_open = False
        try:
            if not camera.isOpened():
                raise RuntimeError(
                    f"No se pudo abrir la cámara {camera_index} con {backend}. "
                    "Comprueba que esté habilitada y disponible, o cambia --camera o --backend."
                )

            camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            camera.set(cv2.CAP_PROP_FPS, 30)
            print("Prepara ambas manos frente a la cámara. Pulsa Espacio para medir o Esc para salir.")
            print("La imagen se procesa en memoria y no se guarda ni se transmite.")

            cv2.namedWindow(WINDOW)
            window_open = True
            start = None
            frames = 0
            two_hands = 0
            timestamp_ms = -1
            while True:
                ok, frame = camera.read()
                if not ok or frame is None:
                    raise RuntimeError("La cámara dejó de entregar imágenes.")
                frame = cv2.flip(frame, 1)
                timestamp_ms = max(timestamp_ms + 1, monotonic_ns() // 1_000_000)
                hands = detector.detect_for_video(to_mp_image(frame), timestamp_ms).hand_landmarks
                height, width = frame.shape[:2]
                now = monotonic()
                if start is None:
                    status = f"Manos: {len(hands)}/2 | Espacio para iniciar"
                else:
                    elapsed = now - start
                    frames += 1
                    two_hands += len(hands) == 2
                    status = f"Manos: {len(hands)}/2 | {elapsed:.1f}/{seconds:g} s"

                cv2.putText(frame, status, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (80, 255, 100), 2)
                cv2.imshow(WINDOW, frame)
                key = cv2.waitKey(1) & 0xFF
                if key == 27 or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                    print("Prueba cancelada antes de completar la medición.")
                    return
                if start is None and key == ord(" "):
                    start = monotonic()
                elif start is not None and elapsed >= seconds:
                    print(
                        f"Cámara {width}x{height} ({camera.getBackendName()}), "
                        f"{elapsed:.2f} s, {frames} frames, {frames / elapsed:.2f} FPS, "
                        f"dos manos en {two_hands}/{frames} frames."
                    )
                    return
        finally:
            camera.release()
            if window_open:
                cv2.destroyAllWindows()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=Path("assets/hand_landmarker.task"))
    parser.add_argument("--image", type=Path, help="Usa una imagen local en lugar de la cámara.")
    parser.add_argument("--camera", type=int, default=0, help="Índice de la cámara (por defecto, 0).")
    parser.add_argument("--backend", choices=BACKENDS, default="dshow")
    parser.add_argument("--seconds", type=float, default=60.0, help="Duración de la medición.")
    args = parser.parse_args()
    if not isfinite(args.seconds) or args.seconds <= 0 or args.camera < 0:
        parser.error("--seconds debe ser positivo y finito y --camera debe ser un índice no negativo.")
    try:
        if args.image is None:
            probe_camera(args.model, args.camera, args.backend, args.seconds)
        else:
            probe_image(args.model, args.image)
    except (OSError, RuntimeError, ValueError, cv2.error) as exc:
        parser.exit(1, f"Error de viabilidad: {exc}\n")
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
