import numpy as np
import pytest
from gesture_filters.effects.engine import EffectEngine
from gesture_filters.effects.cyberpsychosis import EYES, OVAL
from gesture_filters.compositor import compose
from gesture_filters.roi import ROI


@pytest.mark.parametrize("palette", ["neon", "roja"])
def test_face_echoes_are_clipped_and_expire(palette):
    frame = np.full((120, 160, 3), 110, dtype=np.uint8)
    roi = ROI(20, 10, 140, 110)
    face = np.full((468, 2), (80, 60), np.float32)
    for eye, x in zip(EYES, (60, 100)):
        face[eye] = [(x-8, 49), (x-4, 46), (x+4, 46), (x+8, 49), (x+4, 52), (x-4, 52)]
    phase = np.linspace(0, 2*np.pi, len(OVAL), endpoint=False)
    face[OVAL] = np.column_stack((80 + 38*np.cos(phase), 60 + 44*np.sin(phase)))
    engine = EffectEngine("cyberpsychosis")
    base = engine.patch(frame, roi, 0, palette=palette)
    overlay = engine.patch(frame, roi, .1, face=face, palette=palette)
    assert not np.array_equal(base, overlay)
    moved = engine.patch(frame, roi, .28, face=face, palette=palette)
    assert not np.array_equal(overlay, moved)
    result = compose(frame, roi, overlay)
    np.testing.assert_array_equal(result[:, :20], frame[:, :20])
    reference = EffectEngine("cyberpsychosis")
    reference.patch(frame, roi, 0, palette=palette)
    np.testing.assert_array_equal(reference.patch(frame, roi, .6, palette=palette), engine.patch(frame, roi, .6, palette=palette))
    engine.patch(frame, None, .5)
    assert engine.effect.points is None


def test_cyber_options_change_render_and_keep_animation_phase_continuous():
    from gesture_filters.config import CyberOptions
    from gesture_filters.effects.cyberpsychosis import Cyberpsychosis

    frame = np.full((120, 160, 3), 120, dtype=np.uint8)
    frame[43:55, 50:70] = 235
    frame[43:55, 90:110] = 235
    frame[46:52, 58:62] = 20
    frame[46:52, 98:102] = 20
    roi = ROI(0, 0, 160, 120)
    face = np.full((468, 2), (80, 60), np.float32)
    for eye, x in zip(EYES, (60, 100)):
        face[eye] = [(x-8, 49), (x-4, 46), (x+4, 46), (x+8, 49), (x+4, 52), (x-4, 52)]
    t = np.linspace(0, 2*np.pi, len(OVAL), endpoint=False)
    face[OVAL] = np.column_stack((80 + 38*np.cos(t), 60 + 44*np.sin(t)))
    effect = Cyberpsychosis()
    no_echo = effect.apply(frame, [], roi, 0, face=face, options=CyberOptions(0, 1, 1))
    echoes = effect.apply(frame, [], roi, 0, face=face, options=CyberOptions(6, 1, 1))
    assert not np.array_equal(no_echo, echoes)
    no_outline = effect.apply(frame, [], roi, 0, face=face, options=CyberOptions(6, 1, 0))
    assert not np.array_equal(echoes, no_outline)
    effect.apply(frame, [], roi, 1, face=face, options=CyberOptions(3, .5, 1))
    assert effect.phase == .5
    effect.apply(frame, [], roi, 2, face=face, options=CyberOptions(3, 2, 1))
    assert effect.phase == 2.5


def test_real_eye_textures_are_sampled_and_discarded():
    from gesture_filters.effects.cyberpsychosis import Cyberpsychosis

    effect = Cyberpsychosis()
    region = ROI(0, 0, 160, 120)
    face = np.full((468, 2), (80, 60), np.float32)
    for eye, x in zip(EYES, (60, 100)):
        face[eye] = [(x-8, 49), (x-4, 46), (x+4, 46), (x+8, 49), (x+4, 52), (x-4, 52)]
    for index in range(20):
        frame = np.full((120, 160, 3), 110 + index, np.uint8)
        effect.apply(frame, [], region, index * .075, face=face)
        frame.fill(0)
    assert len(effect.samples) == 8
    assert np.all(effect.samples[-1].image == 129)
    effect.apply(frame, [], region, 2.0)
    assert not effect.samples


def test_moving_head_leaves_eyes_in_previous_camera_position():
    from gesture_filters.config import CyberOptions
    from gesture_filters.effects.cyberpsychosis import Cyberpsychosis

    def shot(x):
        frame = np.full((130, 260, 3), 40, dtype=np.uint8)
        face = np.full((468, 2), (x, 70), np.float32)
        for eye, center in zip(EYES, (x - 20, x + 20)):
            face[eye] = [(center-8, 50), (center-4, 47), (center+4, 47),
                         (center+8, 50), (center+4, 54), (center-4, 54)]
            frame[47:55, center-8:center+9] = 230
            frame[48:54, center-2:center+3] = 15
        theta = np.linspace(0, 2*np.pi, len(OVAL), endpoint=False)
        face[OVAL] = np.column_stack((x + 38*np.cos(theta), 70 + 45*np.sin(theta)))
        return frame, face

    region = ROI(0, 0, 260, 130)
    effect = Cyberpsychosis()
    first, old_face = shot(65)
    effect.apply(first, [], region, 0, face=old_face)
    current, face = shot(180)
    result = effect.apply(current, [], region, .11, face=face, options=CyberOptions(1, 1, 0))
    baseline = Cyberpsychosis().apply(current, [], region, .11, face=face, options=CyberOptions(0, 1, 0))
    assert result[47:55, 35:95].mean() > baseline[47:55, 35:95].mean() + 5
    assert effect.samples[-1].center[0] > effect.samples[0].center[0] + 80

    aligned = Cyberpsychosis()
    aligned.apply(first, [], region, 0, face=old_face)
    zero = aligned.apply(current, [], region, .11, face=face,
                         options=CyberOptions(1, 1, 0, displacement=0))
    np.testing.assert_array_equal(zero[47:55, 35:95], baseline[47:55, 35:95])

    long_trail = Cyberpsychosis()
    long = CyberOptions(1, 1, 0, trail_seconds=2.0)
    long_trail.apply(first, [], region, 0, face=old_face, options=long)
    lingering = long_trail.apply(current, [], region, 1.0, face=face, options=long)
    assert lingering[47:55, 35:95].mean() > baseline[47:55, 35:95].mean() + 5

    short = CyberOptions(1, 1, 0, trail_seconds=.25)
    expired = long_trail.apply(current, [], region, 1.1, face=face, options=short)
    assert all(sample.timestamp >= .85 for sample in long_trail.samples)
    np.testing.assert_array_equal(expired[47:55, 35:95], baseline[47:55, 35:95])
