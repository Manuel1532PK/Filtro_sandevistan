import numpy as np

from gesture_filters.compositor import compose
from gesture_filters.effects.base import FrameSample
from gesture_filters.effects.engine import EffectEngine, MAX_SAMPLES, SAMPLE_INTERVAL
from gesture_filters.effects.sandevistan import Sandevistan, TrailConfig, trail_samples
from gesture_filters.roi import ROI


def scene(x):
    frame = np.full((80, 120, 3), 23, dtype=np.uint8)
    frame[25:54, x:x + 9] = (200, 215, 225)
    return frame


def test_trails_keep_current_figure_and_clip_older_silhouettes():
    roi = ROI(15, 20, 105, 60)
    frame = scene(82)
    history = [
        FrameSample(0.01, scene(92)),  # Demasiado antigua.
        FrameSample(0.19, scene(18)),  # ~810 ms.
        FrameSample(0.46, scene(38)),
        FrameSample(0.89, scene(63)),
    ]
    effect = Sandevistan(TrailConfig(rgb_shift=0, tint_strength=0))
    result = compose(frame, roi, effect.apply(frame, history, roi, 1.0))

    assert 23 < result[36, 22, 1] < result[36, 67, 1] < frame[36, 86, 1]
    np.testing.assert_array_equal(result[36, 86], frame[36, 86])
    np.testing.assert_array_equal(result[36, 96], frame[36, 96])
    outside = np.ones(frame.shape[:2], dtype=bool)
    outside[roi.slices] = False
    np.testing.assert_array_equal(result[outside], frame[outside])


def test_timestamp_selection_preserves_order_and_fills_straight_or_variable_input():
    config = TrailConfig()
    frame = scene(20)
    times = (0.12, 0.20, 0.29, 0.37, 0.45, 0.56, 0.65, 0.72, 0.85, 0.93)
    samples = list(trail_samples([FrameSample(t, frame) for t in times], 1.0, config))
    stamps = [sample.timestamp for sample in samples]
    assert 6 <= len(stamps) <= 8
    assert stamps == sorted(set(stamps))
    assert 0.75 < 1.0 - stamps[0] <= config.duration
    assert all(0 < 1.0 - stamp <= config.duration for stamp in stamps)


def test_static_frame_empty_history_and_reset():
    engine = EffectEngine("sandevistan")
    frame = scene(22)
    roi = ROI(0, 0, 60, 50)
    np.testing.assert_array_equal(engine.patch(frame, roi, 1.0), frame[roi.slices])
    for index in range(1, 241):
        patch = engine.patch(frame, roi, 1.0 + index / 120)
        np.testing.assert_array_equal(patch, frame[roi.slices])
    times = [sample.timestamp for sample in engine.history]
    assert 8 <= len(times) <= MAX_SAMPLES
    assert times[-1] - times[0] <= engine.trails.duration
    assert all(b - a >= SAMPLE_INTERVAL - 1e-8 for a, b in zip(times, times[1:]))
    assert not np.shares_memory(engine.history[-1].frame, frame)
    assert engine.patch(frame, None, 3.02) is None
    assert not engine.history
    engine.patch(frame, roi, 3.3)
    small = frame[:60, :80]
    np.testing.assert_array_equal(engine.patch(small, roi, 3.37), small[roi.slices])
    assert len(engine.history) == 1
    engine.select("gris")
    assert not engine.history
    assert engine.patch(small, roi, 3.41).shape == (50, 60, 3)
    engine.select("sandevistan")
    np.testing.assert_array_equal(engine.patch(frame, roi, 3.5), frame[roi.slices])


def test_large_selection_preserves_stationary_fine_detail():
    rng = np.random.default_rng(7)
    frame = rng.integers(0, 256, (480, 640, 3), dtype=np.uint8)
    region = ROI(0, 0, 640, 480)
    effect = Sandevistan()
    past = [FrameSample(0.2, frame), FrameSample(0.5, frame), FrameSample(0.9, frame)]
    np.testing.assert_array_equal(effect.apply(frame, past, region, 1.0), frame)
