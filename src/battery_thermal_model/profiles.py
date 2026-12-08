"""Current profiles: constant C-rate, pulse, segments, and point series.

All currents use the discharge-positive sign convention. Profiles are built
from scenario dictionaries by :func:`profile_from_dict`.
"""

from __future__ import annotations

from dataclasses import dataclass


class CurrentProfile:
    """Base class: current in amperes as a function of time in seconds."""

    def current_at(self, time_s: float) -> float:  # pragma: no cover - interface
        raise NotImplementedError

    def describe(self) -> str:  # pragma: no cover - interface
        raise NotImplementedError


@dataclass(frozen=True)
class ConstantCurrent(CurrentProfile):
    """Constant current for the whole simulation."""

    current_a: float

    def current_at(self, time_s: float) -> float:
        return self.current_a

    def describe(self) -> str:
        return f"constant {self.current_a:.3f} A"


@dataclass(frozen=True)
class PulseProfile(CurrentProfile):
    """Repeating on/off pulse train starting with an on-pulse at t=0."""

    on_current_a: float
    on_duration_s: float
    off_duration_s: float
    off_current_a: float = 0.0

    def __post_init__(self) -> None:
        if self.on_duration_s <= 0 or self.off_duration_s < 0:
            raise ValueError("pulse durations must be positive (off may be 0)")

    @property
    def period_s(self) -> float:
        return self.on_duration_s + self.off_duration_s

    @property
    def duty_cycle(self) -> float:
        return self.on_duration_s / self.period_s

    def current_at(self, time_s: float) -> float:
        phase = time_s % self.period_s
        return self.on_current_a if phase < self.on_duration_s else self.off_current_a

    def describe(self) -> str:
        return (
            f"pulse {self.on_current_a:.3f} A for {self.on_duration_s:.0f} s, "
            f"{self.off_current_a:.3f} A for {self.off_duration_s:.0f} s"
        )


@dataclass(frozen=True)
class SegmentProfile(CurrentProfile):
    """Piecewise-constant segments: ((duration_s, current_a), ...)."""

    segments: tuple[tuple[float, float], ...]

    def __post_init__(self) -> None:
        if not self.segments:
            raise ValueError("segments must not be empty")
        if any(duration <= 0 for duration, _ in self.segments):
            raise ValueError("segment durations must be positive")

    @property
    def total_duration_s(self) -> float:
        return sum(duration for duration, _ in self.segments)

    def current_at(self, time_s: float) -> float:
        elapsed = 0.0
        for duration, current in self.segments:
            if time_s < elapsed + duration:
                return current
            elapsed += duration
        return 0.0

    def describe(self) -> str:
        parts = ", ".join(f"{c:.2f} A x {d:.0f} s" for d, c in self.segments)
        return f"segments [{parts}]"


@dataclass(frozen=True)
class PointsProfile(CurrentProfile):
    """Linear interpolation through (time_s, current_a) points (EV-like)."""

    points: tuple[tuple[float, float], ...]

    def __post_init__(self) -> None:
        if len(self.points) < 2:
            raise ValueError("points profile needs at least two points")
        times = [t for t, _ in self.points]
        if times != sorted(times):
            raise ValueError("points must be sorted by time")

    def current_at(self, time_s: float) -> float:
        if time_s <= self.points[0][0]:
            return self.points[0][1]
        for (t0, i0), (t1, i1) in zip(self.points, self.points[1:]):
            if t0 <= time_s <= t1:
                frac = (time_s - t0) / (t1 - t0)
                return i0 + frac * (i1 - i0)
        return self.points[-1][1]

    def describe(self) -> str:
        return f"point series with {len(self.points)} points"


def profile_from_dict(data: dict, capacity_ah: float) -> CurrentProfile:
    """Build a profile from a scenario ``profile`` block.

    Supported types: ``constant`` (``c_rate`` or ``current_a``), ``pulse``
    (``c_rate``/``current_a``, ``on_s``, ``off_s``), ``segments``
    (``segments``: [{duration_s, c_rate|current_a}]) and ``points``
    (``points``: [[time_s, current_a], ...]).
    """
    kind = data.get("type")
    if kind == "constant":
        return ConstantCurrent(_current_value(data, capacity_ah))
    if kind == "pulse":
        return PulseProfile(
            on_current_a=_current_value(data, capacity_ah),
            on_duration_s=float(data["on_s"]),
            off_duration_s=float(data["off_s"]),
            off_current_a=float(data.get("off_current_a", 0.0)),
        )
    if kind == "segments":
        segments = tuple(
            (float(seg["duration_s"]), _current_value(seg, capacity_ah))
            for seg in data["segments"]
        )
        return SegmentProfile(segments)
    if kind == "points":
        points = tuple((float(t), float(i)) for t, i in data["points"])
        return PointsProfile(points)
    raise ValueError(f"unknown profile type {kind!r}")


def _current_value(data: dict, capacity_ah: float) -> float:
    if "current_a" in data:
        return float(data["current_a"])
    if "c_rate" in data:
        return float(data["c_rate"]) * capacity_ah
    raise ValueError("profile block needs 'current_a' or 'c_rate'")
