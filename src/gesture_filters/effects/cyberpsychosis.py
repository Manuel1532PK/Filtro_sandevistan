"""Ecos oculares fotográficos y reflejos cromáticos localizados."""
from collections import deque
from dataclasses import dataclass
from math import sin

import cv2
import numpy as np
from gesture_filters.config import CyberOptions

PALETTES = {
    "neon": ((47, 12, 13), (252, 240, 66), (238, 30, 250), (51, 253, 115)),
    "roja": ((20, 18, 20), (220, 225, 246), (38, 32, 255), (76, 100, 218)),
}
EYES = ([33, 160, 158, 133, 153, 144], [362, 385, 387, 263, 373, 380])
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]


@dataclass
class EyeSample:
    timestamp: float
    image: np.ndarray
    mask: np.ndarray
    edges: np.ndarray
    center: np.ndarray
    distance: float


def colored_lines(image, mask, color, strength):
    if strength <= 0:
        return image
    halo = cv2.GaussianBlur(mask, (7, 7), 1.7)
    glow_matrix = np.asarray(color, dtype=np.float32).reshape(3, 1) * (.42 * strength / 255)
    image = cv2.add(image, cv2.transform(halo, glow_matrix))
    alpha = mask.astype(np.float32) * (strength / 255)
    return cv2.blendLinear(np.full_like(image, color), image, alpha, 1 - alpha)


