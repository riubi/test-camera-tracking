from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
from scipy.optimize import linear_sum_assignment

from .data import Detection
from .kalman import KalmanCV


@dataclass(frozen=True)
class TrackView:
    """Состояние трека для счётчика, записи CSV и визуализации.

    bbox — (x, y, width, height), center — (cx, cy), координаты в пикселях.
    source — "measurement" или "prediction"; confirmed — подтверждён ли трек.
    missed — число последовательных пропусков; recovered — вернулось ли
    измерение после пропуска именно в текущем кадре.
    """

    track_id: int
    bbox: tuple[float, float, float, float]
    center: tuple[float, float]
    source: str
    confirmed: bool
    missed: int
    recovered: bool = False


class MultiObjectTracker:
    """Сопровождать объекты по центрам обнаружений.

    Параметры
    ----------
    min_hits : int
        Число успешных наблюдений для подтверждения трека, включая первое.
    max_missed : int
        Допустимое число последовательных кадров без измерения.
        Удаляйте трек, когда missed становится больше max_missed.
    max_distance : float
        Максимальное расстояние между прогнозом и измерением в пикселях.
    process_var, measurement_var : float
        Параметры фильтра Калмана.
    """

    def __init__(
        self,
        min_hits: int = 3,
        max_missed: int = 15,
        max_distance: float = 80.0,
        process_var: float = 25.0,
        measurement_var: float = 36.0,
    ) -> None:
        if min_hits < 1:
            raise ValueError("min_hits должен быть >= 1")
        if max_missed < 0:
            raise ValueError("max_missed не может быть отрицательным")
        if max_distance <= 0:
            raise ValueError("max_distance должен быть > 0")
        if process_var <= 0 or measurement_var <= 0:
            raise ValueError("дисперсии фильтра должны быть > 0")
        self.min_hits = int(min_hits)
        self.max_missed = int(max_missed)
        self.max_distance = float(max_distance)
        self.process_var = float(process_var)
        self.measurement_var = float(measurement_var)
        self.tracks: list[_Track] = []
        self._next_id = 1

    def step(self, detections: Iterable[Detection], dt: float = 1.0) -> list[TrackView]:
        """Обработать один кадр и вернуть все активные треки, включая прогнозы.

        detections — обнаружения текущего кадра; пустой список означает пропуск.
        dt — число кадров с прошлого шага. Каждое измерение сопоставляется
        не более чем одному треку. ID удалённых треков не используйте повторно.
        """
        detections = list(detections)

        for track in self.tracks:
            track.kf.predict(dt)

        matches, free_tracks, free_dets = self._associate(detections)

        for t_idx, d_idx in matches:
            track = self.tracks[t_idx]
            det = detections[d_idx]
            recovered = track.missed > 0
            track.kf.update(det.center)
            track.size = (det.width, det.height)
            track.hits += 1
            track.missed = 0
            if track.hits >= self.min_hits:
                track.confirmed = True
            track.source = "measurement"
            track.recovered = recovered

        for t_idx in free_tracks:
            track = self.tracks[t_idx]
            track.missed += 1
            track.source = "prediction"
            track.recovered = False
        self.tracks = [t for t in self.tracks if t.missed <= self.max_missed]

        for d_idx in free_dets:
            det = detections[d_idx]
            track = _Track(
                track_id=self._next_id,
                kf=KalmanCV(det.center, self.process_var, self.measurement_var),
                size=(det.width, det.height),
            )
            track.confirmed = track.hits >= self.min_hits
            self._next_id += 1
            self.tracks.append(track)

        return [t.view() for t in sorted(self.tracks, key=lambda t: t.track_id)]

    def _associate(self, detections: list[Detection]) -> tuple[list[tuple[int, int]], list[int], list[int]]:
        n_tracks, n_dets = len(self.tracks), len(detections)
        if n_tracks == 0 or n_dets == 0:
            return [], list(range(n_tracks)), list(range(n_dets))
        predicted = np.array([t.kf.center for t in self.tracks])
        measured = np.array([d.center for d in detections])
        cost = np.linalg.norm(predicted[:, None, :] - measured[None, :, :], axis=2)
        cost_gated = np.where(cost > self.max_distance, 1e6, cost)
        rows, cols = linear_sum_assignment(cost_gated)
        matches = []
        for r, c in zip(rows.tolist(), cols.tolist()):
            if cost[r, c] <= self.max_distance:
                matches.append((r, c))
        used_t = {r for r, _ in matches}
        used_d = {c for _, c in matches}
        free_tracks = [i for i in range(n_tracks) if i not in used_t]
        free_dets = [j for j in range(n_dets) if j not in used_d]
        return matches, free_tracks, free_dets


@dataclass
class _Track:
    track_id: int
    kf: KalmanCV
    size: tuple[float, float]
    hits: int = 1
    missed: int = 0
    confirmed: bool = False
    source: str = "measurement"
    recovered: bool = False

    def view(self) -> TrackView:
        cx, cy = (float(v) for v in self.kf.center)
        w, h = self.size
        return TrackView(
            track_id=self.track_id,
            bbox=(cx - w / 2, cy - h / 2, float(w), float(h)),
            center=(cx, cy),
            source=self.source,
            confirmed=self.confirmed,
            missed=self.missed,
            recovered=self.recovered,
        )

