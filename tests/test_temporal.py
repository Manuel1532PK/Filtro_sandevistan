import numpy as np

from gesture_filters.compositor import compose
from gesture_filters.effects.base import FrameSample
from gesture_filters.effects.engine import EffectEngine
from gesture_filters.effects.sandevistan import Sandevistan, TrailConfig
from gesture_filters.roi import ROI


def test_trails_follow_timestamps_and_current_roi():
    frame = np.zeros((80, 90, 3), dtype=np.uint8)
    old = frame.copy()
    old[34:43, 20:30] = 200
    frame[34:43, 50:60] = 200
    roi = ROI(13, 20, 80, 60)
    history = [FrameSample(0.02, np.full_like(old, 255)), FrameSample(0.25, old)]
    effect = Sandevistan(TrailConfig(rgb_shift=0, tint_strength=0))
    result = compose(frame, roi, effect.apply(frame, history, roi, 0.33))
    assert result[38, 25, 1] > 0
    assert result[38, 40, 1] == 0
    assert not np.any(result[:roi.y0])
    assert not np.any(result[roi.y1:])
    assert not np.any(result[:, :roi.x0])
    assert not np.any(result[:, roi.x1:])


def test_static_frame_empty_history_and_reset():
    engine = EffectEngine("sandevistan")
    frame = np.full((80, 90, 3), (150, 40, 210), dtype=np.uint8)
    roi = ROI(0, 0, 60, 50)
    np.testing.assert_array_equal(engine.patch(frame, roi, 1.0), frame[roi.slices])
    for index in range(1, 21):
        patch = engine.patch(frame, roi, 1.0 + index / 31)
        np.testing.assert_array_equal(patch, frame[roi.slices])
    assert len(engine.history) == 12
    assert not np.shares_memory(engine.history[-1].frame, frame)
    assert engine.patch(frame, None, 2.0) is None
    assert not engine.history
    engine.patch(frame, roi, 2.3)
    small = frame[:60, :80]
    np.testing.assert_array_equal(engine.patch(small, roi, 2.37), small[roi.slices])
    assert len(engine.history) == 1
    engine.select("gris")
    assert not engine.history
    assert engine.patch(small, roi, 2.41).shape == (50, 60, 3)
    engine.select("sandevistan")
    np.testing.assert_array_equal(engine.patch(frame, roi, 2.5), frame[roi.slices])
