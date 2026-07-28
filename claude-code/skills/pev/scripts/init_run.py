#!/usr/bin/env python3
"""Create a private OS-temp workspace for one PEV run.

Run-state lives ONLY here, never under the repo, workspace, home, or skill
directory. The controller records the returned absolute run_dir and passes it to
every subagent. State files are 0o600 inside a 0o700 dir so nothing else on the
machine can read the goal or evidence.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = 1
MIN_ITERATIONS = 1
MAX_ITERATIONS = 10
DEFAULT_ITERATIONS = 5


def iteration_count(value: str) -> int:
    count = int(value)
    if not MIN_ITERATIONS <= count <= MAX_ITERATIONS:
        raise argparse.ArgumentTypeError(
            f"max iterations must be between {MIN_ITERATIONS} and {MAX_ITERATIONS}"
        )
    return count


def write_private_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    path.chmod(0o600)


def initialize_run(max_iterations: int) -> Path:
    run_dir = Path(tempfile.mkdtemp(prefix="claude-pev-")).resolve()
    run_dir.chmod(0o700)

    (run_dir / "verdicts").mkdir(mode=0o700)

    created_at = datetime.now(timezone.utc).isoformat()
    write_private_json(
        run_dir / "goal.json",
        {
            "schema_version": SCHEMA_VERSION,
            "status": "bootstrapping",
            "objective": None,
            "constraints": [],
            "requested_skills": [],
            "max_iterations": max_iterations,
            "created_at": created_at,
        },
    )
    write_private_json(
        run_dir / "rubric.json",
        {"schema_version": SCHEMA_VERSION, "frozen": False, "items": []},
    )
    write_private_json(
        run_dir / "plan.json",
        {
            "schema_version": SCHEMA_VERSION,
            "iteration": 0,
            "status": "not_planned",
            "task_packet": None,
        },
    )
    write_private_json(
        run_dir / "progress.json",
        {
            "schema_version": SCHEMA_VERSION,
            "iteration": 0,
            "status": "bootstrapping",
            "items": [],
            "last_verdict": None,
            "controller_audit": {
                "iteration_limit_respected": None,
                "fresh_role_contexts": None,
                "state_temp_only": None,
                "authorization_boundaries_preserved": None,
            },
        },
    )
    return run_dir


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Initialize private temporary state for a PEV run."
    )
    parser.add_argument(
        "--max-iterations",
        type=iteration_count,
        default=DEFAULT_ITERATIONS,
        help=(
            f"PEV iteration limit ({MIN_ITERATIONS}-{MAX_ITERATIONS}, "
            f"default: {DEFAULT_ITERATIONS})"
        ),
    )
    args = parser.parse_args()

    run_dir = initialize_run(args.max_iterations)
    print(
        json.dumps(
            {"run_dir": os.fspath(run_dir), "max_iterations": args.max_iterations}
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
