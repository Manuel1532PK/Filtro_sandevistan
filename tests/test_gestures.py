import numpy as np

from gesture_filters.config import GestureConfig
from gesture_filters.gestures import recognize_rectangle
from gesture_filters.roi import ROI, ROIController, ROIState

SHAPE = (480, 640, 3)


def l_hand():
    points = np.array([
        (0, 0), (8, -9), (16, -13), (27, -13), (39, -13),
        (0, -24), (0, -36), (0, -46), (0, -57),
        (-8, -25), (-9, -35), (-9, -33), (-8, -29),
        (-16, -24), (-17, -34), (-17, -32), (-16, -28),
        (-24, -20), (-25, -29), (-25, -27), (-24, -24),
    ], dtype=float)
    return np.column_stack((points, np.zeros(len(points))))


def test_rectangle_is_independent_of_hand_order_and_rejects_incompatible_l():
    hand = l_hand()
    first = hand + (150, 170, 0)
    second = -hand + (400, 290, 0)
    expected = ROI(150, 113, 400, 347)
    assert recognize_rectangle([first, second], SHAPE, GestureConfig()) == expected
    assert recognize_rectangle([second, first], SHAPE, GestureConfig()) == expected
    flipped = [hand * (-1, 1, 1) + (639, 0, 0) for hand in (first, second)]
    assert recognize_rectangle(flipped, SHAPE, GestureConfig()) == ROI(239, 113, 489, 347)
    assert recognize_rectangle([first, hand + (400, 390, 0)], SHAPE, GestureConfig()) is None
    second[10:13] = second[9] + ((0, 10, 0), (0, 20, 0), (0, 30, 0))
    assert recognize_rectangle([first, second], SHAPE, GestureConfig()) is None


def test_roi_bounds_are_normalized_cropped_and_rejected_when_too_small():
    assert ROI.from_corners((650, 500), (-20, -10), SHAPE, 80) == ROI(0, 0, 640, 480)
    assert ROI.from_corners((20, 150), (0, 0), SHAPE, 80) is None
    assert ROI.from_corners((700, 150), (680, 0), SHAPE) is None


def test_hold_movement_and_temporary_loss():
    controller = ROIController(GestureConfig())
    a = ROI(100, 100, 300, 300)
    b = ROI(200, 100, 400, 300)
    assert controller.update(a, 0.0, SHAPE) is None
    assert controller.update(b, 0.30, SHAPE) is None
    assert controller.update(b, 0.50, SHAPE) is None
    assert controller.update(b, 0.66, SHAPE) == b
    assert controller.update(a, 0.70, SHAPE) == ROI(165, 100, 365, 300)
    assert controller.update(None, 0.72, SHAPE) == ROI(165, 100, 365, 300)
    assert controller.state is ROIState.LOST
    assert controller.update(a, 0.90, SHAPE) is not None
    assert controller.state is ROIState.ACTIVE
    assert controller.update(None, 1.0, SHAPE) is not None
    assert controller.update(None, 1.26, SHAPE) is None
    assert controller.state is ROIState.IDLE


def test_zero_loss_duration_disables_on_first_missing_frame():
    controller = ROIController(GestureConfig(activation_seconds=0, loss_seconds=0))
    region = ROI(100, 100, 350, 350)
    assert controller.update(region, 0.0, SHAPE) == region
    assert controller.update(None, 0.1, SHAPE) is None
    assert controller.state is ROIState.IDLE


def test_two_l_gesture_accepts_substantial_rotation():
    radians = np.deg2rad(48)
    matrix = np.array([[np.cos(radians), -np.sin(radians)],
                       [np.sin(radians), np.cos(radians)]])
    rotated = l_hand()
    rotated[:, :2] = rotated[:, :2] @ matrix.T
    first = rotated + (155, 160, 0)
    second = -rotated + (418, 310, 0)
    assert recognize_rectangle([first, second], SHAPE, GestureConfig()) is not None
    assert recognize_rectangle([first], SHAPE, GestureConfig()) is None
