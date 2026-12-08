"""Command-line interface.

Subcommands:
- ``simulate``: run one scenario JSON, print metrics, optionally write CSV.
- ``compare-cooling``: run one scenario under every cooling strategy.
- ``validate``: run the hand-calculation validation suite.
- ``report``: build a Markdown/HTML/CSV/PNG report bundle for one scenario.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .cooling import get_cooling, list_cooling
from .io_utils import build_from_scenario, load_scenario, write_rows_csv, write_timeseries_csv
from .metrics import compare_cooling_metrics, compute_metrics
from .pack import scale_to_pack
from .plots import plot_cooling_comparison
from .report import build_report_bundle, metrics_markdown
from .simulation import run_simulation
from .validation import format_validation_report, run_validations


def _run_scenario(scenario_path: str):
    scenario = load_scenario(scenario_path)
    cell, cooling, profile, config = build_from_scenario(scenario)
    result = run_simulation(cell, cooling, profile, config)
    return scenario, result


def cmd_simulate(args: argparse.Namespace) -> int:
    scenario, result = _run_scenario(args.scenario)
    metrics = compute_metrics(result)
    name = scenario.get("name", Path(args.scenario).stem)
    print(metrics_markdown(name, result, metrics))
    n_cells = int(scenario.get("n_cells", 1))
    if n_cells > 1:
        pack = scale_to_pack(result, n_cells)
        print(f"- Pack ({pack.n_cells} identical cells): total heat "
              f"{pack.total_heat_j:.2f} J, mean pack heat {pack.mean_pack_heat_w:.4f} W")
        print(f"- Pack assumption: {pack.assumption}")
    if args.csv:
        write_timeseries_csv(result, args.csv)
        print(f"CSV written to {args.csv}")
    return 0


def cmd_compare_cooling(args: argparse.Namespace) -> int:
    scenario = load_scenario(args.scenario)
    cell, _cooling, profile, config = build_from_scenario(scenario)
    results = {}
    for name in list_cooling():
        if name == "adiabatic":
            continue
        results[name] = run_simulation(cell, get_cooling(name), profile, config)
    rows = compare_cooling_metrics(results)
    for row in rows:
        t45 = row["time_to_45c_s"]
        print(
            f"{row['cooling']:<12} h={row['h_w_per_m2_k']:>6.1f} "
            f"peak={row['peak_temp_c']:.3f} degC final={row['final_temp_c']:.3f} degC "
            f"time_to_45C={'not reached' if t45 is None else f'{t45:.1f} s'}"
        )
    if args.out_dir:
        out_dir = Path(args.out_dir)
        write_rows_csv(rows, out_dir / "cooling_comparison.csv")
        plot_cooling_comparison(results, out_dir / "cooling_comparison.png")
        print(f"Comparison files written to {out_dir}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    cases = run_validations()
    print(format_validation_report(cases))
    if args.json:
        payload = [
            {
                "name": case.name,
                "expected": case.expected,
                "simulated": case.simulated,
                "abs_error": case.abs_error,
                "tolerance": case.tolerance,
                "unit": case.unit,
                "passed": case.passed,
            }
            for case in cases
        ]
        Path(args.json).write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"JSON written to {args.json}")
    return 0 if all(case.passed for case in cases) else 1


def cmd_report(args: argparse.Namespace) -> int:
    scenario, result = _run_scenario(args.scenario)
    name = scenario.get("name", Path(args.scenario).stem)
    files = build_report_bundle(result, args.out_dir, name=name)
    for kind, path in files.items():
        print(f"{kind}: {path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="battery-thermal-model",
        description="Lumped Li-ion battery thermal model (educational).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sim = sub.add_parser("simulate", help="run one scenario")
    sim.add_argument("scenario")
    sim.add_argument("--csv", default=None, help="optional CSV output path")
    sim.set_defaults(func=cmd_simulate)

    comp = sub.add_parser("compare-cooling", help="compare cooling strategies")
    comp.add_argument("scenario")
    comp.add_argument("--out-dir", default=None)
    comp.set_defaults(func=cmd_compare_cooling)

    val = sub.add_parser("validate", help="run hand-calculation validations")
    val.add_argument("--json", default=None, help="optional JSON output path")
    val.set_defaults(func=cmd_validate)

    rep = sub.add_parser("report", help="build a report bundle")
    rep.add_argument("scenario")
    rep.add_argument("--out-dir", required=True)
    rep.set_defaults(func=cmd_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
