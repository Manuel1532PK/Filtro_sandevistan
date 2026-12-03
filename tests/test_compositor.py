import numpy as np
import pytest

from gesture_filters.compositor import compose
from gesture_filters.effects.registry import create_effect
from gesture_filters.roi import ROI


@pytest.mark.parametrize("roi", [ROI(0, 0, 60, 45), ROI(45, 25, 80, 60), ROI(10, 10, 70, 50)])
def test_grayscale_and_feather_keep_outside_exact(roi):
    original = np.full((60, 80, 3), (40, 100, 220), dtype=np.uint8)
    gray = create_effect("gris").apply(original, (), roi, 0.0)
    result = compose(original, roi, gray, intensity=0.8, feather=3)
    outside = np.ones(original.shape[:2], dtype=bool)
    outside[roi.slices] = False
    np.testing.assert_array_equal(result[outside], original[outside])
    np.testing.assert_array_equal(result[roi.y0, :], original[roi.y0, :])
    assert np.any(result[roi.slices] != original[roi.slices])
    assert np.all(original == (40, 100, 220))


def test_inactive_frame_and_invalid_effect_shape():
    original = np.zeros((8, 8, 3), dtype=np.uint8)
    assert compose(original, None, None) is original
    with pytest.raises(ValueError, match="dimensiones"):
        compose(original, ROI(2, 2, 4, 4), original)
