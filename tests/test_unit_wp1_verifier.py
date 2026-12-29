"""Unit tests for the WP1 Lean 4 static scanner, axiom parser, and 11-mutant specification harness."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lean.scripts import verify_wp1_lean as v1


class WP1VerifierUnitTests(unittest.TestCase):
    def test_strip_lean_comments_handles_nested_blocks_line_comments_and_escaped_strings(self) -> None:
        stub = "sor" + "ry"
        ax_kw = "axi" + "om"
        sample = (
            f"-- single line comment mentioning {stub}\n"
            f"/- outer block /- nested {stub} and {ax_kw} bad -/ still comment\n"
            "   end of outer block -/\n"
            f'def msg : String := "quoted \\"{stub}\\" inside string"\n'
            "theorem clean_thm : 1 + 1 = 2 := rfl\n"
        )
        stripped = v1.strip_lean_comments_and_strings(sample)
        self.assertEqual(sample.count("\n"), stripped.count("\n"))
        self.assertIsNone(v1.FORBIDDEN_STATIC_RE.search(stripped))
        self.assertIn("theorem clean_thm", stripped)

    def test_forbidden_static_regex_catches_stubs_user_axioms_and_opaques(self) -> None:
        bad_snippets = [
            "theorem t1 : 1 = 1 := by " + "sor" + "ry",
            "theorem t2 : 1 = 1 := by " + "adm" + "it",
            "theorem t3 : 1 = 1 := by " + "native_" + "decide",
            "@[implemented_" + "by fastFn] def slowFn (x : Nat) : Nat := x",
            "  " + "axi" + "om user_ax : False",
            "opa" + "que secret_const : Nat",
        ]
        for src in bad_snippets:
            cleaned = v1.strip_lean_comments_and_strings(src)
            self.assertIsNotNone(v1.FORBIDDEN_STATIC_RE.search(cleaned), msg=f"missed forbidden snippet: {src}")

        # Legitimate substrings inside identifiers must not false-positive
        safe_src = "def admissible_step (opaque_tag : Nat) : Nat := opaque_tag + 1\n"
        self.assertIsNone(v1.FORBIDDEN_STATIC_RE.search(v1.strip_lean_comments_and_strings(safe_src)))

    def test_wind_egg_regex_catches_vacuous_prop_and_true_theorems(self) -> None:
        vacuous_1 = "def FakeClaim (n : Nat) : Prop := True\n"
        vacuous_2 = "theorem fake_thm (x : Int) : True := trivial\n"
        vacuous_3 = "lemma fake_lem : True := by trivial\n"
        for vac in (vacuous_1, vacuous_2, vacuous_3):
            self.assertIsNotNone(v1.WIND_EGG_RE.search(vac))

        real_prop = "def IsBalanced (x : Int) : Prop := x = 1\n"
        self.assertIsNone(v1.WIND_EGG_RE.search(real_prop))

    def test_parse_axiom_output_multiline_and_axiom_free_theorems(self) -> None:
        sample_stdout = (
            "info: DualScaleOptDL.lean:18:0: 'Pkg.chsh_graph' depends on axioms: [propext, Quot.sound]\n"
            "info: DualScaleOptDL.lean:19:0: 'Pkg.pure_rfl' does not depend on any axioms\n"
            "info: DualScaleOptDL.lean:22:0: 'Pkg.multiline_thm' depends on axioms: [propext,\n"
            " Classical.choice,\n"
            " Quot.sound]\n"
        )
        by_thm, errors = v1.parse_axiom_output(sample_stdout)
        self.assertEqual(errors, [])
        self.assertEqual(by_thm["Pkg.chsh_graph"], ["propext", "Quot.sound"])
        self.assertEqual(by_thm["Pkg.pure_rfl"], [])
        self.assertEqual(by_thm["Pkg.multiline_thm"], ["propext", "Classical.choice", "Quot.sound"])

    def test_parse_axiom_output_flags_unauthorized_axioms_fail_closed(self) -> None:
        forged_ax = "sor" + "ryAx"
        bad_stdout = (
            f"'Pkg.broken_thm' depends on axioms: [propext, {forged_ax}]\n"
            "'Pkg.native_thm' depends on axioms: [Lean.ofReduceBool]\n"
        )
        by_thm, errors = v1.parse_axiom_output(bad_stdout)
        self.assertEqual(len(by_thm), 2)
        self.assertEqual(len(errors), 2)
        self.assertIn("Pkg.broken_thm", errors[0])
        self.assertIn("Pkg.native_thm", errors[1])

    def test_all_eleven_mutant_targets_match_uniquely_in_live_lean_sources(self) -> None:
        lean_dir = REPO_ROOT / "lean"
        self.assertEqual(len(v1.MUTANTS), 11)
        seen_ids: set[str] = set()
        for spec in v1.MUTANTS:
            self.assertNotIn(spec.mutant_id, seen_ids)
            seen_ids.add(spec.mutant_id)
            src_file = lean_dir / spec.rel_file
            self.assertTrue(src_file.is_file(), msg=f"missing {src_file}")
            text = src_file.read_text(encoding="utf-8")
            self.assertEqual(
                text.count(spec.target),
                1,
                msg=f"{spec.mutant_id} must match uniquely in {spec.rel_file}",
            )
            self.assertNotEqual(spec.target, spec.replacement)

    def test_wp1_receipt_hashes_match_live_lean_files(self) -> None:
        lean_dir = REPO_ROOT / "lean"
        receipt_path = lean_dir / "receipts" / "wp1_lean_receipt.json"
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        self.assertEqual(receipt["status"], "PASS")
        self.assertEqual(receipt["headline_theorems_checked"], 22)
        self.assertEqual(receipt["mutants_total"], 11)
        self.assertEqual(receipt["mutants_killed"], 11)

        for rel, recorded_sha in receipt["files_sha256"].items():
            live_sha = hashlib.sha256((lean_dir / rel).read_bytes()).hexdigest()
            self.assertEqual(live_sha, recorded_sha, msg=f"SHA-256 drift on lean/{rel}")

        for thm, axs in receipt["axioms_by_theorem"].items():
            for ax in axs:
                self.assertIn(ax, v1.ALLOWED_AXIOMS, msg=f"disallowed axiom {ax} in {thm}")


if __name__ == "__main__":
    unittest.main()
