"""Reconoce dos manos en L usando solo las coordenadas de sus puntos."""

import numpy as np

from gesture_filters.config import GestureConfig
from gesture_filters.roi import ROI


def unit(vector: np.ndarray) -> np.ndarray:
    length = np.linalg.norm(vector)
    return vector / length if length > 1e-6 else np.zeros_like(vector)


def joint_cosine(hand: np.ndarray, first: int, joint: int, last: int) -> float:
    return float(np.dot(unit(hand[first] - hand[joint]), unit(hand[last] - hand[joint])))


def l_directions(hand: np.ndarray) -> tuple[np.ndarray, np.ndarray] | None:
    if hand.shape != (21, 3) or not np.isfinite(hand).all():
        return None

    index = hand[8, :2] - hand[5, :2]
    thumb = hand[4, :2] - hand[2, :2]
    palm = max(np.linalg.norm(hand[9, :2] - hand[0, :2]),
               np.linalg.norm(hand[17, :2] - hand[5, :2]))
    if palm < 4 or np.linalg.norm(index) < 0.55 * palm or np.linalg.norm(thumb) < 0.36 * palm:
        return None
    if joint_cosine(hand, 5, 6, 7) > -0.70 or joint_cosine(hand, 6, 7, 8) > -0.60:
        return None
    if joint_cosine(hand, 1, 2, 3) > -0.12 or joint_cosine(hand, 2, 3, 4) > -0.53:
        return None

    for base in (9, 13, 17):
        bones = np.diff(hand[base:base + 4], axis=0)
        if np.any(np.linalg.norm(bones, axis=1) < 0.03 * palm):
            return None
        bent_at_pip = joint_cosine(hand, base, base + 1, base + 2) > -0.72
        bent_at_dip = joint_cosine(hand, base + 1, base + 2, base + 3) > -0.55
        if not (bent_at_pip or bent_at_dip):
            return None

    index, thumb = unit(index), unit(thumb)
    if abs(np.dot(index, thumb)) > 0.64:
        return None
    return index, thumb


def recognize_rectangle(hands: list[np.ndarray], frame_shape, config: GestureConfig) -> ROI | None:
    if len(hands) != 2:
        return None
    first, second = hands
    directions = l_directions(first), l_directions(second)
    if any(direction is None for direction in directions):
        return None

    margin = max(1, round(config.min_size_at_480p * min(frame_shape[:2]) / 480))
    region = ROI.from_corners(first[8], second[8], frame_shape, min_size=margin)
    if region is None:
        return None

    diagonal = np.sign(second[8, :2] - first[8, :2])
    for (index, thumb), inward in zip(directions, (diagonal, -diagonal)):
        if thumb[0] * inward[0] < 0.60 or index[1] * inward[1] > -0.60:
            return None
    return region
