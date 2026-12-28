#!/usr/bin/env python3
"""Fail-closed exploratory hygiene, preregistration, Wind-Egg, and SHA-256 gate for DualScale-OptDL.

Standard library only (Python 3.11+). Zero external dependencies.
Checks:
  1. Strict pre-registration schema on every `prereg/*.json` (quantitative hypotheses,
     negative controls, kill criterion, limits, proposed tier, seed, executable input
     distribution, and sample-size / power justification).
  2. Static Lean 4 soundness scan on any `*.lean` file in the repository (rejects `sorry`,
     `admit`, `native_decide`, user `axiom`, `opaque`, and Wind-Egg vacuity patterns
     `def ... : Prop := True` or `theorem ... : True :=`).
  3. Overclaim vocabulary lint on `README.md` and operational `docs/` specifications
     (excludes `AGENTS.md`, `LL.md`, and `docs/SOURCE_AUDIT.md` which quote forbidden words
     as negative examples).
  4. Root directory hygiene (rejects stray shell-accident filenames such as `0,5`, `1`, `-`).
  5. Cryptographic `SHA256SUMS.txt` verification (when `--skip-sha256` is not passed).
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Sequence


REQUIRED_TOP_KEYS: tuple[str, ...] = (
    "id",
    "hypotheses",
    "negative_controls",
    "setup",
    "kill_criterion",
    "limits",
    "tier",
    "declared",
)

FORBIDDEN_PROSE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("forbidden 'zero axioms' claim", re.compile(r"\bzero\s+axioms\b|\bzéro\s+axiome", re.IGNORECASE)),
    ("forbidden 'fully verified' claim", re.compile(r"\bfully\s+verified\b|\bentièrement\s+vérifié", re.IGNORECASE)),
    ("forbidden 'guarantees/garantit' claim", re.compile(r"\bguarantees?\b|\bgarantit\b|\bgarantis?\b|\bgarantissant\b", re.IGNORECASE)),
)

PROSE_LINT_EXEMPT: frozenset[str] = frozenset({
    "AGENTS.md",
    "LL.md",
    "docs/SOURCE_AUDIT.md",
})

WIND_EGG_PROP_RE = re.compile(r"\bdef\s+\w+[^\n]*?:\s*Prop\s*:=\s*True\b")
VACUOUS_THM_RE = re.compile(r"\b(?:theorem|lemma)\s+\w+[^\n]*?:\s*True\s*:=")
LEAN_FORBIDDEN_TOKEN_RE = re.compile(
    r"(?<!\w)(?:sorry|admit|sorryAx|native_decide|implemented_by)(?!\w)"
    r"|^\s*(?:axiom|opaque)\s+\w+",
    re.MULTILINE,
)

STRAY_ROOT_NAME_RE = re.compile(r"^(?:[-0-9,._]+|tmp|temp|out|err)$")
ALLOWED_ROOT_DOTFILES: frozenset[str] = frozenset({".git", ".gitignore", ".github"})


def strip_lean_comments_and_strings(src: str) -> str:
    """Remove `-- ...` line comments, `/- ... -/` block comments, and string literals."""
    out: list[str] = []
    i = 0
    n = len(src)
    block_depth = 0
    in_string = False
    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if block_depth > 0:
            if ch == "/" and nxt == "-":
                block_depth += 1
                i += 2
            elif ch == "-" and nxt == "/":
                block_depth -= 1
                i += 2
            else:
                if ch == "\n":
                    out.append("\n")
                i += 1
            continue
        if in_string:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_string = False
            elif ch == "\n":
                out.append("\n")
            i += 1
            continue
        if ch == "/" and nxt == "-":
            block_depth = 1
            i += 2
            continue
        if ch == "-" and nxt == "-":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if ch == '"':
            in_string = True
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def check_prereg_file(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"{path}: invalid JSON ({exc})"]

    if not isinstance(data, dict):
        return [f"{path}: root JSON value must be an object"]

    for key in REQUIRED_TOP_KEYS:
        if key not in data:
            errors.append(f"{path}: missing required key '{key}'")

    tier = str(data.get("tier", ""))
    if not tier.lower().startswith("proposed "):
        errors.append(f"{path}: 'tier' must start with 'proposed ' (no pre-promoted tier)")

    hyps = data.get("hypotheses")
    if not isinstance(hyps, list) or len(hyps) == 0:
        errors.append(f"{path}: 'hypotheses' must be a non-empty list")
    else:
        for idx, h in enumerate(hyps):
            text = json.dumps(h, ensure_ascii=False)
            if not re.search(r"\d", text):
                errors.append(f"{path}: hypothesis[{idx}] lacks a quantitative number")

    ncs = data.get("negative_controls")
    if not isinstance(ncs, list) or len(ncs) == 0:
        errors.append(f"{path}: 'negative_controls' must be a non-empty list")
    else:
        for idx, nc in enumerate(ncs):
            if not isinstance(nc, dict) or not str(nc.get("expected_outcome", "")).strip():
                errors.append(f"{path}: negative_controls[{idx}] missing non-empty 'expected_outcome'")

    setup = data.get("setup")
    if not isinstance(setup, dict):
        errors.append(f"{path}: 'setup' must be an object")
    else:
        if "seed" not in setup or not isinstance(setup["seed"], int):
            errors.append(f"{path}: 'setup.seed' must be an integer")
        dist_keys = ("input_distribution", "sampling_distribution", "transmitted_points", "sampling", "distribution")
        dist_val = next((str(setup[k]).strip() for k in dist_keys if k in setup and str(setup[k]).strip()), "")
        if not dist_val:
            errors.append(f"{path}: 'setup' missing executable input/sampling distribution field")
        power_val = str(setup.get("sample_size_justification", "")).strip()
        if len(power_val) < 20 or not re.search(r"\d", power_val):
            errors.append(f"{path}: 'setup.sample_size_justification' must provide a quantitative justification")

    kc = data.get("kill_criterion")
    if not kc or (isinstance(kc, dict) and not str(kc.get("condition", "")).strip()):
        errors.append(f"{path}: 'kill_criterion' must specify a non-empty condition")

    limits = data.get("limits")
    if not isinstance(limits, list) or len(limits) == 0:
        errors.append(f"{path}: 'limits' must be a non-empty list stating what is NOT established")

    return errors


def check_lean_file(path: Path) -> list[str]:
    errors: list[str] = []
    raw = path.read_text(encoding="utf-8")
    cleaned = strip_lean_comments_and_strings(raw)
    if WIND_EGG_PROP_RE.search(cleaned):
        errors.append(f"{path}: Wind-Egg vacuous definition detected ('def ... : Prop := True')")
    if VACUOUS_THM_RE.search(cleaned):
        errors.append(f"{path}: vacuous ': True' theorem/lemma detected")
    for match in LEAN_FORBIDDEN_TOKEN_RE.finditer(cleaned):
        line_no = cleaned.count("\n", 0, match.start()) + 1
        token = match.group(0).strip()
        errors.append(f"{path}:{line_no}: forbidden Lean token '{token}'")
    return errors


def check_prose_file(root: Path, path: Path) -> list[str]:
    rel = path.relative_to(root).as_posix()
    if rel in PROSE_LINT_EXEMPT:
        return []
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    for idx, line in enumerate(text.splitlines(), start=1):
        for label, pat in FORBIDDEN_PROSE_PATTERNS:
            if pat.search(line):
                errors.append(f"{rel}:{idx}: {label} -> {line.strip()[:120]}")
    return errors


def check_root_hygiene(root: Path) -> list[str]:
    errors: list[str] = []
    for entry in root.iterdir():
        name = entry.name
        if name.startswith(".") and name not in ALLOWED_ROOT_DOTFILES:
            errors.append(f"unexpected hidden root entry: {name}")
        elif not name.startswith(".") and STRAY_ROOT_NAME_RE.match(name):
            errors.append(f"stray root file/directory detected: {name}")
    return errors


def check_sha256sums(root: Path) -> list[str]:
    manifest = root / "SHA256SUMS.txt"
    if not manifest.is_file():
        return ["SHA256SUMS.txt is missing at repository root"]
    errors: list[str] = []
    lines = [ln.strip() for ln in manifest.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        return ["SHA256SUMS.txt is empty"]
    for line_no, ln in enumerate(lines, start=1):
        parts = ln.split()
        if len(parts) != 2 or len(parts[0]) != 64:
            errors.append(f"SHA256SUMS.txt:{line_no}: malformed entry '{ln}'")
            continue
        expected_hash, rel_path = parts
        target = root / rel_path
        if not target.is_file():
            errors.append(f"SHA256SUMS.txt:{line_no}: missing referenced file '{rel_path}'")
            continue
        actual_hash = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            errors.append(
                f"SHA256SUMS.txt:{line_no}: hash mismatch for '{rel_path}' "
                f"(expected {expected_hash[:12]}..., got {actual_hash[:12]}...)"
            )
    return errors


def run_gate(root: Path, skip_sha256: bool = False) -> list[str]:
    errors: list[str] = []
    errors.extend(check_root_hygiene(root))

    prereg_dir = root / "prereg"
    prereg_files = sorted(prereg_dir.glob("*.json")) if prereg_dir.is_dir() else []
    if not prereg_files:
        errors.append("no pre-registration JSON found under prereg/*.json")
    for pf in prereg_files:
        errors.extend(check_prereg_file(pf))

    for lf in sorted(root.rglob("*.lean")):
        if ".git" not in lf.parts:
            errors.extend(check_lean_file(lf))

    md_targets: list[Path] = []
    if (root / "README.md").is_file():
        md_targets.append(root / "README.md")
    if (root / "docs").is_dir():
        md_targets.extend(sorted((root / "docs").glob("*.md")))
    for mf in md_targets:
        errors.extend(check_prose_file(root, mf))

    if not skip_sha256:
        errors.extend(check_sha256sums(root))

    return errors


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="DualScale-OptDL fail-closed exploratory gate")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--strict", action="store_true", help="Enable strict fail-closed verification")
    parser.add_argument("--skip-sha256", action="store_true", help="Skip SHA256SUMS.txt check during pre-seal pass")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    errors = run_gate(root, skip_sha256=args.skip_sha256)
    if errors:
        print(f"[FAIL] DualScale-OptDL exploratory gate found {len(errors)} violation(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"[PASS] DualScale-OptDL exploratory gate clean on {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
