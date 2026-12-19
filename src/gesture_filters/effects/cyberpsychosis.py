"""Ecos de ojos y contornos cromáticos animados dentro de la selección."""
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


def colored_lines(image, mask, color, strength, glow=True):
    if strength <= 0:
        return image
    if glow:
        halo = cv2.GaussianBlur(mask, (9, 9), 2)
        glow_matrix = np.asarray(color, dtype=np.float32).reshape(3, 1) * (.65 * strength / 255)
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

    def apply(self, frame, history, roi, timestamp, *, face=None, palette="neon", options=CyberOptions()):
        if palette != self.palette:
            self.reset()
            self.palette = palette
        if self.last_timestamp is not None:
            self.phase += max(0.0, timestamp - self.last_timestamp) * options.speed
        self.last_timestamp = timestamp
        phase = self.phase
        shadow, eyes, accent, secondary = PALETTES[palette]
        crop = frame[roi.slices]
        full_height, full_width = crop.shape[:2]
        scale = min(1.0, 320 / max(full_width, full_height))
        width, height = max(1, round(full_width * scale)), max(1, round(full_height * scale))
        crop = cv2.resize(crop, (width, height)) if scale < 1 else crop
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        light = (gray.astype(np.float32) / 255)[..., None]
        grade = np.asarray(shadow) * (1 - light) + np.asarray(eyes) * light * .60
        result = cv2.addWeighted(crop, .28, grade.astype(np.uint8), .72, 0)

        edges = cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 0), 38, 90)
        edges = cv2.dilate(edges, np.ones((2, 2), np.uint8))
        offset = 1.5 + 1.3 * sin(phase * 2.4)
        displaced = cv2.warpAffine(edges, np.float32([[1, 0, offset], [0, 1, -offset]]), (width, height))
        result = colored_lines(result, displaced, secondary, (.38 + .12 * sin(phase * 2)) * options.contours)
        result = colored_lines(result, edges, accent, .76 * options.contours)

        if face is not None:
            local = (np.asarray(face, dtype=np.float32) - (roi.x0, roi.y0)) * scale
            center = local[[33, 263]].mean(axis=0)
            if 0 <= center[0] < width and 0 <= center[1] < height:
                self.points = local if self.points is None else .65 * local + .35 * self.points
                self.last_seen = timestamp
        fade = max(0., 1 - (timestamp - self.last_seen) / .28) if self.last_seen is not None else 0.
        if self.points is None or fade <= 0:
            self.points = None
            self.last_seen = None
            return cv2.resize(result, (full_width, full_height))

        points = np.rint(self.points).astype(np.int32)
        distance = max(4., float(np.linalg.norm(self.points[33] - self.points[263])))
        eye_mask = np.zeros((height, width), np.uint8)
        for eye in EYES:
            polygon = points[eye]
            center = polygon.mean(axis=0)
            polygon = np.rint(center + (polygon - center) * 1.15).astype(np.int32)
            cv2.fillConvexPoly(eye_mask, polygon, 255, cv2.LINE_AA)
        eye_light = np.clip(.08 + light * 1.45, 0, 1)
        eye_layer = np.clip(eye_light * np.asarray(eyes) * 1.12, 0, 255).astype(np.uint8)
        eye_layer = cv2.addWeighted(eye_layer, .86, crop, .14, 0)
        center = self.points[[33, 263]].mean(axis=0)

        # Cada eco sigue una órbita suave, con escala y brillo independientes.
        echoes = (
            (-1, .54, .91, accent, 0.0),
            (1, .43, .86, secondary, 2.1),
            (-1, .34, .70, eyes, 4.0),
            (1, .30, .68, accent, 1.1),
            (-1, .63, .60, secondary, 3.2),
            (1, .65, .58, eyes, 5.3),
        )
        for direction, reach, opacity, color, delay in echoes[:options.echoes]:
            angle = phase * 2.7 + delay
            dx = direction * distance * reach + distance * .16 * sin(angle)
            dy = distance * (.24 * sin(angle + .7) + direction * .15)
            zoom = 1.12 + .12 * sin(angle + .3)
            matrix = cv2.getRotationMatrix2D(tuple(center), 3.5 * sin(angle), zoom)
            matrix[:, 2] += (dx, dy)
            shifted = cv2.warpAffine(eye_layer, matrix, (width, height))
            mask = cv2.warpAffine(eye_mask, matrix, (width, height))
            alpha = cv2.GaussianBlur(mask, (3, 3), 0).astype(np.float32) * (opacity * fade / 255)
            result = cv2.blendLinear(shifted, result, alpha, 1 - alpha)
            rim = cv2.morphologyEx(mask, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
            result = colored_lines(result, rim, color, .83 * fade * options.contours)
            contour = points[OVAL] + (round(dx * .60), round(dy * .60))
            outline = np.zeros_like(mask)
            cv2.polylines(outline, [contour.astype(np.int32)], True, 255, 2, cv2.LINE_AA)
            result = colored_lines(result, outline, color, opacity * fade * options.contours)

        alpha = cv2.GaussianBlur(eye_mask, (3, 3), 0).astype(np.float32) * (.96 * fade / 255)
        final = cv2.blendLinear(eye_layer, result, alpha, 1 - alpha)
        return cv2.resize(final, (full_width, full_height))
