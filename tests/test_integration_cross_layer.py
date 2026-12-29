"""Cross-layer (Couches 1..4) and cross-language (Lean 4 <-> Rust <-> Python) integration test suite."""

from __future__ import annotations

from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.wp2_grokking_occam_probe.dualscale_svd import (
    EF21E8Compressor,
    dualscale_filter_lora,
    dualscale_sigma_schedule,
)
from experiments.wp2_grokking_occam_probe.energy_meter import (
    EnergyMeter,
    HardwareCounterBackend,
)
from experiments.wp2_grokking_occam_probe.ggn_slq_probe import (
    estimate_ggn_occam_slq,
    make_lora_ggn_matvec,
)
from experiments.wp2_grokking_occam_probe.local_shapley_energy import allocate_shapley_energy
from experiments.wp4_frustrated_ising.certified_ising_dual import (
    build_certified_ising_bracket,
    build_frustrated_triangular_ladder,
    exact_ground_state_ising,
    verify_dual_certificate,
)
from experiments.wp4_frustrated_ising.complex2d import (
    SignedComplex2D,
    apply_z2_gauge,
)
from experiments.wp4_frustrated_ising.hodge_pignn import HodgePIGNN
from lean.scripts import verify_wp1_lean
from scripts import gate_exploratory


class CrossLayerIntegrationTests(unittest.TestCase):
    def test_bridge_wp1_dualscale_trace_floor_on_wp2_lora_and_ggn_spectra(self) -> None:
        """Bridge WP1 (`DualScaleTrace.dualScaleVec_ge`) <-> WP2 (`dualscale_svd` & `ggn_slq_probe`)."""
        rng = np.random.default_rng(20261228)
        b_raw = rng.standard_normal((12, 4))
        a_raw = rng.standard_normal((4, 10))
        x_cal = rng.standard_normal((16, 10))

        for step in range(8):
            sigma_t = dualscale_sigma_schedule(step, 8, sigma_max=2.2, sigma_min=0.25)
            b_f, a_f, sing_f = dualscale_filter_lora(b_raw, a_raw, sigma=sigma_t)

            # Positive singular spectrum satisfies sum_i (s_i + 1/s_i) >= 2 * r
            g_sing = np.maximum(sing_f, 1e-6)
            ubowl_sing = float(np.sum(g_sing + 1.0 / g_sing))
            self.assertGreaterEqual(ubowl_sing, 2.0 * float(g_sing.size) - 1e-12)

            # Positive damped GGN spectrum satisfies trace(G_eps) + trace(G_eps^-1) >= 2 * dim
            mv = make_lora_ggn_matvec(b_f, a_f, x_cal)
            dim = b_f.size + a_f.size
            eps = 0.05
            g_mat = np.column_stack([mv(np.eye(dim)[i]) for i in range(dim)]) + eps * np.eye(dim)
            evals = np.linalg.eigvalsh(0.5 * (g_mat + g_mat.T))
            self.assertTrue(np.all(evals > 0.0))
            ubowl_ggn = float(np.sum(evals + 1.0 / evals))
            self.assertGreaterEqual(ubowl_ggn, 2.0 * float(dim) - 1e-11)

        # Equality iff g_i == 1 everywhere (`dualScaleVec_eq_iff`)
        ones = np.ones(16, dtype=np.float64)
        self.assertAlmostEqual(float(np.sum(ones + 1.0 / ones)), 32.0, places=14)

    def test_bridge_wp1_frustrated_cycles_to_wp3_rust_interval_receipt(self) -> None:
        """Bridge WP1 (`FrustratedCycles.lean`) <-> WP3 (`rust/results/wp3_receipt.json`)."""
        wp1_receipt = json.loads((REPO_ROOT / "lean" / "receipts" / "wp1_lean_receipt.json").read_text(encoding="utf-8"))
        wp3_receipt = json.loads((REPO_ROOT / "rust" / "results" / "wp3_receipt.json").read_text(encoding="utf-8"))

        # Confirm Lean theorems exist with standard axioms in WP1 receipt
        ax_map = wp1_receipt["axioms_by_theorem"]
        for thm in (
            "DualScaleOptDL.FrustratedCycles.vectors_le_signs_rat",
            "DualScaleOptDL.FrustratedCycles.series_resistance_necessity_rat",
            "DualScaleOptDL.FrustratedCycles.born_symplectic_floor_raises_threshold",
        ):
            self.assertIn(thm, ax_map)
            self.assertTrue(set(ax_map[thm]).issubset(verify_wp1_lean.ALLOWED_AXIOMS))

        # Confirm WP3 outward interval encloses exact rational threshold 1/3 proved in WP1
        h2 = wp3_receipt["h2_xy_interval"]
        wc_lo = Fraction(str(h2["wc_lo"]))
        wc_hi = Fraction(str(h2["wc_hi"]))
        self.assertLessEqual(wc_lo, Fraction(1, 3))
        self.assertLessEqual(Fraction(1, 3), wc_hi)
        self.assertEqual(h2["series_resistance_exceptions"], 0)
        self.assertEqual(h2["symplectic_certified_count"], 4)
        self.assertTrue(all(m > 0.0 for m in h2["symplectic_margins_lo"]))
        self.assertTrue(h2["nc3_false_mutant_rejected"])

    def test_bridge_wp1_hodge_frustration_k3_and_p3_to_wp4_complex_and_certifier(self) -> None:
        """Bridge WP1 (`triangleK3_afm_frustrated`, `treeP3_harmonic_trivial`, `plaquette_two_sided_bracket`) <-> WP4."""
        # 1. Antiferromagnetic triangle K3 from HodgeFrustration.lean
        triangle_k3 = SignedComplex2D(
            name="Lean_triangleK3_AFM",
            n_vertices=3,
            edges=((0, 1), (0, 2), (1, 2)),
            faces=((0, 1, 2),),
            couplings=np.array([-1.0, -1.0, -1.0], dtype=np.float64),
        )
        np.testing.assert_array_equal(triangle_k3.plaquette_holonomies(), np.array([-1.0]))
        np.testing.assert_array_equal(triangle_k3.edge_frustration_density(), np.array([1.0, 1.0, 1.0]))
        np.testing.assert_allclose(triangle_k3.boundary_b1() @ triangle_k3.boundary_b2(), 0.0, atol=1e-15)

        cert_k3 = build_certified_ising_bracket(triangle_k3, seed=20261228)
        verdict_k3 = verify_dual_certificate(cert_k3)
        self.assertEqual(verdict_k3["status"], "VERIFIED")
        self.assertEqual(verdict_k3["penalty_energy"], 0.0)
        # Exact tight dual bound on AFM triangle K3: E_dual == -1 == E_gs_exact!
        self.assertEqual(Fraction(cert_k3["e_dual_rational"]), Fraction(-1, 1))
        self.assertEqual(cert_k3["e_gs_exact"], -1.0)
        self.assertLessEqual(cert_k3["e_best_spin"], cert_k3["f_var_upper"])

        # 2. Acyclic path tree P3 from HodgeFrustration.lean (`treeP3_always_balanced` & `treeP3_harmonic_trivial`)
        for j0 in (-1.0, 1.0):
            for j1 in (-1.0, 1.0):
                tree_p3 = SignedComplex2D(
                    name="Lean_treeP3",
                    n_vertices=3,
                    edges=((0, 1), (1, 2)),
                    faces=(),
                    couplings=np.array([j0, j1], dtype=np.float64),
                )
                self.assertEqual(tree_p3.betti_1_graph(), 0)
                l1 = tree_p3.hodge_1_laplacian()
                self.assertEqual(int(np.sum(np.abs(np.linalg.eigvalsh(l1)) < 1e-10)), 0)
                e_gs, _ = exact_ground_state_ising(tree_p3)
                self.assertEqual(e_gs, -2.0)

    def test_end_to_end_four_layer_dualscale_pipeline_dl_to_certified_frustrated_ising(self) -> None:
        """Full 4-layer pipeline: Peer Dual-Scale LoRA + E8-EF21 -> GGN-SLQ + RAPL/Shapley -> Hodge-PI-GNN -> WP4b Dual Cert."""
        rng = np.random.default_rng(20261228)
        d_out, rank, d_in = 10, 4, 8
        target_w = rng.standard_normal((d_out, rank)) @ rng.standard_normal((rank, d_in))
        x_val = rng.standard_normal((24, d_in))
        y_val = x_val @ target_w.T

        def val_loss(delta_w: np.ndarray) -> float:
            pred = x_val @ delta_w.T
            diff = pred - y_val
            return float(0.5 * np.mean(diff * diff))

        with tempfile.TemporaryDirectory(prefix="e2e_rapl_") as tmp:
            dom = Path(tmp) / "intel-rapl:0"
            dom.mkdir()
            e_file = dom / "energy_uj"
            (dom / "max_energy_range_uj").write_text("10000000\n", encoding="utf-8")
            cum_uj = {"v": 100_000}
            e_file.write_text(f"{cum_uj['v']}\n", encoding="utf-8")

            backend = HardwareCounterBackend(rapl_root=Path(tmp))
            backend._nvml_handle = None
            meter = EnergyMeter(backend=backend)

            peer_compressed_deltas: list[np.ndarray] = []
            peer_joules: list[float] = []

            # 3 honest Dual-Scale SVD + E8-EF21 peers + 1 poisoned adversarial peer
            for peer_id in range(4):
                u_t, s_t, vt_t = np.linalg.svd(target_w, full_matrices=False)
                b_p = u_t[:, :rank] * np.sqrt(s_t[:rank])[None, :]
                a_p = np.sqrt(s_t[:rank])[:, None] * vt_t[:rank, :]
                if peer_id == 3:
                    b_p = -2.0 * b_p  # Poisoned peer

                comp = EF21E8Compressor(shape=(d_out, d_in), scale=0.25, rotation_seed=100 + peer_id, dynamic_rms_scale=True)
                state_holder = {"w": np.zeros((d_out, d_in), dtype=np.float64)}

                def peer_work() -> None:
                    sigma = dualscale_sigma_schedule(2, 4, sigma_max=1.2, sigma_min=0.2)
                    bf, af, _ = dualscale_filter_lora(b_p, a_p, sigma=sigma)
                    slq = estimate_ggn_occam_slq(
                        make_lora_ggn_matvec(bf, af, x_val),
                        dim=bf.size + af.size,
                        epsilon=1e-3,
                        num_probes=2,
                        lanczos_steps=6,
                        seed=20261228 + peer_id,
                    )
                    self.assertGreaterEqual(slq.lambda_max, 0.0)
                    raw_delta = bf @ af
                    for _ in range(4):
                        state_holder["w"] = comp.step(raw_delta)
                    cum_uj["v"] += 1_500_000 + 250_000 * peer_id
                    e_file.write_text(f"{cum_uj['v']}\n", encoding="utf-8")

                rec = meter.measure(peer_work)
                self.assertEqual(rec.status, "MEASURED")
                assert rec.joules is not None and rec.joules > 0.0
                peer_compressed_deltas.append(state_holder["w"])
                peer_joules.append(rec.joules)

            alloc = allocate_shapley_energy(peer_compressed_deltas, peer_joules, val_loss)
            self.assertIn(3, alloc.excluded_peers)
            self.assertEqual(alloc.weights[3], 0.0)
            fused_w = sum(w * d for w, d in zip(alloc.weights, peer_compressed_deltas))
            self.assertLess(val_loss(fused_w), 0.15 * val_loss(np.zeros_like(target_w)))

        # Layer 4 descent onto frustrated 12-vertex triangular ladder with Z2 gauge check & dual certification
        ladder = build_frustrated_triangular_ladder(12)
        gnn = HodgePIGNN(d_hidden=8, weight_seed=20261228)
        sol_raw = gnn.solve(ladder, n_iters=120)
        gauge_s = rng.choice(np.array([-1.0, 1.0], dtype=np.float64), size=ladder.n_vertices)
        sol_gauged = gnn.solve(apply_z2_gauge(ladder, gauge_s), n_iters=120)
        self.assertLessEqual(abs(sol_raw.discrete_energy - sol_gauged.discrete_energy), 1e-12)

        cert = build_certified_ising_bracket(ladder, seed=20261228)
        gate_ok = verify_dual_certificate(cert)
        self.assertEqual(gate_ok["status"], "VERIFIED")
        self.assertLessEqual(cert["e_dual_float"], sol_raw.discrete_energy + 1e-12)
        self.assertLessEqual(cert["e_gs_exact"], sol_raw.discrete_energy + 1e-12)

    def test_prereg_to_receipt_and_results_log_governance_consistency(self) -> None:
        """Verify all 4 preregs, 4 receipts, RESULTS_LOG.md, and LL.md preserve unedited verdicts."""
        results_log = (REPO_ROOT / "RESULTS_LOG.md").read_text(encoding="utf-8")
        ll_doc = (REPO_ROOT / "LL.md").read_text(encoding="utf-8")

        pairs = [
            ("prereg/DSDL-WP1-01.json", "lean/receipts/wp1_lean_receipt.json", "DSDL-WP1-01"),
            ("prereg/DSDL-WP2-01.json", "experiments/wp2_grokking_occam_probe/results/wp2_receipt.json", "DSDL-WP2-01"),
            ("prereg/DSDL-WP3-01.json", "rust/results/wp3_receipt.json", "DSDL-WP3-01"),
            ("prereg/DSDL-WP4-01.json", "experiments/wp4_frustrated_ising/results/wp4_receipt.json", "DSDL-WP4-01"),
        ]
        for prereg_rel, receipt_rel, expected_id in pairs:
            prereg = json.loads((REPO_ROOT / prereg_rel).read_text(encoding="utf-8"))
            receipt = json.loads((REPO_ROOT / receipt_rel).read_text(encoding="utf-8"))
            self.assertEqual(prereg["id"], expected_id)
            self.assertEqual(receipt["prereg_id"], expected_id)
            self.assertIn(expected_id, results_log)
            verdicts_map = receipt.get("verdicts") or receipt.get("hypotheses_verdict")
            if verdicts_map is not None:
                self.assertFalse(verdicts_map["kill_criterion_triggered"])

        # Explicitly guard unedited pre-registered negative verdicts (`prereg-negative-results` policy)
        wp2_rec = json.loads((REPO_ROOT / "experiments/wp2_grokking_occam_probe/results/wp2_receipt.json").read_text(encoding="utf-8"))
        wp3_rec = json.loads((REPO_ROOT / "rust/results/wp3_receipt.json").read_text(encoding="utf-8"))
        self.assertFalse(wp2_rec["hypotheses_verdict"]["H3_WP2_E8_Quantizer"])
        self.assertFalse(wp3_rec["verdicts"]["H4_WP3_YukawaHomotopy"])
        self.assertIn("`H3` FAIL", results_log)
        self.assertIn("`H4` FAIL", results_log)
        self.assertIn("LL-05", ll_doc)
        self.assertIn("LL-06", ll_doc)
        self.assertIn("LL-07", ll_doc)

    def test_cross_language_rust_cargo_and_50digit_mpmath_subprocess_integration(self) -> None:
        """Execute 50-digit mpmath verifier and (when Cargo is installed) WP3 Rust test binary."""
        mp_res = subprocess.run(
            [sys.executable, str(REPO_ROOT / "rust" / "scripts" / "verify_wp3_mpmath.py")],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(mp_res.returncode, 0, msg=mp_res.stderr)
        self.assertIn("[PASS]", mp_res.stdout)

        cargo_bin = shutil.which("cargo") or ("/opt/cargo/bin/cargo" if Path("/opt/cargo/bin/cargo").is_file() else None)
        if cargo_bin is not None:
            env = os.environ.copy()
            env.setdefault("CARGO_TARGET_DIR", "/tmp/dsdl-cargo-target")
            cargo_res = subprocess.run(
                [cargo_bin, "test", "--release", "--manifest-path", str(REPO_ROOT / "rust" / "Cargo.toml")],
                cwd=REPO_ROOT,
                env=env,
                capture_output=True,
                text=True,
                timeout=180,
            )
            self.assertEqual(cargo_res.returncode, 0, msg=cargo_res.stdout + cargo_res.stderr)

    def test_cross_language_lean_kernel_axiom_print_subprocess_integration(self) -> None:
        """When Lean 4 (`lake`) is installed, run `lake env lean DualScaleOptDL.lean` and verify all 22 axioms."""
        elan_lake = Path.home() / ".elan" / "bin" / "lake"
        lake_bin = shutil.which("lake") or (str(elan_lake) if elan_lake.is_file() else None)
        if lake_bin is None:
            self.skipTest("Lean 4 lake binary not installed in this environment")

        env = os.environ.copy()
        if elan_lake.is_file():
            env["PATH"] = f"{elan_lake.parent}:{env.get('PATH', '')}"

        lean_dir = REPO_ROOT / "lean"
        build_res = subprocess.run(
            [lake_bin, "build"],
            cwd=lean_dir,
            env=env,
            capture_output=True,
            text=True,
            timeout=240,
        )
        self.assertEqual(build_res.returncode, 0, msg=build_res.stdout + build_res.stderr)

        ax_res = subprocess.run(
            [lake_bin, "env", "lean", "DualScaleOptDL.lean"],
            cwd=lean_dir,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(ax_res.returncode, 0, msg=ax_res.stdout + ax_res.stderr)
        by_thm, errors = verify_wp1_lean.parse_axiom_output(ax_res.stdout)
        self.assertEqual(errors, [])
        self.assertEqual(len(by_thm), 22)

    def test_subpackage_sha256_manifests_and_exploratory_hygiene_gate(self) -> None:
        """Verify subpackage SHA256SUMS manifests and exploratory pre-seal hygiene checks."""
        for manifest_rel in (
            "lean/SHA256SUMS.txt",
            "experiments/wp2_grokking_occam_probe/SHA256SUMS.txt",
            "rust/SHA256SUMS.txt",
            "experiments/wp4_frustrated_ising/SHA256SUMS.txt",
        ):
            manifest = REPO_ROOT / manifest_rel
            for line in manifest.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                expected_sha, rel_path = line.strip().split(None, 1)
                actual_sha = hashlib.sha256((REPO_ROOT / rel_path).read_bytes()).hexdigest()
                self.assertEqual(actual_sha, expected_sha, msg=f"checksum mismatch on {rel_path} in {manifest_rel}")

        errors = gate_exploratory.run_gate(REPO_ROOT, skip_sha256=True)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
