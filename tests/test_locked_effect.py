from dataclasses import replace
from time import perf_counter

import numpy as np
import pytest

from gesture_filters.config import GestureConfig
from gesture_filters.effects.green import GreenTrail, LIVE_TRAILS
from gesture_filters.pipeline import FrameProcessor
from gesture_filters.roi import ROI, ROIController, ROIState


def test_fixed_selection_uses_the_selected_duration_and_rearms_after_release():
    frame_shape = (240, 320, 3)
    controller = ROIController(GestureConfig(lock_seconds=5.0, expansion=1.25))
    first = ROI(12, 20, 180, 180)
    other = ROI(36, 30, 256, 200)
    expanded = ROI(0, 0, 201, 200)
    assert controller.update(first, 0.0, frame_shape) is None
    assert controller.selection == expanded
    assert controller.update(first, 0.35, frame_shape, effect_seconds=9) == expanded
    assert controller.update(other, 2.0, frame_shape, effect_seconds=3) == expanded
    assert controller.update(None, 9.349, frame_shape) == expanded
    assert controller.update(other, 9.35, frame_shape) is None
    assert controller.selection == expanded
    assert controller.state == ROIState.FINISHED
    controller.clear()
    assert controller.update(other, 9.4, frame_shape) is None
    assert controller.selection is None
    controller.update(None, 9.5, frame_shape)
    assert controller.update(other, 9.6, frame_shape) is None
    assert controller.update(other, 10.0, frame_shape) == other.expanded(1.25, frame_shape)


class SyntheticMask:
    def mask(self, frame):
        return np.where(frame[:, :, 2] > 180, 255, 0).astype(np.uint8)


def make_frame():
    frame = np.full((160, 240, 3), (29, 33, 60), dtype=np.uint8)
    frame[25:145, 90:107] = (115, 103, 76)
    return frame


def test_single_silhouette_is_visible_until_its_fifth_second():
    trail = GreenTrail(replace(LIVE_TRAILS, copies=1))
    region = ROI(0, 0, 240, 160)
    background = make_frame()
    pose = background.copy()
    pose[42:90, 46:68] = (42, 116, 227)
    person = SyntheticMask()
    first = trail.render(pose, person.mask(pose), region, 0.0)
    np.testing.assert_array_equal(first[65, 55], pose[65, 55])
    before = trail.render(background, person.mask(background), region, 4.99)
    after = trail.render(background, person.mask(background), region, 5.0)
    assert not np.array_equal(before[65, 55], after[65, 55])
    fresh = GreenTrail(trail.config).render(background, person.mask(background), region, 5.0)
    np.testing.assert_array_equal(after, fresh)
    assert not trail.history
    # El objeto del fondo sigue visible y la iluminación añade verde.
    assert after[85, 98, 0] > after[85, 80, 0] + 30
    assert after[85, 80, 1] > background[85, 80, 1] + 40


@pytest.mark.parametrize("copies", [7, 20])
@pytest.mark.parametrize("cadence", [(1 / 20,), (1 / 30,), (0.029, 0.034, 0.038)])
def test_requested_number_of_poses_stays_bounded_at_variable_fps(cadence, copies):
    trail = GreenTrail(replace(LIVE_TRAILS, copies=copies))
    region = ROI(0, 8, 220, 152)
    frame = make_frame()
    frame[45:95, 30:46] = (82, 174, 246)
    mask = SyntheticMask().mask(frame)
    timestamp = 0.0
    largest = 0
    for index in range(210):
        trail.render(frame, mask, region, timestamp)
        timestamps = [sample.timestamp for sample in trail.history]
        assert all(0 <= timestamp - stamp < 5 for stamp in timestamps)
        assert len(timestamps) <= copies
        assert len(timestamps) == len(set(timestamps))
        largest = max(largest, len(timestamps))
        timestamp += cadence[index % len(cadence)]
    assert largest == copies


