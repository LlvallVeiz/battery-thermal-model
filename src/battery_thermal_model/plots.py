"""Temperature plots as PNG files (matplotlib, headless Agg backend)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .simulation import SimulationResult  # noqa: E402


def plot_temperature(result: SimulationResult, path: str | Path, title: str = "") -> Path:
    """Plot temperature (and surface temperature for two-node runs) vs time."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    minutes = result.time_s / 60.0
    label = "core temperature" if result.config.model == "two_node" else "cell temperature"
    ax.plot(minutes, result.temp_c, label=label, linewidth=1.8)
    if result.config.model == "two_node":
        ax.plot(minutes, result.surface_temp_c, label="surface temperature", linewidth=1.4)
    ax.axhline(result.config.ambient_c, color="gray", linestyle="--", linewidth=1.0,
               label="sink temperature")
    for threshold in (45.0, 60.0):
        ax.axhline(threshold, color="red", linestyle=":", linewidth=1.0)
    ax.set_xlabel("time (min)")
    ax.set_ylabel("temperature (degC)")
    ax.set_title(title or "Cell temperature")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return path


def plot_cooling_comparison(
    results: dict[str, SimulationResult], path: str | Path, title: str = ""
) -> Path:
    """Plot temperature curves for several cooling strategies on one axes."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for name, result in results.items():
        ax.plot(result.time_s / 60.0, result.temp_c, label=name, linewidth=1.6)
    ax.set_xlabel("time (min)")
    ax.set_ylabel("temperature (degC)")
    ax.set_title(title or "Cooling strategy comparison")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return path


def plot_current_and_heat(result: SimulationResult, path: str | Path, title: str = "") -> Path:
    """Plot current and heat generation on twin axes."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    minutes = result.time_s / 60.0
    ax.plot(minutes, result.current_a, color="tab:blue", label="current (A)")
    ax.set_xlabel("time (min)")
    ax.set_ylabel("current (A)", color="tab:blue")
    ax2 = ax.twinx()
    ax2.plot(minutes, result.heat_w, color="tab:orange", label="heat (W)")
    ax2.set_ylabel("heat generation (W)", color="tab:orange")
    ax.set_title(title or "Current and heat generation")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return path
