#!/usr/bin/env python3
"""Fail-closed Porte G4 roadmap completion, external-brief-gate, and archival metadata verifier (Python 3.11+ stdlib)."""

from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path
from typing import Sequence

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from scripts.gate_exploratory import FORBIDDEN_PROSE_PATTERNS

AUDITED_ZENODO_DOIS: frozenset[str] = frozenset({
    "10.5281/zenodo.22161523", "10.5281/zenodo.22748040", "10.5281/zenodo.22841095",
    "10.5281/zenodo.23123923", "10.5281/zenodo.23285631", "10.5281/zenodo.23293429",
    "10.5281/zenodo.23295142", "10.5281/zenodo.23300156", "10.5281/zenodo.23708332",
    "10.5281/zenodo.23721616", "10.5281/zenodo.24216837", "10.5281/zenodo.24534472",
    "10.5281/zenodo.24539567", "10.5281/zenodo.24682681", "10.5281/zenodo.25293463",
    "10.5281/zenodo.25369457", "10.5281/zenodo.25485659", "10.5281/zenodo.25561187",
    "10.5281/zenodo.25570822", "10.5281/zenodo.25570824", "10.5281/zenodo.25570825",
})
ZENODO_DOI_RE = re.compile(r"10\.5281/zenodo\.\d+")

EXTRA_FORBIDDEN_PROSE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("forbidden 'guarant*/garant*' claim", re.compile(r"\bguarant\w*\b|\bgarant(?:i|ie|is|ies|it|ir|issant|issent)\b", re.IGNORECASE | re.UNICODE)),
    ("forbidden premature 'published on Zenodo' claim", re.compile(r"(?<!not\s)(?<!never\s)(?<!non\s)(?<!pas\s)\b(?:published|deposited)\s+on\s+zenodo\b|(?<!non\s)(?<!pas\s)\bpubli[eé]e?s?\s+sur\s+zenodo\b", re.IGNORECASE | re.UNICODE)),
    ("forbidden 'proves quantum advantage' claim", re.compile(r"\bproves?\s+quantum\s+advantage\b|\bprouve\s+l['’]avantage\s+quantique\b", re.IGNORECASE | re.UNICODE)),
    ("stale retracted WP13 elastic-strain claim", re.compile(r"PARTIAL_REFUTED_COHERENT_ELASTIC_STRAIN|uniform[eé]ment\s+d[eé]form[eé]", re.IGNORECASE | re.UNICODE)),
)

ALLOWED_CODE_CERT_IDENTIFIERS: tuple[str, ...] = (
    "experiments/wp4b_certified_realnvp_ising/", "certified_ising_dual.py",
    "leanflow_mcp.lean.certify", "WassersteinCertificate.lean", "repro/lean_certify.sh", "CERT-ENTERPRISE",
)
FORBIDDEN_CERTIF_WORD_RE = re.compile(r"\b\w*certif\w*\b", re.IGNORECASE | re.UNICODE)
UNPREFIXED_TIER_PROMOTION_RE = re.compile(
    r"(?<!Proposed\s)(?<!proposed\s)\bTier\s+(?:A(?:-arith|-cond)?|B|X)\s+(?i:Verified|Certified|Confirmed|Approved|Promoted|Vérifié|Certifié|Validé|Promu)\b",
    re.UNICODE,
)
QUARANTINED_CLAIMS_RE = re.compile(r"\b27720\b|\bM_?\{?24\}?\b|\\ell_P\s*c\s*/\s*H_0|\bfluide\s*<->\s*K3\b", re.IGNORECASE)
EXTERNAL_BRIEF_JARGON_RE = re.compile(
    r"\bTier\s+[ABCXL0-9](?:-[a-z]+)?\b|\bElenchus\b|\bWP\d+[ab]?\b|\bLL-\d+\b|\bT0\b|\bAMCP\b"
    r"|\bAgoraSwarmHermes\b|\bAgora\b|\bHermes\b|\bAntigravity\b|\bagy\b|\bClaude(?:\s+Code)?\b"
    r"|(?<!\w)#\d+\b|\bPRs?\s*#?\d+\b|\bH-(?:TIER|PUB|EXT|GCP|GO-\d+)\b|\bWave\s+\d+\b|\bratchet\b"
    r"|(?<!non\s)(?<!aucun\s)\baudit\s+(?:humain\s+)?tiers\b|\bthird-party\s+audit\b",
    re.UNICODE,
)
EMAIL_OR_HOSTPATH_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|/home/[A-Za-z0-9_.-]+|/mnt/disks/[A-Za-z0-9_.-]+")
REQUIRED_NEGATIVE_MARKERS: tuple[str, ...] = ("LL-05", "LL-06", "LL-08", "LL-09", "LL-16", "LL-17", "LL-18", "LL-19", "LL-20", "LL-21", "LL-22")
CLOSURE_DOC_TARGETS: tuple[str, ...] = (
    "README.md", "CITATION.cff", "docs/ROADMAP.md", "docs/IMPLEMENTATION_PLAN.md", "RESULTS_LOG.md",
    "experiments/wp5_public_use_cases/REPORT_PUBLIC_USE_CASES.md",
    "papers/g4_preprint/PREPRINT_SYNTHESIS_G4.md", "papers/g4_preprint/EXTERNAL_BRIEF_QA_10MIN.md", "papers/g4_preprint/zenodo_metadata.json",
)


