from __future__ import annotations

from collections.abc import Iterable


class LineCounter:
    """Считать входы и выходы через конечный отрезок start → end.

    start, end — координаты концов в пикселях. entry_direction задаёт вход:
    "negative_to_positive" или "positive_to_negative" по знаку векторного
    произведения (end - start) и (center - start). Для горизонтальной линии
    слева направо первое значение соответствует движению сверху вниз.
    initial_occupancy — начальная заполненность. Создайте открытые счётчики
    entered и exited; начальное значение обоих равно нулю.
    """

    def __init__(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        entry_direction: str = "negative_to_positive",
        initial_occupancy: int = 0,
    ) -> None:
        if entry_direction not in ("negative_to_positive", "positive_to_negative"):
            raise ValueError(f"неизвестное направление входа: {entry_direction}")
        self.start = (float(start[0]), float(start[1]))
        self.end = (float(end[0]), float(end[1]))
        dx, dy = self.end[0] - self.start[0], self.end[1] - self.start[1]
        if dx == 0 and dy == 0:
            raise ValueError("концы линии совпадают")
        self.entry_direction = entry_direction
        self.initial_occupancy = int(initial_occupancy)
        self.entered = 0
        self.exited = 0
        # track_id -> (последняя измеренная точка вне линии, сторона)
        self._last: dict[int, tuple[tuple[float, float], int]] = {}
        self._counted: dict[int, set[str]] = {}

    @property
    def current(self) -> int:
        """Вернуть баланс initial_occupancy + entered - exited без обрезания."""
        return self.initial_occupancy + self.entered - self.exited

    def observe(self, track_id: int, center: Iterable[float], measured: bool = True) -> str | None:
        """Принять центр трека и вернуть "entered", "exited" либо None.

        measured=False означает прогноз: он не подтверждает пересечение.
        Считайте каждое направление не более одного раза для одного ID.
        Точка точно на линии не должна стирать последнее положение вне неё.
        """
        if not measured:
            return None
        px, py = (float(v) for v in center)
        side = self._side(px, py)
        if side == 0:
            return None
        prev = self._last.get(track_id)
        self._last[track_id] = ((px, py), side)
        if prev is None or prev[1] == side:
            return None
        if not self._hits_segment(prev[0], (px, py)):
            return None
        if prev[1] < 0 < side:
            event = "entered" if self.entry_direction == "negative_to_positive" else "exited"
        else:
            event = "exited" if self.entry_direction == "negative_to_positive" else "entered"
        done = self._counted.setdefault(track_id, set())
        if event in done:
            return None
        done.add(event)
        if event == "entered":
            self.entered += 1
        else:
            self.exited += 1
        return event

    def _cross(self, px: float, py: float) -> float:
        (ax, ay), (bx, by) = self.start, self.end
        return (bx - ax) * (py - ay) - (by - ay) * (px - ax)

    def _side(self, px: float, py: float) -> int:
        value = self._cross(px, py)
        if value > 0:
            return 1
        if value < 0:
            return -1
        return 0

    def _hits_segment(self, a: tuple[float, float], b: tuple[float, float]) -> bool:
        ca, cb = self._cross(*a), self._cross(*b)
        s = ca / (ca - cb)
        ix = a[0] + s * (b[0] - a[0])
        iy = a[1] + s * (b[1] - a[1])
        (sx, sy), (ex, ey) = self.start, self.end
        dx, dy = ex - sx, ey - sy
        u = ((ix - sx) * dx + (iy - sy) * dy) / (dx * dx + dy * dy)
        return 0.0 <= u <= 1.0

