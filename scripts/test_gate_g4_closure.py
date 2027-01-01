#!/usr/bin/env python3
"""Unit and 13 planted-mutant negative-control tests for scripts/gate_g4_closure.py."""

from __future__ import annotations
import json, shutil, tempfile, unittest
from pathlib import Path
from scripts.gate_g4_closure import CLOSURE_DOC_TARGETS, run_g4_closure_gate

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestGateG4Closure(unittest.TestCase):
    def _copy_closure_fixture(self, tmp_dir: Path) -> Path:
        for rel in (*CLOSURE_DOC_TARGETS, "LL.md", "docs/REUSABLE_BRICKS_CATALOG.md", "papers/foundations/MANIFEST_2026.md"):
            dst = tmp_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO_ROOT / rel, dst)
        return tmp_dir

    def test_live_repository_passes_g4_closure_gate(self) -> None:
        self.assertEqual(run_g4_closure_gate(REPO_ROOT), [])

    def test_mutant_01_internal_jargon_tier_or_elenchus_in_external_brief_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_closure_fixture(Path(td))
            p = root / "papers/g4_preprint/EXTERNAL_BRIEF_QA_10MIN.md"
            p.write_text(p.read_text(encoding="utf-8") + "\nStatut interne : Tier A sous Elenchus.\n", encoding="utf-8")
            self.assertTrue(any("internal jargon forbidden" in e for e in run_g4_closure_gate(root)))

    def test_mutant_02_internal_pr_number_or_hermes_or_htier_in_external_brief_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_closure_fixture(Path(td))
            p = root / "papers/g4_preprint/EXTERNAL_BRIEF_QA_10MIN.md"
            p.write_text(p.read_text(encoding="utf-8") + "\nVoir #57 sur Hermes avant H-TIER (Wave 2 ratchet).\n", encoding="utf-8")
            self.assertTrue(any("internal jargon forbidden" in e for e in run_g4_closure_gate(root)))

    def test_mutant_03_affirmative_third_party_audit_claim_in_external_brief_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_closure_fixture(Path(td))
            p = root / "papers/g4_preprint/EXTERNAL_BRIEF_QA_10MIN.md"
            p.write_text(p.read_text(encoding="utf-8") + "\nValidé par un audit humain tiers complet.\n", encoding="utf-8")
            self.assertTrue(any("internal jargon forbidden" in e for e in run_g4_closure_gate(root)))

    def test_mutant_04_page1_insilico_buried_below_line_25_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_closure_fixture(Path(td))
            p = root / "papers/g4_preprint/EXTERNAL_BRIEF_QA_10MIN.md"
            pad = "\n".join(["Ligne de présentation générale sans avertissement."] * 30) + "\n"
            p.write_text("# Titre\n\n" + pad + p.read_text(encoding="utf-8"), encoding="utf-8")
            self.assertTrue(any("first 25 lines" in e for e in run_g4_closure_gate(root)))

    def test_mutant_05_missing_amesurer_caveat_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_closure_fixture(Path(td))
            p = root / "papers/g4_preprint/EXTERNAL_BRIEF_QA_10MIN.md"
            p.write_text(p.read_text(encoding="utf-8").replace("à mesurer", "déjà validé"), encoding="utf-8")
            self.assertTrue(any("à mesurer" in e for e in run_g4_closure_gate(root)))

    def test_mutant_06_unaudited_404_or_purged_zenodo_doi_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_closure_fixture(Path(td))
            p = root / "papers/g4_preprint/zenodo_metadata.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            data["related_identifiers"].append({"identifier": "10.5281/zenodo.11653594", "relation": "references", "scheme": "doi"})
            p.write_text(json.dumps(data), encoding="utf-8")
            self.assertTrue(any("11653594" in e for e in run_g4_closure_gate(root)))

    def test_mutant_07_premature_zenodo_doi_or_published_flag_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_closure_fixture(Path(td))
            p = root / "papers/g4_preprint/zenodo_metadata.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            data["doi_published"], data["doi"] = True, "10.5281/zenodo.25485659"
            p.write_text(json.dumps(data), encoding="utf-8")
            errs = run_g4_closure_gate(root)
            self.assertTrue(any("doi_published must be false" in e for e in errs) and any("non-empty 'doi' field forbidden" in e for e in errs))

    def test_mutant_08_certified_word_or_unprefixed_tier_promotion_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_closure_fixture(Path(td))
            p1 = root / "README.md"
            p1.write_text(p1.read_text(encoding="utf-8") + "\nStatut final : Tier A Verified et certifié.\n", encoding="utf-8")
            errs = run_g4_closure_gate(root)
            self.assertTrue(any("unprefixed self-promoted tier" in e for e in errs) and any("forbidden certification/certified claim" in e for e in errs))

    def test_mutant_09_hidden_negative_result_ll18_or_wp11_8424_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_closure_fixture(Path(td))
            p = root / "papers/g4_preprint/PREPRINT_SYNTHESIS_G4.md"
            p.write_text(p.read_text(encoding="utf-8").replace("LL-18", "OMITTED").replace("84,24 s", "60,00 s"), encoding="utf-8")
            errs = run_g4_closure_gate(root)
            self.assertTrue(any("LL-18" in e for e in errs) and any("84,24 s" in e for e in errs))

    def test_mutant_10_overclaim_word_or_email_leak_in_citation_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_closure_fixture(Path(td))
            p = root / "CITATION.cff"
            p.write_text(p.read_text(encoding="utf-8") + "\ndoi: 10.5281/zenodo.25485659\n# garantit user@example.org\n", encoding="utf-8")
            errs = run_g4_closure_gate(root)
            self.assertTrue(any("garantit" in e or "leaked email" in e for e in errs) and any("top-level doi field forbidden" in e for e in errs))

    def test_mutant_11_guaranteed_published_on_zenodo_and_quantum_advantage_rejected(self) -> None:
        for phrase, expected in (("This bound is guaranteed globally.", "guarant"), ("Archive already published on Zenodo.", "published on Zenodo"), ("This solver proves quantum advantage.", "quantum advantage")):
            with tempfile.TemporaryDirectory() as td:
                root = self._copy_closure_fixture(Path(td))
                p = root / "papers/g4_preprint/EXTERNAL_BRIEF_QA_10MIN.md"
                p.write_text(p.read_text(encoding="utf-8") + f"\n{phrase}\n", encoding="utf-8")
                self.assertTrue(any(expected in e for e in run_g4_closure_gate(root)))

    def test_mutant_12_lowercase_tier_confirmed_and_catalog_hostpath_leak_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_closure_fixture(Path(td))
            (root / "RESULTS_LOG.md").write_text((root / "RESULTS_LOG.md").read_text(encoding="utf-8") + "\nVerdict: Tier B confirmed.\n", encoding="utf-8")
            (root / "docs/REUSABLE_BRICKS_CATALOG.md").write_text((root / "docs/REUSABLE_BRICKS_CATALOG.md").read_text(encoding="utf-8") + "\nPath: /home/alice/repo\n", encoding="utf-8")
            errs = run_g4_closure_gate(root)
            self.assertTrue(any("unprefixed self-promoted tier" in e for e in errs) and any("/home/alice" in e for e in errs))

    def test_mutant_13_stale_retracted_wp13_elastic_strain_claim_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_closure_fixture(Path(td))
            p = root / "papers/g4_preprint/PREPRINT_SYNTHESIS_G4.md"
            p.write_text(p.read_text(encoding="utf-8") + "\nRéseau 5x7 uniformément déformé.\n", encoding="utf-8")
            self.assertTrue(any("stale retracted WP13 elastic-strain claim" in e for e in run_g4_closure_gate(root)))


if __name__ == "__main__":
    unittest.main()