def _check_prose_clean(rel: str, text: str) -> list[str]:
    errs: list[str] = []
    for label, pat in (*FORBIDDEN_PROSE_PATTERNS, *EXTRA_FORBIDDEN_PROSE_PATTERNS):
        m = pat.search(text)
        if m:
            errs.append(f"{rel}: {label} ({m.group(0)!r})")
    masked = text
    for ident in ALLOWED_CODE_CERT_IDENTIFIERS:
        masked = masked.replace(ident, "ALLOWED_CODE_PATH")
    m_cert = FORBIDDEN_CERTIF_WORD_RE.search(masked)
    if m_cert:
        errs.append(f"{rel}: forbidden certification/certified claim ({m_cert.group(0)!r})")
    m_tier = UNPREFIXED_TIER_PROMOTION_RE.search(text)
    if m_tier:
        errs.append(f"{rel}: unprefixed self-promoted tier claim ({m_tier.group(0)!r})")
    for doi in ZENODO_DOI_RE.findall(text):
        if doi not in AUDITED_ZENODO_DOIS:
            errs.append(f"{rel}: unaudited, purged, or unpublished Zenodo DOI ({doi!r})")
    m_leak = EMAIL_OR_HOSTPATH_RE.search(text)
    if m_leak:
        errs.append(f"{rel}: leaked email or local path ({m_leak.group(0)!r})")
    return errs