def test_pipeline_keeps_outside_clear_and_releases_history_when_timer_ends(monkeypatch):
    region = ROI(10, 10, 150, 150)
    monkeypatch.setattr("gesture_filters.pipeline.recognize_rectangle", lambda *_: region)
    processor = FrameProcessor("sandevistan", GestureConfig(activation_seconds=0, lock_seconds=5),
                               LIVE_TRAILS, feather=0, segmenter=SyntheticMask())
    start = perf_counter()
    frame = make_frame()
    frame[45:95, 30:46] = (82, 174, 246)
    result = processor.process(frame, 0.0, None, start, perf_counter(), 1.0, effect_seconds=10)
    assert result.region == region
    np.testing.assert_array_equal(result.image[:, 150:], frame[:, 150:])
    assert processor.engine.green.history
    assert processor.process(frame, 5.0, None, start, perf_counter(), 1.0).region == region
    assert processor.process(frame, 10.0, None, start, perf_counter(), 1.0).region is None
    assert not processor.engine.green.history
    assert processor.controller.selection is not None


def test_each_silhouette_plays_a_short_loop_of_real_poses():
    trail = GreenTrail(replace(LIVE_TRAILS, copies=1))
    region = ROI(0, 0, 240, 160)
    background = make_frame()
    person = SyntheticMask()
    for timestamp, x in ((0.0, 35), (.05, 43), (.10, 51)):
        frame = background.copy()
        frame[42:90, x:x + 13] = (42, 116, 227)
        trail.render(frame, person.mask(frame), region, timestamp)
    sample = trail.history[0]
    assert len(sample.frames) == 3
    first = sample.animated_pose(0)
    middle = sample.animated_pose(.375)
    loop = sample.animated_pose(.75)
    assert not np.array_equal(first, middle)
    np.testing.assert_array_equal(first, loop)
    assert len(trail.history) == 1
    trail.render(background, person.mask(background), region, 5.0)
    assert not trail.history


def test_resizing_animated_pose_does_not_pull_colors_from_background():
    from gesture_filters.effects.green import isolated_pose
    mask = np.zeros((100, 150), dtype=np.uint8)
    mask[31:75, 42:87] = 255
    first = np.full((100, 150, 3), (255, 20, 30), np.uint8)
    second = np.full_like(first, (5, 235, 255))
    first[mask > 0] = second[mask > 0] = (90, 120, 200)
    np.testing.assert_array_equal(isolated_pose(first, mask, (71, 49)),
                                  isolated_pose(second, mask, (71, 49)))


def test_animation_controls_preserve_the_capture_bounds_and_history():
    from gesture_filters.config import SandevistanOptions
    trail = GreenTrail(replace(LIVE_TRAILS, copies=1))
    roi = ROI(0, 0, 240, 160)
    background = make_frame()
    first = background.copy()
    first[42:90, 35:55] = (42, 116, 227)
    next_pose = background.copy()
    next_pose[42:87, 125:138] = (42, 116, 227)
    person = SyntheticMask()
    trail.render(first, person.mask(first), roi, 0)
    sample = trail.history[0]
    bounds = sample.bounds
    trail.render(next_pose, person.mask(next_pose), roi, .05)
    assert len(sample.frames) == 2
    assert sample.bounds == bounds
    assert all(pose.shape[:2] == (bounds[3], bounds[2]) for pose in sample.frames)
    phase = trail.animation_time
    frozen = SandevistanOptions(0, 0)
    sharp = trail.render(background, person.mask(background), roi, .2, frozen)
    soft = trail.render(background, person.mask(background), roi, .2, SandevistanOptions(0, 1))
    assert trail.animation_time == phase
    assert trail.history[0] is sample
    assert not np.array_equal(sharp, soft)
    baseline = GreenTrail(trail.config).render(background, person.mask(background), roi, .2)
    np.testing.assert_array_equal(soft[:, 100:], baseline[:, 100:])
    trail.render(background, person.mask(background), roi, .3, SandevistanOptions(2, .5))
    assert trail.animation_time == pytest.approx(phase + .2)
    assert trail.history[0] is sample
