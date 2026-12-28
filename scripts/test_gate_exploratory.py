#!/usr/bin/env python3
"""Unit tests and planted negative controls for `scripts/gate_exploratory.py`."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import gate_exploratory as gate  # noqa: E402


def _make_valid_sandbox(tmp: Path) -> None:
    (tmp / "prereg").mkdir()
    (tmp / "docs").mkdir()
    readme = tmp / "README.md"
    readme.write_text(
        "# Exploratory Project\nThe proof depends only on propext, Classical.choice, Quot.sound.\n",
        encoding="utf-8",
    )
    prereg = tmp / "prereg" / "TEST-01.json"
    prereg.write_text(
        json.dumps(
            {
                "id": "TEST-01",
                "declared": "2026-12-28",
                "tier": "proposed Tier X (awaiting review)",
                "hypotheses": [{"id": "H1", "target": "delta_loss <= -0.02"}],
                "negative_controls": [{"id": "NC1", "expected_outcome": "A/A drift <= 0.03"}],
                "setup": {
                    "seed": 20261228,
                    "input_distribution": "uniform over 240 E8 roots (exact 1/240 each)",
                    "sample_size_justification": "n = 40 paired runs gives >= 80% power for 0.75 -> 0.35.",
                },
                "kill_criterion": {"condition": "paired McNemar p >= 0.05"},
                "limits": ["Does not prove P != NP."],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    h_readme = hashlib.sha256(readme.read_bytes()).hexdigest()
    h_prereg = hashlib.sha256(prereg.read_bytes()).hexdigest()
    (tmp / "SHA256SUMS.txt").write_text(
        f"{h_readme}  README.md\n{h_prereg}  prereg/TEST-01.json\n",
        encoding="utf-8",
    )


class GateExploratoryTests(unittest.TestCase):
    def test_positive_control_valid_sandbox_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _make_valid_sandbox(tmp)
            self.assertEqual(gate.run_gate(tmp), [])

    def test_negative_control_1_prereg_missing_power_and_distribution_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _make_valid_sandbox(tmp)
            bad = json.loads((tmp / "prereg" / "TEST-01.json").read_text(encoding="utf-8"))
            del bad["setup"]["input_distribution"]
            bad["setup"]["sample_size_justification"] = "enough"
            bad["tier"] = "Tier A"
            (tmp / "prereg" / "TEST-01.json").write_text(json.dumps(bad), encoding="utf-8")
            errs = gate.run_gate(tmp, skip_sha256=True)
            self.assertTrue(any("proposed " in e for e in errs))
            self.assertTrue(any("distribution" in e for e in errs))
            self.assertTrue(any("sample_size_justification" in e for e in errs))

    def test_negative_control_2_planted_lean_wind_egg_and_sorry_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _make_valid_sandbox(tmp)
            lean_file = tmp / "WindEgg.lean"
            lean_file.write_text(
                "-- sorry in a comment is fine\n"
                "def uniformBound : Prop := True\n"
                "axiom sneaky : False\n"
                "theorem fake_thm : 1 = 2 := by sorry\n",
                encoding="utf-8",
            )
            errs = gate.run_gate(tmp, skip_sha256=True)
            self.assertTrue(any("Wind-Egg" in e for e in errs))
            self.assertTrue(any("axiom sneaky" in e for e in errs))
            self.assertTrue(any("sorry" in e for e in errs))

    def test_negative_control_3_forbidden_overclaim_wording_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _make_valid_sandbox(tmp)
            (tmp / "docs" / "SPEC.md").write_text(
                "This solver is fully verified with zero axioms and guarantees convergence.\n",
                encoding="utf-8",
            )
            errs = gate.run_gate(tmp, skip_sha256=True)
            self.assertGreaterEqual(len(errs), 3)

    def test_negative_control_4_stray_file_and_sha256_tamper_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _make_valid_sandbox(tmp)
            (tmp / "0,5").write_text("heredoc accident", encoding="utf-8")
            (tmp / "README.md").write_text("# Tampered after seal\n", encoding="utf-8")
            errs = gate.run_gate(tmp, skip_sha256=False)
            self.assertTrue(any("stray root" in e for e in errs))
            self.assertTrue(any("hash mismatch" in e for e in errs))

    def test_live_repository_passes_pre_seal_checks(self) -> None:
        errs = gate.run_gate(REPO_ROOT, skip_sha256=True)
        self.assertEqual(errs, [], f"Live repository failed gate checks: {errs}")


if __name__ == "__main__":
    unittest.main()
