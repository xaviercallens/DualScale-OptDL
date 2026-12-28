#!/usr/bin/env python3
"""Fail-closed Lean 4 build, axiom footprint, Wind-Egg, and 11-mutant verification harness for WP1.

Runs:
  1. Comment-stripped static scan across `lean/**/*.lean` (0 `sorry`, `admit`, `native_decide`,
     user `axiom`/`opaque`, or Wind-Egg vacuity).
  2. Clean `lake build` in `lean/`.
  3. Kernel `#print axioms` audit via `lake env lean DualScaleOptDL.lean` ensuring all 22 headline
     theorems depend ONLY on subsets of `{propext, Classical.choice, Quot.sound}`.
  4. Ephemeral counterfactual mutation suite (`M1`..`M11` from `docs/IMPLEMENTATION_PLAN.md` §3):
     copies `lean/` into an isolated temporary workspace (preserving `.lake` build cache for fast
     incremental checks), applies each targeted mutation (asserting exact substring match), and
     verifies the Lean 4 kernel rejects all 11/11 false theorems (`rc != 0`).
  5. Writes deterministic JSON receipt `lean/receipts/wp1_lean_receipt.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import NamedTuple


ALLOWED_AXIOMS: frozenset[str] = frozenset({"propext", "Classical.choice", "Quot.sound"})

FORBIDDEN_STATIC_RE = re.compile(
    r"(?<!\w)(?:sorry|admit|sorryAx|native_decide|implemented_by)(?!\w)"
    r"|^\s*(?:axiom|opaque)\s+\w+",
    re.MULTILINE,
)
WIND_EGG_RE = re.compile(
    r"\bdef\s+\w+[^\n]*?:\s*Prop\s*:=\s*True\b"
    r"|\b(?:theorem|lemma)\s+\w+[^\n]*?:\s*True\s*:="
)


class MutantSpec(NamedTuple):
    mutant_id: str
    rel_file: str
    description: str
    target: str
    replacement: str


MUTANTS: tuple[MutantSpec, ...] = (
    MutantSpec(
        "M1_TsirelsonFour",
        "DualScaleOptDL/FrustratedCycles.lean",
        "Replace Tsirelson squared bound 8 with classical bound 4",
        "(bornCHSHOf u0 u1 v0 v1) * (bornCHSHOf u0 u1 v0 v1) ≤ 8 := by",
        "(bornCHSHOf u0 u1 v0 v1) * (bornCHSHOf u0 u1 v0 v1) ≤ 4 := by",
    ),
    MutantSpec(
        "M2_DropUnitNorm",
        "DualScaleOptDL/FrustratedCycles.lean",
        "Drop unit-norm hypothesis H u0 u0 = 1 in born_tsirelson_sq_bound",
        "(hu0 : H u0 u0 = 1) (hu1 : H u1 u1 = 1)\n    (hv0 : H v0 v0 = 1) (hv1 : H v1 v1 = 1) :\n    (bornCHSHOf u0 u1 v0 v1) * (bornCHSHOf u0 u1 v0 v1) ≤ 8",
        "(hu0 : (0 : Rat) ≤ H u0 u0) (hu1 : H u1 u1 = 1)\n    (hv0 : H v0 v0 = 1) (hv1 : H v1 v1 = 1) :\n    (bornCHSHOf u0 u1 v0 v1) * (bornCHSHOf u0 u1 v0 v1) ≤ 8",
    ),
    MutantSpec(
        "M3_QuadraticFloor",
        "DualScaleOptDL/FrustratedCycles.lean",
        "Replace quartic symplectic floor 8/3 - δ⁴/6 by overly strong quadratic 8/3 - δ²",
        "(hfloor1 : δ * δ ≤ (omega u0 (J v1)) * (omega u0 (J v1))) :\n    bornWeightedOneThird u0 u1 v0 v1 ≤ (8 / 3 : Rat) - ((δ * δ) * (δ * δ)) / 6 := by",
        "(hfloor1 : δ * δ ≤ (omega u0 (J v1)) * (omega u0 (J v1))) :\n    bornWeightedOneThird u0 u1 v0 v1 ≤ (8 / 3 : Rat) - (δ * δ) := by",
    ),
    MutantSpec(
        "M4_DropPosWeights",
        "DualScaleOptDL/FrustratedCycles.lean",
        "Drop positivity 0 < w1 in series_resistance_necessity_rat",
        "theorem series_resistance_necessity_rat (w1 w2 w3 w4 : Rat)\n    (hw1 : 0 < w1)",
        "theorem series_resistance_necessity_rat (w1 w2 w3 w4 : Rat)\n    (hw1 : w1 ≤ 0)",
    ),
    MutantSpec(
        "M5_NonStrictThreshold",
        "DualScaleOptDL/FrustratedCycles.lean",
        "Weaken strict series-resistance inequality < to ≤ in series_resistance_necessity_rat",
        "(hstrict : w4⁻¹ < w1⁻¹ + w2⁻¹ + w3⁻¹) :",
        "(hstrict : w4⁻¹ ≤ w1⁻¹ + w2⁻¹ + w3⁻¹) :",
    ),
    MutantSpec(
        "M6_AlphaLeTwo",
        "DualScaleOptDL/FrustratedCycles.lean",
        "Tighten Ci_8[1,4] stability bound α ≤ 3 to false α ≤ 2",
        "isIndependentNat m.val = true → setCardNat m.val ≤ 3 := by",
        "isIndependentNat m.val = true → setCardNat m.val ≤ 2 := by",
    ),
    MutantSpec(
        "M7_DropBoundaryClosed",
        "DualScaleOptDL/HodgeFrustration.lean",
        "Weaken boundary_closed chain condition in FiniteComplex",
        "  boundary_closed :\n    ∀ (f : Fin nF) (u : Fin nV → Rat),\n      finSum (fun e => faceInc f e * (u (tgt e) - u (src e))) = 0",
        "  boundary_closed : True",
    ),
    MutantSpec(
        "M8_FlipAdjointSign",
        "DualScaleOptDL/HodgeFrustration.lean",
        "Flip sign in grad_div_adjoint (<grad u, ω> = -<u, div ω>)",
        "theorem grad_div_adjoint (K : FiniteComplex) (u : Fin K.nV → Rat) (ω : Fin K.nE → Rat) :\n    inner (grad K u) ω = inner u (div K ω) := by",
        "theorem grad_div_adjoint (K : FiniteComplex) (u : Fin K.nV → Rat) (ω : Fin K.nE → Rat) :\n    inner (grad K u) ω = -inner u (div K ω) := by",
    ),
    MutantSpec(
        "M9_BreakZ2Gauge",
        "DualScaleOptDL/HodgeFrustration.lean",
        "Drop ±1 IsSignField hypothesis in isingEnergy_gauge_invariant",
        "theorem isingEnergy_gauge_invariant (K : FiniteComplex)\n    (J : Fin K.nE → Rat) (s σ : Fin K.nV → Rat) (hs : IsSignField s) :",
        "theorem isingEnergy_gauge_invariant (K : FiniteComplex)\n    (J : Fin K.nE → Rat) (s σ : Fin K.nV → Rat) (hs : ∀ i, (0 : Rat) ≤ s i) :",
    ),
    MutantSpec(
        "M10_ClaimK3Balanced",
        "DualScaleOptDL/HodgeFrustration.lean",
        "Claim frustrated antiferromagnetic triangle K3 is balanced",
        "theorem triangleK3_afm_frustrated : ¬ IsBalanced triangleK3 afmK3 := by",
        "theorem triangleK3_afm_frustrated : IsBalanced triangleK3 afmK3 := by",
    ),
    MutantSpec(
        "M11_ClaimTreeHasCycle",
        "DualScaleOptDL/HodgeFrustration.lean",
        "Claim acyclic tree P3 admits a non-zero harmonic cycle",
        "theorem treeP3_harmonic_trivial (ω : Fin treeP3.nE → Rat) :\n    (InHarmonicSpace treeP3 ω → ω = vzero) ∧ InGradRange treeP3 ω := by",
        "theorem treeP3_harmonic_trivial (ω : Fin treeP3.nE → Rat) :\n    (InHarmonicSpace treeP3 ω → ω ≠ vzero) ∧ InGradRange treeP3 ω := by",
    ),
)


def strip_lean_comments_and_strings(src: str) -> str:
    out: list[str] = []
    i, n = 0, len(src)
    depth = 0
    in_str = False
    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if depth > 0:
            if ch == "/" and nxt == "-":
                depth += 1
                i += 2
            elif ch == "-" and nxt == "/":
                depth -= 1
                i += 2
            else:
                if ch == "\n":
                    out.append("\n")
                i += 1
            continue
        if in_str:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_str = False
            elif ch == "\n":
                out.append("\n")
            i += 1
            continue
        if ch == "/" and nxt == "-":
            depth = 1
            i += 2
            continue
        if ch == "-" and nxt == "-":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if ch == '"':
            in_str = True
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def parse_axiom_output(stdout: str) -> tuple[dict[str, list[str]], list[str]]:
    axioms_by_thm: dict[str, list[str]] = {}
    errors: list[str] = []
    dep_re = re.compile(r"'([^']+)'\s+depends on axioms:\s*\[([^\]]*)\]", re.MULTILINE)
    none_re = re.compile(r"'([^']+)'\s+does not depend on any axioms", re.MULTILINE)
    for m_none in none_re.finditer(stdout):
        axioms_by_thm[m_none.group(1)] = []
    for m_dep in dep_re.finditer(stdout):
        thm = m_dep.group(1)
        axs = [a.strip() for a in m_dep.group(2).replace("\n", " ").split(",") if a.strip()]
        axioms_by_thm[thm] = axs
        bad = [a for a in axs if a not in ALLOWED_AXIOMS]
        if bad:
            errors.append(f"{thm}: disallowed axioms {bad}")
    return axioms_by_thm, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify WP1 Lean 4 kernels and 11 mutants")
    parser.add_argument(
        "--lean-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
    )
    parser.add_argument(
        "--write-receipt",
        type=Path,
        default=None,
        help="Optional output path for JSON verification receipt",
    )
    args = parser.parse_args()

    lean_dir = args.lean_dir.resolve()
    env = os.environ.copy()
    elan_bin = Path.home() / ".elan" / "bin"
    if elan_bin.is_dir():
        env["PATH"] = f"{elan_bin}:{env.get('PATH', '')}"

    lean_files = sorted(
        p for p in lean_dir.rglob("*.lean") if ".lake" not in p.parts
    )
    if not lean_files:
        print("[FAIL] No .lean files found", file=sys.stderr)
        return 1

    # 1. Comment-stripped static scan
    file_hashes: dict[str, str] = {}
    for lf in lean_files:
        rel = lf.relative_to(lean_dir).as_posix()
        raw = lf.read_text(encoding="utf-8")
        file_hashes[rel] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        stripped = strip_lean_comments_and_strings(raw)
        m_forb = FORBIDDEN_STATIC_RE.search(stripped)
        if m_forb:
            print(f"[FAIL] Forbidden token '{m_forb.group(0).strip()}' in {rel}", file=sys.stderr)
            return 1
        m_wind = WIND_EGG_RE.search(stripped)
        if m_wind:
            print(f"[FAIL] Wind-Egg vacuity '{m_wind.group(0).strip()}' in {rel}", file=sys.stderr)
            return 1

    # 2. Clean `lake build`
    build_res = subprocess.run(
        ["lake", "build"],
        cwd=lean_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    if build_res.returncode != 0:
        print("[FAIL] lake build failed:\n" + build_res.stdout + build_res.stderr, file=sys.stderr)
        return 1

    # 3. Kernel `#print axioms` audit
    ax_res = subprocess.run(
        ["lake", "env", "lean", "DualScaleOptDL.lean"],
        cwd=lean_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if ax_res.returncode != 0:
        print("[FAIL] lake env lean DualScaleOptDL.lean failed:\n" + ax_res.stdout + ax_res.stderr, file=sys.stderr)
        return 1

    axioms_by_thm, ax_errors = parse_axiom_output(ax_res.stdout)
    if len(axioms_by_thm) < 22:
        print(f"[FAIL] Expected 22 #print axioms entries, got {len(axioms_by_thm)}", file=sys.stderr)
        return 1
    if ax_errors:
        for err in ax_errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1

    # 4. Counterfactual 11-mutant suite in isolated temp directory
    mutant_results: list[dict[str, object]] = []
    with tempfile.TemporaryDirectory(prefix="wp1_mutants_") as tmp_root:
        sandbox = Path(tmp_root) / "lean"
        shutil.copytree(lean_dir, sandbox)
        for spec in MUTANTS:
            target_file = sandbox / spec.rel_file
            original_text = target_file.read_text(encoding="utf-8")
            count = original_text.count(spec.target)
            if count != 1:
                print(
                    f"[FAIL] Mutant {spec.mutant_id}: target matched {count} times (expected 1) in {spec.rel_file}",
                    file=sys.stderr,
                )
                return 1
            mutated_text = original_text.replace(spec.target, spec.replacement, 1)
            target_file.write_text(mutated_text, encoding="utf-8")
            try:
                m_res = subprocess.run(
                    ["lake", "env", "lean", spec.rel_file],
                    cwd=sandbox,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
            finally:
                target_file.write_text(original_text, encoding="utf-8")

            killed = m_res.returncode != 0
            mutant_results.append(
                {
                    "id": spec.mutant_id,
                    "file": spec.rel_file,
                    "description": spec.description,
                    "exit_code": m_res.returncode,
                    "killed": killed,
                }
            )
            if not killed:
                print(f"[FAIL] Mutant {spec.mutant_id} SURVIVED!", file=sys.stderr)
                return 1

    ver_res = subprocess.run(["lean", "--version"], cwd=lean_dir, env=env, capture_output=True, text=True)
    receipt = {
        "prereg_id": "DSDL-WP1-01",
        "tier": "proposed Tier A (awaiting independent replay and T0 review)",
        "lean_version": ver_res.stdout.strip().splitlines()[0] if ver_res.stdout else "unknown",
        "files_sha256": file_hashes,
        "headline_theorems_checked": len(axioms_by_thm),
        "axioms_by_theorem": axioms_by_thm,
        "mutants_total": len(mutant_results),
        "mutants_killed": sum(1 for m in mutant_results if m["killed"]),
        "mutant_results": mutant_results,
        "status": "PASS",
    }

    if args.write_receipt is not None:
        args.write_receipt.parent.mkdir(parents=True, exist_ok=True)
        args.write_receipt.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(
        f"[PASS] WP1 Lean 4 verified: {len(axioms_by_thm)} theorems checked, "
        f"{len(mutant_results)}/{len(mutant_results)} counterfactual mutants killed (11 passed)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
