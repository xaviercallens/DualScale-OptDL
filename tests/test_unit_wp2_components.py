"""Granular unit tests for WP2 components: VRAM estimator, RAPL wraparound & Williams AB/BA meter,
Dual-Scale SVD & E8-EF21 lattice quantizer, GGN-SLQ Lanczos probe, and Shapley energy allocator.
"""

from __future__ import annotations

from pathlib import Path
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
    quantize_e8,
    quantize_z8,
    random_orthogonal_8d,
)
from experiments.wp2_grokking_occam_probe.energy_meter import (
    CalibratedCounterStream,
    EnergyMeter,
    HardwareCounterBackend,
    williams_ab_ba_summary,
)
from experiments.wp2_grokking_occam_probe.ggn_slq_probe import (
    estimate_ggn_occam_slq,
    lanczos_tridiagonal,
    make_lora_ggn_matvec,
    neumaier_dot,
)
from experiments.wp2_grokking_occam_probe.local_shapley_energy import allocate_shapley_energy
from experiments.wp2_grokking_occam_probe.qlora_vram_estimate import (
    QLoRAVramConfig,
    count_lora_params,
    estimate_vram,
)


class WP2ComponentUnitTests(unittest.TestCase):
    def test_qlora_vram_monotonic_scaling_and_cap_violation_detection(self) -> None:
        base = estimate_vram(QLoRAVramConfig(lora_rank=8, seq_len=512, micro_batch=1, krylov_steps=8))
        higher_r = estimate_vram(QLoRAVramConfig(lora_rank=32, seq_len=512, micro_batch=1, krylov_steps=8))
        higher_seq = estimate_vram(QLoRAVramConfig(lora_rank=8, seq_len=2048, micro_batch=1, krylov_steps=8))
        higher_m = estimate_vram(QLoRAVramConfig(lora_rank=8, seq_len=512, micro_batch=1, krylov_steps=32))

        self.assertEqual(higher_r.lora_trainable_params, 4 * base.lora_trainable_params)
        self.assertGreater(higher_r.lora_and_adamw_mib, base.lora_and_adamw_mib)
        self.assertGreater(higher_seq.checkpointed_activations_mib, base.checkpointed_activations_mib)
        self.assertGreater(higher_m.ggn_slq_krylov_mib, base.ggn_slq_krylov_mib)
        self.assertTrue(base.within_hard_cap)

        oversized = estimate_vram(QLoRAVramConfig(lora_rank=64, seq_len=4096, micro_batch=8, krylov_steps=32))
        self.assertFalse(oversized.within_hard_cap)
        self.assertGreater(oversized.estimated_peak_mib, 6500.0)
        self.assertEqual(count_lora_params(QLoRAVramConfig(lora_rank=16)), 2 * count_lora_params(QLoRAVramConfig(lora_rank=8)))

    def test_rapl_hardware_backend_32bit_wraparound_accounting_and_fail_closed_io(self) -> None:
        with tempfile.TemporaryDirectory(prefix="fake_rapl_") as tmp:
            rapl_root = Path(tmp)
            dom0 = rapl_root / "intel-rapl:0"
            dom0.mkdir(parents=True)
            e_file = dom0 / "energy_uj"
            m_file = dom0 / "max_energy_range_uj"
            e_file.write_text("900000\n", encoding="utf-8")
            m_file.write_text("1000000\n", encoding="utf-8")  # 1.0 J wraparound modulus

            backend = HardwareCounterBackend(rapl_root=rapl_root)
            # Strip any accidental GPU NVML handle so test isolates pure RAPL wraparound logic
            backend._nvml_handle = None
            meter = EnergyMeter(backend=backend)

            # Wraparound 1: 900_000 uJ -> 200_000 uJ == +300_000 uJ == 0.30 J
            def step_wrap_1() -> None:
                e_file.write_text("200000\n", encoding="utf-8")

            rec1 = meter.measure(step_wrap_1)
            self.assertEqual(rec1.status, "MEASURED")
            assert rec1.joules is not None
            self.assertAlmostEqual(rec1.joules, 0.30, places=9)

            # Wraparound 2: 200_000 uJ -> 100_000 uJ == +900_000 uJ == 0.90 J
            def step_wrap_2() -> None:
                e_file.write_text("100000\n", encoding="utf-8")

            rec2 = meter.measure(step_wrap_2)
            self.assertEqual(rec2.status, "MEASURED")
            assert rec2.joules is not None
            self.assertAlmostEqual(rec2.joules, 0.90, places=9)

            # Fail-closed when counter disappears mid-run
            def step_missing_counter() -> None:
                e_file.unlink()

            rec_fail = meter.measure(step_missing_counter)
            self.assertEqual(rec_fail.status, "UNMEASURED")
            self.assertIsNone(rec_fail.joules)

    def test_williams_ab_ba_cancels_linear_thermal_power_drift(self) -> None:
        stream = CalibratedCounterStream()
        meter = EnergyMeter(backend=stream)
        call_idx = {"t": 0}

        # Identical base energy 10.0 J + linear thermal drift 0.5 * t across 8 sequential runs (4 AB/BA blocks):
        # Block 0 (A at t=0, B at t=1): A=10.0, B=10.5
        # Block 1 (B at t=2, A at t=3): B=11.0, A=11.5  -> sum A = 21.5, sum B = 21.5 (exact cancellation!)
        def drifting_workload() -> None:
            t = call_idx["t"]
            call_idx["t"] = t + 1
            stream.advance(10.0 + 0.5 * float(t))

        summary = williams_ab_ba_summary(meter, drifting_workload, drifting_workload, blocks=4)
        self.assertEqual(summary["status"], "MEASURED")
        self.assertAlmostEqual(float(summary["mean_joules_a"]), float(summary["mean_joules_b"]), places=12)
        self.assertAlmostEqual(float(summary["relative_diff"]), 0.0, places=12)
        self.assertTrue(bool(summary["aa_pass_3pct"]))

        with self.assertRaises(ValueError):
            stream.advance(-1.0)

    def test_dualscale_filter_lora_input_validation_and_dense_svd_equivalence(self) -> None:
        rng = np.random.default_rng(20261228)
        b_mat = rng.standard_normal((24, 6))
        a_mat = rng.standard_normal((6, 18))

        with self.assertRaises(ValueError):
            dualscale_filter_lora(b_mat, a_mat, sigma=-0.1)
        with self.assertRaises(ValueError):
            dualscale_filter_lora(b_mat, rng.standard_normal((5, 18)), sigma=0.5)

        # Verify O(r^3) QR-SVD matches full dense (24 x 18) SVD filtering to machine precision
        sigma = 1.35
        b_f, a_f, s_f = dualscale_filter_lora(b_mat, a_mat, sigma=sigma)
        dense = b_mat @ a_mat
        u_d, s_d, vt_d = np.linalg.svd(dense, full_matrices=False)
        r = 6
        weights = np.exp(-(sigma * sigma) * ((np.arange(r, dtype=np.float64) / r) ** 2))
        dense_expected = (u_d[:, :r] * (s_d[:r] * weights)[None, :]) @ vt_d[:r, :]

        np.testing.assert_allclose(b_f @ a_f, dense_expected, rtol=1e-12, atol=1e-12)
        np.testing.assert_allclose(s_f, s_d[:r] * weights, rtol=1e-12, atol=1e-12)

        # Strict Frobenius energy monotonicity in sigma
        b_lo, a_lo, _ = dualscale_filter_lora(b_mat, a_mat, sigma=0.3)
        b_hi, a_hi, _ = dualscale_filter_lora(b_mat, a_mat, sigma=2.0)
        self.assertLess(np.linalg.norm(b_hi @ a_hi, "fro"), np.linalg.norm(b_lo @ a_lo, "fro"))

    def test_dualscale_sigma_schedule_endpoints_and_uv_floor(self) -> None:
        self.assertAlmostEqual(dualscale_sigma_schedule(0, 50, sigma_max=2.4, sigma_min=0.2), 2.4, places=12)
        self.assertAlmostEqual(dualscale_sigma_schedule(49, 50, sigma_max=2.4, sigma_min=0.2), 0.2, places=12)
        self.assertAlmostEqual(dualscale_sigma_schedule(0, 1, sigma_max=2.4, sigma_min=0.2), 0.2, places=12)
        prev = 10.0
        for step in range(50):
            cur = dualscale_sigma_schedule(step, 50, sigma_max=2.4, sigma_min=0.2)
            self.assertGreaterEqual(cur, 0.2)
            self.assertLessEqual(cur, prev)
            prev = cur

    def test_e8_lattice_defining_invariants_idempotence_and_padding(self) -> None:
        with self.assertRaises(ValueError):
            quantize_e8(np.zeros(8), scale=0.0)
        with self.assertRaises(ValueError):
            quantize_z8(np.zeros(8), scale=-1.0)

        rng = np.random.default_rng(20261228)
        pts = rng.uniform(-4.0, 4.0, size=(400, 8))
        q = quantize_e8(pts, scale=1.0)
        self.assertEqual(q.shape, (400, 8))

        # Every row y in E_8 = D_8 U (D_8 + 1/2) must satisfy:
        # 1. 2*y in Z^8
        twice = 2.0 * q
        np.testing.assert_allclose(twice, np.rint(twice), atol=1e-12)
        # 2. All 8 coordinates share identical fractional part (all .0 or all .5)
        frac = np.abs(q - np.floor(q))
        for row in frac:
            self.assertTrue(np.allclose(row, 0.0, atol=1e-12) or np.allclose(row, 0.5, atol=1e-12))
        # 3. Coordinate sum is an even integer!
        sums = np.sum(q, axis=1)
        np.testing.assert_allclose(np.mod(np.rint(sums), 2.0), 0.0, atol=1e-12)
        # 4. Exact idempotence on E_8 lattice points
        np.testing.assert_allclose(quantize_e8(q, scale=1.0), q, atol=1e-12)

        # Non-multiple-of-8 tensor shape preservation + EF21 reconstruction shape
        odd_tensor = rng.standard_normal((5, 7))
        q_odd = quantize_e8(odd_tensor, scale=0.25)
        self.assertEqual(q_odd.shape, (5, 7))
        ef = EF21E8Compressor(shape=(5, 7), scale=0.3, dynamic_rms_scale=True)
        approx = ef.step(odd_tensor)
        self.assertEqual(approx.shape, (5, 7))

    def test_random_orthogonal_8d_orthonormality(self) -> None:
        for s in (1, 42, 20261228):
            q = random_orthogonal_8d(s)
            self.assertEqual(q.shape, (8, 8))
            np.testing.assert_allclose(q.T @ q, np.eye(8), atol=1e-13)
            self.assertAlmostEqual(abs(float(np.linalg.det(q))), 1.0, places=12)

    def test_neumaier_dot_and_lanczos_edge_cases(self) -> None:
        a = np.array([1.0e8, 1.0, -1.0e8, 2.0], dtype=np.float64)
        b = np.array([1.0e8, 3.0, 1.0e8, -1.5], dtype=np.float64)
        self.assertEqual(neumaier_dot(a, b), 0.0)

        # Zero vector returns 0 HVP calls cleanly
        t_zero, calls_zero = lanczos_tridiagonal(lambda v: v, np.zeros(6), steps=5)
        self.assertEqual(calls_zero, 0)
        self.assertEqual(t_zero.shape, (1, 1))

        # Rank-2 diagonal matrix terminates Krylov expansion early via invariant subspace breakdown
        d_mat = np.diag([4.0, 4.0, 4.0, 9.0, 9.0, 9.0])
        t_inv, calls_inv = lanczos_tridiagonal(lambda v: d_mat @ v, np.ones(6), steps=6)
        self.assertLessEqual(calls_inv, 3)
        evals = np.linalg.eigvalsh(t_inv)
        np.testing.assert_allclose(np.sort(evals), np.array([4.0, 9.0]), atol=1e-11)

        with self.assertRaises(ValueError):
            estimate_ggn_occam_slq(lambda v: v, dim=4, epsilon=0.0)

    def test_make_lora_ggn_matvec_matches_explicit_dense_jacobian_gram_matrix(self) -> None:
        rng = np.random.default_rng(1234)
        d_out, r, d_in, n_cal = 3, 2, 4, 5
        b_mat = rng.standard_normal((d_out, r))
        a_mat = rng.standard_normal((r, d_in))
        x_cal = rng.standard_normal((n_cal, d_in))

        mv = make_lora_ggn_matvec(b_mat, a_mat, x_cal)
        dim = d_out * r + r * d_in

        # Build explicit Jacobian J in R^{(n_cal * d_out) x dim} column by column
        j_dense = np.zeros((n_cal * d_out, dim), dtype=np.float64)
        for col in range(dim):
            e_col = np.zeros(dim, dtype=np.float64)
            e_col[col] = 1.0
            db = e_col[: d_out * r].reshape(d_out, r)
            da = e_col[d_out * r :].reshape(r, d_in)
            dy = x_cal @ (db @ a_mat + b_mat @ da).T
            j_dense[:, col] = dy.reshape(-1)

        g_explicit = (j_dense.T @ j_dense) / float(n_cal)
        for _ in range(10):
            v = rng.standard_normal(dim)
            np.testing.assert_allclose(mv(v), g_explicit @ v, rtol=1e-12, atol=1e-12)
            self.assertGreaterEqual(float(v @ mv(v)), -1e-15)

    def test_shapley_axioms_efficiency_symmetry_dummy_and_mc_branch(self) -> None:
        # Linear coalition loss L(agg) = 10.0 - sum(agg) on sum-aggregation scaled by M:
        # Since coalition_loss averages peer_deltas over |S|, choose quadratic/target loss and test:
        # 1. Efficiency: sum_i phi_i == L(empty) - L(grand_coalition) ALWAYS holds identically for exact Shapley!
        target = np.array([2.0, -1.0, 3.0], dtype=np.float64)

        def loss_fn(delta: np.ndarray) -> float:
            diff = target - delta
            return float(np.sum(diff * diff))

        d_good_1 = target.copy()
        d_good_2 = target.copy()  # Symmetric twin of peer 0
        d_bad = -2.5 * target     # Poisoned peer

        alloc = allocate_shapley_energy(
            peer_deltas=[d_good_1, d_good_2, d_bad],
            peer_joules=[5.0, 5.0, 5.0],
            val_loss_fn=loss_fn,
            max_exact_peers=6,
        )
        grand_agg = np.mean([d_good_1, d_good_2, d_bad], axis=0)
        expected_total_drop = loss_fn(np.zeros_like(target)) - loss_fn(grand_agg)
        self.assertAlmostEqual(sum(alloc.shapley_phi), expected_total_drop, places=11)
        # Symmetry between peer 0 and peer 1
        self.assertAlmostEqual(alloc.shapley_phi[0], alloc.shapley_phi[1], places=12)
        self.assertAlmostEqual(alloc.weights[0], alloc.weights[1], places=12)
        # Monotone ratchet excludes poisoned peer 2
        self.assertIn(2, alloc.excluded_peers)
        self.assertEqual(alloc.weights[2], 0.0)
        self.assertAlmostEqual(sum(alloc.weights), 1.0, places=12)

        # Monte-Carlo branch (M = 8 > max_exact_peers = 6) determinism & input validation
        peers_8 = [0.8 * target for _ in range(7)] + [-3.0 * target]
        joules_8 = [2.0 + 0.5 * i for i in range(8)]
        a1 = allocate_shapley_energy(peers_8, joules_8, loss_fn, max_exact_peers=6, mc_permutations=24, seed=99)
        a2 = allocate_shapley_energy(peers_8, joules_8, loss_fn, max_exact_peers=6, mc_permutations=24, seed=99)
        self.assertEqual(a1, a2)
        self.assertEqual(a1.weights[7], 0.0)

        with self.assertRaises(ValueError):
            allocate_shapley_energy([d_good_1], [0.0], loss_fn)
        with self.assertRaises(ValueError):
            allocate_shapley_energy([], [], loss_fn)


if __name__ == "__main__":
    unittest.main()
