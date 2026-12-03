from gesture_filters.metrics import FrameMetrics


def test_metrics_bound_samples_and_exclude_capture_from_processing_percentile():
    metrics = FrameMetrics(capacity=2)
    times = (0.0, 0.100, 0.102, 0.104, 0.107, 0.110)
    metrics.record(times, active=False, two_hands=False)
    metrics.record(times, active=True, two_hands=True)
    metrics.record(times, active=True, two_hands=False)
    assert (metrics.frames, metrics.active, metrics.two_hands) == (3, 2, 1)
    assert len(metrics.samples) == 2
    means, processing = metrics.details()
    assert "captura 100.00 ms" in means
    assert "p95 10.00 ms" in processing
