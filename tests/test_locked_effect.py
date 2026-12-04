from time import perf_counter

import numpy as np
import pytest

from gesture_filters.config import GestureConfig
from gesture_filters.effects.green import LIVE_TRAILS
from gesture_filters.effects.sandevistan import trail_samples
from gesture_filters.pipeline import FrameProcessor
from gesture_filters.roi import ROI, ROIController, ROIState


def test_fixed_selection_freezes_for_five_seconds_and_waits_for_release_after_reset():
    frame_shape = (240, 320, 3)
    controller = ROIController(GestureConfig(lock_seconds=5.0, expansion=1.25))
    first = ROI(12, 20, 180, 180)
    other = ROI(36, 30, 256, 200)
    expanded = ROI(0, 0, 201, 200)
    assert controller.update(first, 0.0, frame_shape) is None
    assert controller.selection == expanded
    assert controller.update(first, 0.35, frame_shape) == expanded
    assert controller.update(other, 2.0, frame_shape) == expanded
    assert controller.update(None, 5.349, frame_shape) == expanded
    assert controller.update(other, 5.35, frame_shape) is None
    assert controller.selection == expanded
    assert controller.state == ROIState.FINISHED
    controller.clear()
    assert controller.update(other, 5.4, frame_shape) is None
    assert controller.selection is None
    controller.update(None, 5.5, frame_shape)
    assert controller.update(other, 5.6, frame_shape) is None
    assert controller.update(other, 6.0, frame_shape) == other.expanded(1.25, frame_shape)


class SyntheticMask:
    def mask(self, frame):
        return np.where(frame[:, :, 2] > 180, 255, 0).astype(np.uint8)


def make_frame(timestamp):
    current = np.full((160, 240, 3), (29, 33, 60), dtype=np.uint8)
    x = 10 + round(timestamp * 105)
    current[45:100, x:x + 16] = (82, 174, 246)
    return current


@pytest.mark.parametrize("cadence", [(1 / 20,), (1 / 30,), (0.029, 0.034, 0.038)])
def test_green_background_frozen_figure_and_twenty_distinct_frames(monkeypatch, cadence):
    region = ROI(0, 8, 220, 152)
    monkeypatch.setattr("gesture_filters.pipeline.recognize_rectangle", lambda *_: region)
    processor = FrameProcessor("sandevistan", GestureConfig(activation_seconds=0, lock_seconds=5),
                               LIVE_TRAILS, feather=0, segmenter=SyntheticMask())
    start = perf_counter()
    timestamp = 0.0
    for i in range(45):
        frame = make_frame(min(timestamp, 1.5))
        result = processor.process(frame, timestamp, None, start, perf_counter(), 1.0)
        timestamp += cadence[i % len(cadence)]

    samples = list(trail_samples(processor.engine.green.history, timestamp - cadence[(i) % len(cadence)], LIVE_TRAILS))
    assert len(samples) == 20
    assert len({sample.timestamp for sample in samples}) == 20
    np.testing.assert_array_equal(result.image[:, 220:], frame[:, 220:])
    np.testing.assert_array_equal(result.image[70, 175], frame[70, 175])
    assert result.image[20, 40, 1] > 175
    assert not np.array_equal(result.image[65, 60], result.image[20, 60])

    processor.clear_selection()
    assert not processor.engine.green.history


def test_pipeline_clears_history_once_the_timer_expires(monkeypatch):
    monkeypatch.setattr("gesture_filters.pipeline.recognize_rectangle", lambda *_: ROI(10, 10, 150, 150))
    processor = FrameProcessor("sandevistan", GestureConfig(activation_seconds=0, lock_seconds=5),
                               LIVE_TRAILS, feather=0, segmenter=SyntheticMask())
    start = perf_counter()
    before = make_frame(0.0)
    assert processor.process(before, 0.0, None, start, perf_counter(), 1.0).region is not None
    assert processor.engine.green.history
    assert processor.process(before, 5.0, None, start, perf_counter(), 1.0).region is None
    assert not processor.engine.green.history
    assert processor.controller.selection is not None
