"""Color, contornos y ecos faciales recortados al cuadro."""
from math import sin

import cv2
import numpy as np

PALETTES = {
    "neon": ((37, 15, 10), (226, 217, 94), (225, 42, 231), (50, 230, 100)),
    "roja": ((27, 25, 29), (190, 196, 229), (48, 48, 248), (72, 82, 192)),
}
EYES = ([33, 160, 158, 133, 153, 144], [362, 385, 387, 263, 373, 380])
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]


class Cyberpsychosis:
    def __init__(self):
        self.palette = "neon"
        self.reset()

    def reset(self):
        self.points = None
        self.last_seen = None

    def apply(self, frame, history, roi, timestamp, *, face=None, palette="neon"):
        if palette != self.palette:
            self.reset()
            self.palette = palette
        shadow, eyes, accent, secondary = PALETTES[palette]
        crop = frame[roi.slices]
        full_height, full_width = crop.shape[:2]
        scale = min(1.0, 320 / max(full_width, full_height))
        width, height = max(1, round(full_width * scale)), max(1, round(full_height * scale))
        crop = cv2.resize(crop, (width, height)) if scale < 1 else crop
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        light = np.clip(gray.astype(np.float32) / 255, 0, 1)[..., None]
        grade = np.asarray(shadow) * (1 - light) + np.asarray(eyes) * light * .78
        result = cv2.addWeighted(crop, .35, grade.astype(np.uint8), .65, 0)
        edges = cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 0), 48, 110)
        result[edges != 0] = cv2.addWeighted(result, .34, np.full_like(result, accent), .66, 0)[edges != 0]

        if face is not None:
            local = (np.asarray(face, dtype=np.float32) - (roi.x0, roi.y0)) * scale
            center = local[[33, 263]].mean(axis=0)
            if 0 <= center[0] < width and 0 <= center[1] < height:
                self.points = local if self.points is None else .65 * local + .35 * self.points
                self.last_seen = timestamp
            else:
                self.reset()
        if self.points is None:
            return cv2.resize(result, (full_width, full_height))
        fade = max(0., 1 - (timestamp - self.last_seen) / .22)
        if fade <= 0:
            self.reset()
            return cv2.resize(result, (full_width, full_height))

        points = np.rint(self.points).astype(np.int32)
        distance = max(4., float(np.linalg.norm(self.points[33] - self.points[263])))
        mask = np.zeros((height, width), np.uint8)
        for eye in EYES:
            cv2.fillConvexPoly(mask, points[eye], 255, cv2.LINE_AA)
        # Las copias contienen la textura real de los ojos, con un tinte luminoso.
        eye_layer = cv2.addWeighted(crop, .38, np.full_like(crop, eyes), .62, 0)
        pulse = 1 + .08 * sin(timestamp * 4)
        for direction, opacity in ((-1, .66), (1, .42)):
            dx, dy = direction * distance * .27 * pulse, direction * distance * .13
            matrix = np.float32([[1, 0, dx], [0, 1, dy]])
            shifted = cv2.warpAffine(eye_layer, matrix, (width, height))
            alpha = cv2.warpAffine(mask, matrix, (width, height))
            alpha = cv2.GaussianBlur(alpha, (5, 5), 0).astype(np.float32)[..., None] * (opacity * fade / 255)
            result = np.rint(result + alpha * (shifted.astype(np.float32) - result)).astype(np.uint8)
            contour = points[OVAL] + (round(dx * .65), round(dy * .65))
            layer = result.copy()
            cv2.polylines(layer, [contour.astype(np.int32)], True, accent if direction < 0 else secondary, 2, cv2.LINE_AA)
            result = cv2.addWeighted(result, 1 - .65 * fade, layer, .65 * fade, 0)
        alpha = cv2.GaussianBlur(mask, (3, 3), 0).astype(np.float32)[..., None] * (.82 * fade / 255)
        final = np.rint(result + alpha * (eye_layer.astype(np.float32) - result)).astype(np.uint8)
        return cv2.resize(final, (full_width, full_height))
