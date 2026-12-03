"""Resumen de tiempos de procesamiento con memoria acotada."""

from collections import deque

import numpy as np

STAGES = ("captura", "detección", "gesto", "efecto", "composición")


class FrameMetrics:
    def __init__(self, capacity: int = 18_000) -> None:
        self.samples: deque[tuple[float, ...]] = deque(maxlen=capacity)
        self.frames = 0
        self.active = 0
        self.two_hands = 0

    def record(self, marks: tuple[float, ...], *, active: bool, two_hands: bool) -> None:
        self.samples.append(tuple((end - start) * 1000 for start, end in zip(marks, marks[1:])))
        self.frames += 1
        self.active += active
        self.two_hands += two_hands

    def details(self) -> tuple[str, ...]:
        if not self.samples:
            return ()
        times = np.asarray(self.samples)
        processing = times[:, 1:].sum(axis=1)
        stages = " | ".join(f"{name} {mean:.2f} ms" for name, mean in zip(STAGES, times.mean(axis=0)))
        return (
            f"Media por etapa ({len(times)} frames) {stages}",
            f"Procesamiento sin captura p95 {np.percentile(processing, 95):.2f} ms",
        )
