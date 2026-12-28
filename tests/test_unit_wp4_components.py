"""Granular unit tests for WP4 components: cellular Hodge cohomology & orthogonal split,
Z2 gauge involution, local optimality of Greedy 1+2-flip, OutwardIv Monte-Carlo enclosure,
dyadic weight quantization, DyadicRealNVP point-in-interval soundness, and brute-force Ising oracle.
"""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.wp4_frustrated_ising.certified_ising_dual import (
    DyadicRealNVP,
    OutwardIv,
    build_frustrated_triangular_ladder,
    exact_ground_state_ising,
    is_exact_dyadic_value,
    quantize_dyadic,
)
from experiments.wp4_frustrated_ising.complex2d import (
    SignedComplex2D,
    apply_z2_gauge,
    build_ea_2d_torus,
    build_frustrated_3regular,
    ising_discrete_energy,
)
from experiments.wp4_frustrated_ising.hodge_pignn import (
    HodgePIGNN,
    StandardGaugeBlindPIGNN,
    greedy_one_two_flip,
)


class WP4ComponentUnitTests(unittest.TestCase):
    def test_cellular_2torus_harmonic_betti_numbers_and_orthogonal_hodge_split(self) -> None:
        # On a 6x6 periodic 2-torus T^2 with all 36 C4 plaquettes filled:
        # |V| = 36, |E| = 72, |F| = 36 -> rank(B1) = 35, rank(B2) = 35, dim ker(L1) = 72 - 35 - 35 = 2 = beta_1(T^2)!
        torus = build_ea_2d_torus(6, np.random.default_rng(20261228))
        b1 = torus.boundary_b1()
        b2 = torus.boundary_b2()
        l1 = torus.hodge_1_laplacian()

        rank_b1 = int(np.linalg.matrix_rank(b1, tol=1e-10))
        rank_b2 = int(np.linalg.matrix_rank(b2, tol=1e-10))
        evals_l1, evecs_l1 = np.linalg.eigh(l1)
        harmonic_mask = np.abs(evals_l1) < 1e-10
        dim_h1 = int(np.sum(harmonic_mask))

        self.assertEqual(rank_b1, 35)
        self.assertEqual(rank_b2, 35)
        self.assertEqual(dim_h1, 2)
        self.assertEqual(rank_b1 + rank_b2 + dim_h1, torus.n_edges)

        # Orthogonal 3-way Hodge decomposition of random 1-cochains omega = omega_grad + omega_curl + omega_harm
        u_grad, _, _ = np.linalg.svd(b1.T, full_matrices=False)
        q_grad = u_grad[:, :rank_b1]
        u_curl, _, _ = np.linalg.svd(b2, full_matrices=False)
        q_curl = u_curl[:, :rank_b2]
        q_harm = evecs_l1[:, harmonic_mask]

        rng = np.random.default_rng(42)
        for _ in range(10):
            omega = rng.standard_normal(torus.n_edges)
            w_grad = q_grad @ (q_grad.T @ omega)
            w_curl = q_curl @ (q_curl.T @ omega)
            w_harm = q_harm @ (q_harm.T @ omega)

            np.testing.assert_allclose(w_grad + w_curl + w_harm, omega, atol=1e-11)
            self.assertLessEqual(abs(float(w_grad @ w_curl)), 1e-11)
            self.assertLessEqual(abs(float(w_grad @ w_harm)), 1e-11)
            self.assertLessEqual(abs(float(w_curl @ w_harm)), 1e-11)
            np.testing.assert_allclose(l1 @ w_harm, np.zeros(torus.n_edges), atol=1e-11)

    def test_contractible_planar_patch_has_zero_harmonic_1forms(self) -> None:
        # Open 3x3 planar grid with all 4 elementary squares filled: contractible -> dim ker(L1) == 0!
        edges_set: set[tuple[int, int]] = set()
        faces: list[tuple[int, ...]] = []
        for r in range(2):
            for c in range(2):
                v00 = r * 3 + c
                v01 = r * 3 + (c + 1)
                v11 = (r + 1) * 3 + (c + 1)
                v10 = (r + 1) * 3 + c
                for a, b in ((v00, v01), (v01, v11), (v11, v10), (v10, v00)):
                    edges_set.add((a, b) if a < b else (b, a))
                faces.append((v00, v01, v11, v10))
        edges = tuple(sorted(edges_set))
        patch = SignedComplex2D(
            name="planar_2x2_patch",
            n_vertices=9,
            edges=edges,
            faces=tuple(faces),
            couplings=np.ones(len(edges), dtype=np.float64),
        )
        np.testing.assert_allclose(patch.boundary_b1() @ patch.boundary_b2(), 0.0, atol=1e-15)
        evals = np.linalg.eigvalsh(patch.hodge_1_laplacian())
        self.assertEqual(int(np.sum(np.abs(evals) < 1e-10)), 0)

    def test_apply_z2_gauge_involution_and_invalid_input_rejection(self) -> None:
        cpx = build_ea_2d_torus(4, np.random.default_rng(7))
        s = np.where(np.arange(cpx.n_vertices) % 2 == 0, 1.0, -1.0)
        twice = apply_z2_gauge(apply_z2_gauge(cpx, s), s)
        np.testing.assert_array_equal(twice.couplings, cpx.couplings)

        with self.assertRaises(ValueError):
            apply_z2_gauge(cpx, np.ones(cpx.n_vertices - 1))
        with self.assertRaises(ValueError):
            bad_s = s.copy()
            bad_s[0] = 0.5
            apply_z2_gauge(cpx, bad_s)

    def test_frustrated_3regular_degree_invariants_and_cycle_validity(self) -> None:
        cpx = build_frustrated_3regular(20, np.random.default_rng(20261228), p_neg=0.65)
        self.assertEqual(cpx.connected_components(), 1)
        self.assertEqual(cpx.betti_1_graph(), 30 - 20 + 1)

        deg = [0] * cpx.n_vertices
        edge_set = set(cpx.edges)
        for u, v in cpx.edges:
            self.assertLess(u, v)
            deg[u] += 1
            deg[v] += 1
        self.assertTrue(all(d == 3 for d in deg))

        for cyc in cpx.faces:
            self.assertGreaterEqual(len(cyc), 3)
            self.assertLessEqual(len(cyc), 8)
            self.assertEqual(len(set(cyc)), len(cyc))
            for idx in range(len(cyc)):
                a, b = cyc[idx], cyc[(idx + 1) % len(cyc)]
                self.assertIn((a, b) if a < b else (b, a), edge_set)

    def test_gnn_parameter_parity_and_global_spin_flip_symmetry(self) -> None:
        for d in (4, 8, 12):
            s_gnn = StandardGaugeBlindPIGNN(d_hidden=d, weight_seed=99)
            h_gnn = HodgePIGNN(d_hidden=d, weight_seed=99)
            self.assertEqual(s_gnn.param_count, h_gnn.param_count)
            self.assertEqual(h_gnn.param_count, 4 * d * d + d)

        cpx = build_ea_2d_torus(4, np.random.default_rng(11))
        spins = np.where(np.arange(cpx.n_vertices) % 3 == 0, -1.0, 1.0)
        self.assertEqual(ising_discrete_energy(cpx, spins), ising_discrete_energy(cpx, -spins))

    def test_greedy_one_two_flip_reaches_true_1flip_and_edge_2flip_local_minimum(self) -> None:
        cpx = build_frustrated_3regular(18, np.random.default_rng(20261228))
        res = greedy_one_two_flip(cpx, np.random.default_rng(123), n_restarts=3, max_passes=40)
        e_star = res.discrete_energy
        s_star = res.spins

        # Verify no single-vertex flip lowers energy
        for i in range(cpx.n_vertices):
            cand = s_star.copy()
            cand[i] = -cand[i]
            self.assertGreaterEqual(ising_discrete_energy(cpx, cand), e_star - 1e-12)

        # Verify no edge-adjacent 2-spin flip lowers energy
        for u, v in cpx.edges:
            cand = s_star.copy()
            cand[u] = -cand[u]
            cand[v] = -cand[v]
            self.assertGreaterEqual(ising_discrete_energy(cpx, cand), e_star - 1e-12)

    def test_outward_iv_monte_carlo_soundness_and_fail_closed_errors(self) -> None:
        with self.assertRaises(ValueError):
            OutwardIv(2.0, 1.0)
        with self.assertRaises(ValueError):
            OutwardIv(float("nan"), 1.0)
        with self.assertRaises(ZeroDivisionError):
            _ = OutwardIv.point(1.0) / OutwardIv(-0.5, 0.5)

        rng = np.random.default_rng(20261228)
        for _ in range(400):
            a_lo = float(rng.uniform(-4.0, 4.0))
            a_hi = a_lo + float(rng.uniform(0.0, 1.5))
            b_lo = float(rng.uniform(-4.0, 4.0))
            b_hi = b_lo + float(rng.uniform(0.0, 1.5))
            iv_a = OutwardIv(a_lo, a_hi)
            iv_b = OutwardIv(b_lo, b_hi)
            a = float(rng.uniform(a_lo, a_hi))
            b = float(rng.uniform(b_lo, b_hi))

            for iv_res, pt_res in (
                (iv_a + iv_b, a + b),
                (iv_a - iv_b, a - b),
                (iv_a * iv_b, a * b),
                (-iv_a, -a),
                (iv_a.abs_iv(), abs(a)),
                (iv_a.softsign_unit(), a / (1.0 + abs(a))),
                (iv_a.exp_bounded(), math.exp(a)),
            ):
                self.assertLessEqual(iv_res.lo, pt_res)
                self.assertLessEqual(pt_res, iv_res.hi)

            ss = iv_a.softsign_unit()
            self.assertGreaterEqual(ss.lo, -1.0)
            self.assertLessEqual(ss.hi, 1.0)

            p_lo = float(rng.uniform(0.2, 3.0))
            p_hi = p_lo + float(rng.uniform(0.01, 1.0))
            iv_p = OutwardIv(p_lo, p_hi)
            p = float(rng.uniform(p_lo, p_hi))
            q_iv = iv_a / iv_p
            self.assertLessEqual(q_iv.lo, a / p)
            self.assertLessEqual(a / p, q_iv.hi)

    def test_dyadic_quantization_exactness_and_non_dyadic_detection(self) -> None:
        arr = np.array([0.0, 1.0 / 3.0, -math.pi, 1.0 / (1 << 24)], dtype=np.float64)
        q = quantize_dyadic(arr, bits=24)
        for val in q:
            self.assertTrue(is_exact_dyadic_value(float(val), bits=24))

        self.assertFalse(is_exact_dyadic_value(1.0 / 3.0, bits=24))
        self.assertFalse(is_exact_dyadic_value(1.0 / (1 << 25), bits=24))
        self.assertFalse(is_exact_dyadic_value(float("nan"), bits=24))
        self.assertFalse(is_exact_dyadic_value(float("inf"), bits=24))

    def test_dyadic_realnvp_interval_encloses_float64_point_forward_pass(self) -> None:
        dim = 12
        target = np.where(np.arange(dim) % 2 == 0, 1.0, -1.0)
        flow = DyadicRealNVP(dim=dim, target_spin=target, seed=20261228)
        h = flow.half
        rng = np.random.default_rng(77)

        def softsign_np(v: np.ndarray) -> np.ndarray:
            return v / (1.0 + np.abs(v))

        for _ in range(20):
            z = rng.normal(0.0, 0.6, size=dim)
            m_iv, ldj_iv = flow.forward_interval(z)

            # Exact point forward pass in float64
            xa = z[:h]
            xb = z[h:]
            s1 = 0.25 * softsign_np(flow.w_s1 @ xa)
            yb = xb * np.exp(s1) + (flow.w_t1 @ xa + flow.b_t1)
            hb = softsign_np(yb)
            s2 = 0.25 * softsign_np(flow.w_s2 @ hb)
            ya = xa * np.exp(s2) + (flow.w_t2 @ hb + flow.b_t2)
            m_pt = softsign_np(np.concatenate([ya, yb]))
            ldj_pt = float(np.sum(s1) + np.sum(s2))

            self.assertLessEqual(ldj_iv.lo, ldj_pt + 1e-15)
            self.assertLessEqual(ldj_pt - 1e-15, ldj_iv.hi)
            for idx in range(dim):
                self.assertLessEqual(m_iv[idx].lo, float(m_pt[idx]) + 1e-15)
                self.assertLessEqual(float(m_pt[idx]) - 1e-15, m_iv[idx].hi)

    def test_exact_ground_state_ising_matches_unfixed_full_2_pow_n_enumeration(self) -> None:
        ladder = build_frustrated_triangular_ladder(10)
        e_fast, s_fast = exact_ground_state_ising(ladder)
        self.assertAlmostEqual(ising_discrete_energy(ladder, s_fast), e_fast, places=12)

        # Full 2^10 = 1024 brute-force check without s_0 = +1 gauge fixing
        brute_min = float("inf")
        for mask in range(1 << ladder.n_vertices):
            spins = np.array(
                [1.0 if ((mask >> i) & 1) == 1 else -1.0 for i in range(ladder.n_vertices)],
                dtype=np.float64,
            )
            brute_min = min(brute_min, ising_discrete_energy(ladder, spins))
        self.assertEqual(e_fast, brute_min)


if __name__ == "__main__":
    unittest.main()
