"""Unit and reproducibility tests for WP4 (`DSDL-WP4-01`)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import unittest
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.wp4_frustrated_ising.certified_ising_dual import (
    _rehash,
    build_certified_ising_bracket,
    build_frustrated_triangular_ladder,
    generate_ten_adversarial_certificates,
    verify_dual_certificate,
)
from experiments.wp4_frustrated_ising.complex2d import (
    apply_z2_gauge,
    build_ea_2d_torus,
    build_frustrated_3regular,
)
from experiments.wp4_frustrated_ising.hodge_pignn import (
    HodgePIGNN,
    StandardGaugeBlindPIGNN,
)
from experiments.wp4_frustrated_ising.run_wp4_study import run_wp4_study


class WP4Tests(unittest.TestCase):
    def test_chain_complex_b1_b2_zero_on_torus_and_3regular(self) -> None:
        torus = build_ea_2d_torus(6, np.random.default_rng(20261228))
        self.assertEqual(torus.n_vertices, 36)
        self.assertEqual(torus.n_edges, 72)
        self.assertEqual(torus.n_faces, 36)
        self.assertEqual(float(np.max(np.abs(torus.boundary_b1() @ torus.boundary_b2()))), 0.0)

        reg3 = build_frustrated_3regular(30, np.random.default_rng(20261229))
        self.assertEqual(reg3.n_vertices, 30)
        self.assertEqual(reg3.n_edges, 45)
        self.assertEqual(reg3.betti_1_graph(), 16)
        self.assertGreater(reg3.n_faces, 0)
        self.assertEqual(float(np.max(np.abs(reg3.boundary_b1() @ reg3.boundary_b2()))), 0.0)

    def test_h1_z2_gauge_invariance_100_random_transforms(self) -> None:
        cpx = build_ea_2d_torus(6, np.random.default_rng(20261228))
        model = HodgePIGNN(d_hidden=8, weight_seed=20261228)
        base = model.solve(cpx, n_iters=120)
        hol_base = cpx.plaquette_holonomies()

        rng = np.random.default_rng(777)
        for _ in range(100):
            s = rng.choice(np.array([-1.0, 1.0], dtype=np.float64), size=cpx.n_vertices)
            cpx_g = apply_z2_gauge(cpx, s)
            np.testing.assert_array_equal(hol_base, cpx_g.plaquette_holonomies())
            res_g = model.solve(cpx_g, n_iters=120)
            self.assertLessEqual(abs(res_g.continuous_loss - base.continuous_loss), 1e-12)
            self.assertLessEqual(abs(res_g.discrete_energy - base.discrete_energy), 1e-12)

    def test_nc1_standard_pignn_breaks_z2_gauge_symmetry(self) -> None:
        cpx = build_ea_2d_torus(6, np.random.default_rng(20261228))
        std_model = StandardGaugeBlindPIGNN(d_hidden=8, weight_seed=20261228)
        hodge_model = HodgePIGNN(d_hidden=8, weight_seed=20261228)
        self.assertEqual(std_model.param_count, hodge_model.param_count)

        rng = np.random.default_rng(999)
        energies = [std_model.solve(cpx, n_iters=120).discrete_energy]
        for _ in range(20):
            s = rng.choice(np.array([-1.0, 1.0], dtype=np.float64), size=cpx.n_vertices)
            energies.append(std_model.solve(apply_z2_gauge(cpx, s), n_iters=120).discrete_energy)
        self.assertGreater(max(energies) - min(energies), 1e-2)

    def test_h3_two_sided_certified_brackets_n12_to_n24(self) -> None:
        for n_sz in (12, 16, 20, 24):
            ladder = build_frustrated_triangular_ladder(n_sz)
            cert = build_certified_ising_bracket(ladder, seed=20261228)
            verdict = verify_dual_certificate(cert)
            self.assertEqual(verdict["status"], "VERIFIED")
            self.assertEqual(verdict["penalty_energy"], 0.0)
            self.assertLessEqual(cert["e_dual_float"], cert["e_gs_exact"] + 1e-12)
            self.assertLessEqual(cert["e_gs_exact"], cert["e_best_spin"] + 1e-12)
            self.assertLessEqual(cert["e_best_spin"], cert["f_var_upper"] + 1e-12)

    def test_h4_nc3_ten_adversarial_certificates_rejected_fail_closed(self) -> None:
        ladder = build_frustrated_triangular_ladder(12)
        valid_cert = build_certified_ising_bracket(ladder, seed=20261228)
        attacks = generate_ten_adversarial_certificates(valid_cert)
        self.assertEqual(len(attacks), 10)
        for name, bad_cert in attacks:
            res = verify_dual_certificate(bad_cert)
            self.assertEqual(res["status"], "UNVERIFIED", msg=f"{name} was not rejected")
            self.assertEqual(res["penalty_energy"], 1_000_000.0, msg=f"{name} wrong penalty")

    def test_wp4_receipt_matches_saved_json_and_passes_verdicts(self) -> None:
        receipt_path = Path(__file__).resolve().parent / "results" / "wp4_receipt.json"
        saved = json.loads(receipt_path.read_text(encoding="utf-8"))
        fresh = run_wp4_study(seed=20261228)
        self.assertEqual(saved["verdicts"], fresh["verdicts"])
        self.assertEqual(saved["wp4a_gauge_audit"], fresh["wp4a_gauge_audit"])
        self.assertEqual(saved["wp4b_certified_brackets"], fresh["wp4b_certified_brackets"])
        self.assertFalse(fresh["verdicts"]["kill_criterion_triggered"])
        self.assertTrue(fresh["verdicts"]["H1_WP4a_Z2_Gauge_Exactness"])
        self.assertTrue(fresh["verdicts"]["H3_WP4b_TwoSided_Bracket"])
        self.assertTrue(fresh["verdicts"]["H4_WP4b_FailClosed_Adversarial"])

    def test_v2_f2_truncated_edge_and_endpoint_mismatch_fail_closed(self) -> None:
        ladder = build_frustrated_triangular_ladder(12)
        valid_cert = build_certified_ising_bracket(ladder, seed=20261228)

        # Claude Code V2 mutant F2: drop last edge, coupling, and residual, then rehash
        f2_cert = copy.deepcopy(valid_cert)
        f2_cert["edges"] = f2_cert["edges"][:-1]
        f2_cert["couplings"] = f2_cert["couplings"][:-1]
        f2_cert["residuals"] = f2_cert["residuals"][:-1]
        res_f2 = verify_dual_certificate(_rehash(f2_cert))
        self.assertEqual(res_f2["status"], "UNVERIFIED")
        self.assertEqual(res_f2["penalty_energy"], 1_000_000.0)

        # Endpoint swap/mismatch, negative index, duplicate vertex, and repeated edge (Consigne A.3)
        bad_ep = copy.deepcopy(valid_cert); bad_ep["edges"][0] = [0, bad_ep["n_vertices"] - 1]
        neg_idx = copy.deepcopy(valid_cert); neg_idx["motifs"][0]["edges"][0]["edge_idx"] = -1
        dup_v = copy.deepcopy(valid_cert); dup_v["edges"][0] = [1, 1]
        rep_e = copy.deepcopy(valid_cert); rep_e["edges"].append(list(rep_e["edges"][0]))
        rep_e["couplings"].append("0"); rep_e["residuals"].append("0")
        for m_c in (bad_ep, neg_idx, dup_v, rep_e):
            rv = verify_dual_certificate(_rehash(m_c))
            self.assertEqual(rv["status"], "UNVERIFIED")
            self.assertEqual(rv["penalty_energy"], 1_000_000.0)

        import hashlib
        from experiments.wp4_frustrated_ising.complex2d import SignedComplex2D
        from experiments.wp4b_leanflow_bridge.leanflow_sdp_sos_bridge import build_and_verify_wp4b_bracket, verify_wp4b_bracket
        for fn in (lambda c: c.update(f_var_interval=[-14.0, -13.5], f_var_upper=-13.5), lambda c: c.update(sample_enclosures=[]), lambda c: c["edges"].__setitem__(0, [0, True]), lambda c: c.update(f_var_upper=True), lambda c: c.update(e_dual_float=float("nan")), lambda c: c.update(e_gs_exact=float("nan")), lambda c: c["lean_proof_obligation"].update(snippet="   ")):
            mc = copy.deepcopy(valid_cert); fn(mc); self.assertEqual(verify_dual_certificate(_rehash(mc))["status"], "UNVERIFIED")
        self.assertEqual(verify_dual_certificate(None)["status"], "UNVERIFIED")  # type: ignore[arg-type]
        rev_cpx = SignedComplex2D("rev_tri", 3, ((1, 0), (2, 1), (0, 2)), ((0, 1, 2),), np.array([-1.0, 1.0, 1.0]))
        self.assertTrue(np.array_equal(rev_cpx.boundary_b1() @ rev_cpx.boundary_b2(), np.zeros((3, 1), dtype=np.int64)) and float(rev_cpx.plaquette_holonomies()[0]) == -1.0)
        c4b = build_and_verify_wp4b_bracket(ladder, seed=20261228); self.assertTrue(verify_wp4b_bracket(c4b, target_cpx=ladder)["verified"])
        for fn4 in (lambda c: c.update(f_iv=[-14.0, -13.5], f_realnvp_hi=-13.5), lambda c: c["sos"].update(e_sdp_sos_float=float("nan"))):
            b4 = copy.deepcopy(c4b); fn4(b4); b4["sha256"] = hashlib.sha256(json.dumps({k: v for k, v in b4.items() if k != "sha256"}, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
            self.assertFalse(verify_wp4b_bracket(b4, target_cpx=ladder)["verified"])


if __name__ == "__main__":
    unittest.main()