def run_g4_closure_gate(root: Path) -> list[str]:
    errors: list[str] = []
    for rel in (*CLOSURE_DOC_TARGETS, "LL.md", "papers/foundations/MANIFEST_2026.md"):
        if not (root / rel).is_file():
            errors.append(f"missing required Porte G4 deliverable: {rel}")
    if errors:
        return errors
    texts: dict[str, str] = {}
    for rel in CLOSURE_DOC_TARGETS:
        txt = (root / rel).read_text(encoding="utf-8")
        texts[rel] = txt
        errors.extend(_check_prose_clean(rel, txt))
    for sub_glob in ("docs/*.md", "papers/**/*.md", "experiments/**/REPORT*.md"):
        for p in sorted(root.glob(sub_glob)):
            rel_p = p.relative_to(root).as_posix()
            if rel_p not in texts and (m_leak := EMAIL_OR_HOSTPATH_RE.search(p.read_text(encoding="utf-8"))):
                errors.append(f"{rel_p}: leaked email or local path ({m_leak.group(0)!r})")

    roadmap_txt = texts["docs/ROADMAP.md"]
    for marker in ("v2.0", "Porte G1", "Porte G2", "Porte G3", "Porte G4", "WP14", "WP15", "WP16", "LL-21", "LL-22"):
        if marker not in roadmap_txt:
            errors.append(f"docs/ROADMAP.md: missing completion marker {marker!r}")

    wp5_rel = "experiments/wp5_public_use_cases/REPORT_PUBLIC_USE_CASES.md"
    wp5_head = "\n".join(texts[wp5_rel].splitlines()[:12])
    if "H1-UC1" not in wp5_head or "PARTIAL / FAIL" not in wp5_head:
        errors.append(f"{wp5_rel}: top header (first 12 lines) must disclose 'H1-UC1' 'PARTIAL / FAIL'")

    ext_rel = "papers/g4_preprint/EXTERNAL_BRIEF_QA_10MIN.md"
    ext_txt = texts[ext_rel]
    ext_page1 = "\n".join(ext_txt.splitlines()[:25])
    for p1_marker in ("in silico", "0 Mio"):
        if p1_marker not in ext_page1:
            errors.append(f"{ext_rel}: mandatory page-1 caveat {p1_marker!r} missing from first 25 lines")
    if m_jargon := EXTERNAL_BRIEF_JARGON_RE.search(ext_txt):
        errors.append(f"{ext_rel}: internal jargon forbidden by external-brief-gate ({m_jargon.group(0)!r})")
    if m_quar := QUARANTINED_CLAIMS_RE.search(ext_txt):
        errors.append(f"{ext_rel}: quarantined claim forbidden ({m_quar.group(0)!r})")
    for phrase in ("in silico", "0 Mio", "non un audit externe", "à mesurer", "Ce que nous ne revendiquons PAS", "4 à 6 semaines", "84,24 s", "Optdigits"):
        if phrase not in ext_txt:
            errors.append(f"{ext_rel}: missing mandatory external-brief-gate clause {phrase!r}")

    syn_rel = "papers/g4_preprint/PREPRINT_SYNTHESIS_G4.md"
    syn_txt, ll_txt, res_txt = texts[syn_rel], (root / "LL.md").read_text(encoding="utf-8"), texts["RESULTS_LOG.md"]
    if m_syn_quar := QUARANTINED_CLAIMS_RE.search(syn_txt):
        errors.append(f"{syn_rel}: quarantined claim forbidden ({m_syn_quar.group(0)!r})")
    if "Proposed Tier" not in syn_txt:
        errors.append(f"{syn_rel}: must preserve explicit 'Proposed Tier' status")
    for neg in REQUIRED_NEGATIVE_MARKERS:
        if neg not in syn_txt:
            errors.append(f"{syn_rel}: missing negative/barrier marker {neg}")
        if neg not in ll_txt:
            errors.append(f"LL.md: missing lesson entry {neg}")
    for shared_neg in ("H1-UC1", "84,24 s"):
        if shared_neg not in syn_txt:
            errors.append(f"{syn_rel}: missing disclosed negative/non-reproduced clause {shared_neg!r}")
        if shared_neg not in res_txt:
            errors.append(f"RESULTS_LOG.md: missing disclosed negative/non-reproduced clause {shared_neg!r}")
    for wp_marker in ("WP14", "WP15", "WP16"):
        if wp_marker not in res_txt:
            errors.append(f"RESULTS_LOG.md: missing post-v0.2.0 entry {wp_marker}")

    cff_txt = texts["CITATION.cff"]
    for req_cff in ("cff-version: 1.2.0", "family-names: Callens", "given-names: Xavier", "license: MIT"):
        if req_cff not in cff_txt:
            errors.append(f"CITATION.cff: missing required field {req_cff!r}")
    if re.search(r"(?m)^\s*doi\s*:", cff_txt):
        errors.append("CITATION.cff: top-level doi field forbidden prior to human H-PUB Zenodo release")

    zen_rel = "papers/g4_preprint/zenodo_metadata.json"
    try:
        zen = json.loads(texts[zen_rel])
    except Exception as exc:
        return [*errors, f"{zen_rel}: invalid JSON ({exc})"]
    if zen.get("doi_published") is not False:
        errors.append(f"{zen_rel}: doi_published must be false prior to human T0 deposition")
    if zen.get("tier_promoted") is not False:
        errors.append(f"{zen_rel}: tier_promoted must be false (H-TIER)")
    if zen.get("license") != "MIT":
        errors.append(f"{zen_rel}: license must be 'MIT'")
    if zen.get("doi") not in (None, ""):
        errors.append(f"{zen_rel}: non-empty 'doi' field forbidden prior to human H-PUB deposition")
    if zen.get("prereserve_doi"):
        errors.append(f"{zen_rel}: 'prereserve_doi' forbidden prior to human H-PUB deposition")
    return errors


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="DualScale-OptDL Porte G4 closure & external-brief gate")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--strict", action="store_true", help="Fail-closed strict verification")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    errors = run_g4_closure_gate(root)
    if errors:
        for err in errors:
            print(f"[G4-GATE-FAIL] {err}", file=sys.stderr)
        return 1
    print(f"[PASS] DualScale-OptDL Porte G4 closure gate clean on {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
