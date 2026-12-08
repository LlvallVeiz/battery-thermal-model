"""Run the hand-calculation validation suite and print the report."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from battery_thermal_model.validation import format_validation_report, run_validations  # noqa: E402


def main() -> int:
    cases = run_validations()
    print(format_validation_report(cases))
    return 0 if all(case.passed for case in cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
