import numpy as np

from gesture_filters.config import GestureConfig
from gesture_filters.roi import ROI, ROIController
from gesture_filters.selection import selection_image


def test_candidate_preview_follows_drag_and_clears_after_loss():
    controller = ROIController(GestureConfig())
    shape = (120, 160, 3)
    first = ROI(10, 10, 90, 90)
    second = ROI(0, 5, 150, 105)
    assert controller.update(first, 0.0, shape) is None
    assert controller.selection is first
    assert controller.update(second, 0.18, shape) is None
    assert controller.selection is second
    assert controller.update(second, 0.54, shape) == second
    assert controller.update(first, 0.58, shape) == controller.selection
    assert controller.selection != first
    assert controller.update(None, 0.60, shape) == controller.selection
    assert controller.update(None, 0.86, shape) is None
    assert controller.selection is None


def test_selection_grid_and_outline_keep_outside_and_input_exact():
    frame = np.full((101, 121, 3), 40, dtype=np.uint8)
    region = ROI(0, 10, 110, 101)
    original = frame.copy()
    preview = selection_image(frame, region, confirmed=False)
    active = selection_image(frame, region, confirmed=True)
    outside = np.ones(frame.shape[:2], dtype=bool)
    outside[region.slices] = False

    np.testing.assert_array_equal(preview[outside], original[outside])
    np.testing.assert_array_equal(active[outside], original[outside])
    np.testing.assert_array_equal(frame, original)
    assert np.any(preview[34, 10] != frame[34, 10])
    np.testing.assert_array_equal(preview[35, 11], frame[35, 11])
    assert np.any(active[10, 0] != preview[10, 0])
    assert selection_image(frame, None, confirmed=False) is frame