class Cyberpsychosis:
    def __init__(self):
        self.palette = "neon"
        self.reset()

    def reset(self):
        self.points = None
        self.last_seen = None
        self.last_timestamp = None
        self.phase = 0.0
        self.samples = deque(maxlen=80)

    def _remember(self, image, edges, timestamp, landmarks):
        points = np.rint(landmarks).astype(np.int32)
        mask = np.zeros(image.shape[:2], np.uint8)
        for eye in EYES:
            polygon = points[eye]
            center = polygon.mean(axis=0)
            polygon = np.rint(center + (polygon - center) * (1.48, 1.85)).astype(np.int32)
            cv2.fillConvexPoly(mask, polygon, 255, cv2.LINE_AA)
        mask = cv2.GaussianBlur(mask, (7, 7), 1.8)
        oval = np.zeros_like(mask)
        cv2.fillPoly(oval, [points[OVAL]], 255)
        face_edges = cv2.bitwise_and(edges, oval)
        center = landmarks[[33, 263]].mean(axis=0)
        distance = max(4., float(np.linalg.norm(landmarks[33] - landmarks[263])))
        sample = EyeSample(timestamp, image.copy(), mask, face_edges, center, distance)
        if not self.samples or timestamp - self.samples[-1].timestamp >= .065:
            self.samples.append(sample)
        return sample

    def apply(self, frame, history, roi, timestamp, *, face=None, palette="neon", options=CyberOptions()):
        if palette != self.palette:
            self.reset()
            self.palette = palette
        if self.last_timestamp is not None:
            self.phase += max(0., timestamp - self.last_timestamp) * options.speed
        self.last_timestamp = timestamp
        shadow, eyes, accent, secondary = PALETTES[palette]
        original = frame[roi.slices]
        full_height, full_width = original.shape[:2]
        scale = min(1.0, 320 / max(full_width, full_height))
        width, height = max(1, round(full_width * scale)), max(1, round(full_height * scale))
        crop = cv2.resize(original, (width, height)) if scale < 1 else original
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        light = (gray.astype(np.float32) / 255)[..., None]
        grade = np.asarray(shadow) * (1 - light) + np.asarray(eyes) * light * .70
        result = cv2.addWeighted(crop, .76, grade.astype(np.uint8), .24, 0)

        edges = cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 0), 62, 135)
        offset = 1.0 + .55 * sin(self.phase * 1.5)
        displaced = cv2.warpAffine(edges, np.float32([[1, 0, offset], [0, 1, -offset]]), (width, height))
        result = colored_lines(result, displaced, secondary, .10 * options.contours)
        result = colored_lines(result, edges, accent, .18 * options.contours)

        current = None
        if face is not None:
            local = (np.asarray(face, dtype=np.float32) - (roi.x0, roi.y0)) * scale
            center = local[[33, 263]].mean(axis=0)
            if 0 <= center[0] < width and 0 <= center[1] < height:
                self.points = local if self.points is None else .65 * local + .35 * self.points
                self.last_seen = timestamp
                current = self._remember(crop, edges, timestamp, local)

        while self.samples and timestamp - self.samples[0].timestamp >= options.trail_seconds - 1e-9:
            self.samples.popleft()

        fade = max(0., 1 - (timestamp - self.last_seen) / .28) if self.last_seen is not None else 0.
        if fade <= 0:
            self.points = None
            self.last_seen = None
            self.samples.clear()
        elif self.samples:
            anchor = current if current is not None else self.samples[-1]
            echoes = (
                (-1, .34, .87, accent, 0.0), (1, .30, .81, secondary, 2.1),
                (-1, .42, .69, eyes, 4.0), (1, .39, .62, accent, 1.1),
                (-1, .53, .52, secondary, 3.2), (1, .50, .46, eyes, 5.3),
            )
            # Las copias usan textura de fotogramas anteriores y siguen al rostro.
            for index, (direction, reach, opacity, color, delay) in reversed(list(enumerate(echoes[:options.echoes]))):
                age_fraction = .85 if options.echoes == 1 else .15 + .70 * index / (options.echoes - 1)
                target_time = timestamp - age_fraction * options.trail_seconds
                sample = min(self.samples, key=lambda item: abs(item.timestamp - target_time))
                angle = self.phase * 1.85 + delay
                displacement = anchor.center - sample.center
                motion = min(1., float(np.linalg.norm(displacement)) / max(3., anchor.distance * .30))
                # Con movimiento, los ecos permanecen en posiciones históricas.
                # En reposo, se separan suavemente de los ojos actuales.
                history_weight = motion * min(1.0, options.displacement)
                drift = anchor.distance * (1 - .78 * motion) * options.displacement
                dx = direction * drift * reach + drift * .075 * sin(angle)
                dy = drift * (.12 * sin(angle + .7) + direction * .065)
                ratio = 1 + (np.clip(anchor.distance / sample.distance, .75, 1.35) - 1) * (1 - motion)
                matrix = cv2.getRotationMatrix2D(tuple(sample.center), 1.25 * sin(angle) * options.displacement, ratio)
                matrix[:, 2] += displacement * (1 - history_weight) + (dx, dy)
                shifted = cv2.warpAffine(sample.image, matrix, (width, height))
                sample_gray = cv2.cvtColor(shifted, cv2.COLOR_BGR2GRAY)
                tint = cv2.transform(sample_gray, np.asarray(color, dtype=np.float32).reshape(3, 1) / 255)
                shifted = cv2.addWeighted(shifted, .69, tint, .31, 0)
                mask = cv2.warpAffine(sample.mask, matrix, (width, height))
                age = max(0., timestamp - sample.timestamp)
                age_fade = max(0., 1.0 - age / options.trail_seconds) ** .55
                alpha = mask.astype(np.float32) * (opacity * fade * age_fade / 255)
                result = cv2.blendLinear(shifted, result, alpha, 1 - alpha)
                outline = cv2.warpAffine(sample.edges, matrix, (width, height))
                eye_edges = cv2.bitwise_and(sample.edges, sample.mask)
                eye_edges = cv2.warpAffine(eye_edges, matrix, (width, height))
                rim = cv2.morphologyEx(cv2.compare(mask, 110, cv2.CMP_GT), cv2.MORPH_GRADIENT,
                                       np.ones((2, 2), np.uint8))
                enhanced = cv2.max(cv2.convertScaleAbs(outline, alpha=.43 / .92), eye_edges)
                enhanced = cv2.max(enhanced, cv2.convertScaleAbs(rim, alpha=.58))
                result = colored_lines(result, enhanced, color, .92 * opacity * fade * age_fade * options.contours)

            if current is not None:
                # Restaurar el ojo presente conserva iris, pestañas y expresión.
                alpha = current.mask.astype(np.float32) * (.9 / 255)
                result = cv2.blendLinear(crop, result, alpha, 1 - alpha)

        if scale == 1:
            return result
        # Aplicar solo la modificación del filtro, manteniendo la textura original.
        delta = cv2.subtract(result, crop, dtype=cv2.CV_16S)
        delta = cv2.resize(delta, (full_width, full_height), interpolation=cv2.INTER_LINEAR)
        return cv2.add(original, delta, dtype=cv2.CV_8U)
