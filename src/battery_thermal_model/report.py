"""Report bundles: Markdown + HTML + CSV + PNG for one simulation."""

from __future__ import annotations

import html
from pathlib import Path

from .io_utils import write_timeseries_csv
from .metrics import Metrics, compute_metrics
from .plots import plot_temperature
from .simulation import SimulationResult

DISCLAIMER = (
    "Educational lumped-parameter model. Not a safety certification tool and "
    "not guidance for inducing thermal runaway in real hardware."
)


def _fmt(value: float | None, digits: int = 3) -> str:
    if value is None:
        return "not reached"
    return f"{value:.{digits}f}"


def metrics_markdown(name: str, result: SimulationResult, metrics: Metrics) -> str:
    """Render the metrics table as Markdown."""
    lines = [
        f"## {name}",
        "",
        f"- Profile: {result.profile_description}",
        f"- Cooling: {result.cooling.name} (h = {result.cooling.h_w_per_m2_k:.1f} W/(m2*K))",
        f"- Model: {result.config.model}, integrator: {result.config.integrator}, "
        f"dt = {result.config.dt_s:.2f} s",
        f"- Peak temperature: {metrics.peak_temp_c:.3f} degC",
        f"- Peak surface temperature: {metrics.peak_surface_temp_c:.3f} degC",
        f"- Max core-surface difference: {metrics.max_core_surface_delta_k:.3f} K",
        f"- Final temperature: {metrics.final_temp_c:.3f} degC",
        f"- Final SOC: {metrics.final_soc:.4f}",
        f"- Charge throughput: {metrics.charge_throughput_ah:.4f} Ah",
        f"- Total heat generated: {metrics.total_heat_j:.2f} J",
        f"- Total heat rejected: {metrics.total_heat_out_j:.2f} J",
        f"- Stored energy: {metrics.stored_energy_j:.2f} J",
        f"- Energy residual: {metrics.energy_residual_j:.4f} J "
        f"({metrics.energy_residual_percent:.4f} %)",
        f"- Mean heat generation: {metrics.mean_heat_w:.4f} W",
    ]
    for threshold, when in sorted(metrics.time_to_threshold_s.items()):
        lines.append(
            f"- Time to {threshold:.0f} degC (analysis marker): {_fmt(when, 1)}"
            + ("" if when is None else " s")
        )
    return "\n".join(lines)


def build_report_bundle(
    result: SimulationResult, out_dir: str | Path, name: str = "simulation"
) -> dict[str, Path]:
    """Write report.md, report.html, timeseries.csv and temperature.png."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    metrics = compute_metrics(result)

    csv_path = write_timeseries_csv(result, out_dir / "timeseries.csv")
    png_path = plot_temperature(result, out_dir / "temperature.png", title=name)

    md = "\n".join(
        [
            f"# Battery thermal report: {name}",
            "",
            f"_{DISCLAIMER}_",
            "",
            metrics_markdown(name, result, metrics),
            "",
            "Files: `timeseries.csv`, `temperature.png`.",
            "",
        ]
    )
    md_path = out_dir / "report.md"
    md_path.write_text(md, encoding="utf-8")

    html_body = html.escape(md).replace("\n", "<br>\n")
    html_path = out_dir / "report.html"
    html_path.write_text(
        "<!DOCTYPE html>\n<html><head><meta charset='utf-8'>"
        f"<title>{html.escape(name)}</title></head><body>"
        f"<pre>{html_body}</pre>"
        "<img src='temperature.png' alt='temperature plot'>"
        "</body></html>\n",
        encoding="utf-8",
    )
    return {"markdown": md_path, "html": html_path, "csv": csv_path, "png": png_path}
