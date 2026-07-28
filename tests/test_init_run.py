from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = {
    "codex": REPO_ROOT / "codex" / "skills" / "pev" / "scripts" / "init_run.py",
    "claude-code": REPO_ROOT / "claude-code" / "skills" / "pev" / "scripts" / "init_run.py",
}


class InitRunTests(unittest.TestCase):
    def test_creates_private_state_only_in_os_temp(self) -> None:
        for runtime, script in SCRIPTS.items():
            with self.subTest(runtime=runtime):
                with tempfile.TemporaryDirectory(prefix="pev-test-cwd-") as cwd:
                    result = subprocess.run(
                        [sys.executable, str(script), "--max-iterations", "8"],
                        cwd=cwd,
                        check=True,
                        capture_output=True,
                        text=True,
                    )

                    receipt = json.loads(result.stdout)
                    run_dir = Path(receipt["run_dir"]).resolve()
                    self.addCleanup(shutil.rmtree, run_dir, True)

                    self.assertEqual(
                        run_dir.parent, Path(tempfile.gettempdir()).resolve()
                    )
                    self.assertEqual(receipt["max_iterations"], 8)
                    self.assertEqual(list(Path(cwd).iterdir()), [])
                    self.assertEqual(
                        {path.name for path in run_dir.iterdir()},
                        {"goal.json", "rubric.json", "plan.json", "progress.json", "verdicts"},
                    )

                    goal = json.loads((run_dir / "goal.json").read_text(encoding="utf-8"))
                    self.assertEqual(goal["max_iterations"], 8)
                    self.assertIsNone(goal["objective"])

                    progress = json.loads(
                        (run_dir / "progress.json").read_text(encoding="utf-8")
                    )
                    self.assertEqual(
                        set(progress["controller_audit"]),
                        {
                            "iteration_limit_respected",
                            "fresh_role_contexts",
                            "state_temp_only",
                            "authorization_boundaries_preserved",
                        },
                    )
                    self.assertTrue(
                        all(v is None for v in progress["controller_audit"].values())
                    )

                    self.assertEqual(run_dir.stat().st_mode & 0o777, 0o700)
                    self.assertEqual(
                        (run_dir / "goal.json").stat().st_mode & 0o777, 0o600
                    )

    def test_rejects_iteration_limit_outside_contract(self) -> None:
        for runtime, script in SCRIPTS.items():
            with self.subTest(runtime=runtime):
                result = subprocess.run(
                    [sys.executable, str(script), "--max-iterations", "11"],
                    check=False,
                    capture_output=True,
                    text=True,
                )

                self.assertNotEqual(result.returncode, 0)
                self.assertIn("must be between 1 and 10", result.stderr)


if __name__ == "__main__":
    unittest.main()
