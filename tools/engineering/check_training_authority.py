"""Verify that standing and locomotion CLIs reject inspection configurations."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from robot_twin.engineering.model_bundle import sha256_file

ROOT = Path(__file__).resolve().parents[2]
DESIGN = ROOT / "design/appearance-v1"
CASES = (
    ("train", "appearance_target.config.json"),
    ("train_locomotion", "appearance_target.config.json"),
    ("train", "body-candidate-motor-standing.config.json"),
)


def main():
    sources = {Path(__file__), ROOT / "src/robot_twin/engineering/training_gate.py"}
    rows = []
    with TemporaryDirectory(prefix="pokebot-authority-") as scratch:
        for index, (module, name) in enumerate(CASES):
            config = DESIGN / name
            run = Path(scratch) / f"run-{index}"
            sources.update({config, ROOT / f"src/robot_twin/{module}.py"})
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    f"robot_twin.{module}",
                    "--config",
                    str(config),
                    "--run-dir",
                    str(run),
                    "--steps",
                    "1",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            rejected = "explicitly has no training authority" in result.stderr
            rows.append(
                {
                    "entrypoint": f"robot_twin.{module}",
                    "config": config.relative_to(ROOT).as_posix(),
                    "exit_code": result.returncode,
                    "rejected_before_creating_run_directory": not run.exists(),
                    "expected_rejection_message_present": rejected,
                    "passed": result.returncode == 2 and rejected and not run.exists(),
                }
            )
    passed = all(row["passed"] for row in rows)
    report = {
        "status": "EXPLICIT_INSPECTION_PROFILE_REJECTION_VERIFIED" if passed else "FAIL",
        "checks": rows,
        "source_sha256": {p.relative_to(ROOT).as_posix(): sha256_file(p) for p in sorted(sources)},
        "limitations": [
            "Negative veto only. Historical configs without the declaration retain research behavior."
        ],
    }
    (DESIGN / "training-authority-check.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps({"passed": passed, "checks": rows}))
    return passed


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
