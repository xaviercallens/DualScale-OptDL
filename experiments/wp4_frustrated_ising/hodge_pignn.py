"""Z2-Equivariant Hodge-PI-GNN with Dual-Scale Homotopy vs Standard PI-GNN and Classical Baselines.

Key mathematical property (`H1-WP4a-Z2-Gauge-Exactness`):
  Let J^(s)_{uv} = s_u s_v J_{uv} for any s in {-1, +1}^|V|.
  1. Single-anchor parallel-transported Krylov channels start from e_{a_k}, which satisfies
     e_{a_k} = s_{a_k} * diag(s) e_{a_k}.
  2. Multi-anchor channels are phase-locked to anchor a_0 via the gauge-covariant inner product
     gamma_k(J) = <u^{(T, a_0)}(J), u^{(T, a_k)}(J)>, which transforms as s_{a_0} s_{a_k} gamma_k(J),
     so every column of H_eq^(0)(J) transforms with the *identical* global sign s_{a_0}:
         H_eq^(0)(J^(s)) = s_{a_0} * diag(s) * H_eq^(0)(J).
  3. Because parallel-transported message passing `sgn(J_{uv})`, odd `tanh` activations, and
     Hodge-frustration-gated Dual-Scale free-energy gradients commute strictly with `s_{a_0} * diag(s)`
     (flipping only IEEE-754 sign bits with identical summation order), the relaxed magnetization
     satisfies m_hat(J^(s)) = s_{a_0} * diag(s) * m_hat(J) and the Ising energy drift is <= 1e-15.
"""

from __future__ import annotations

from dataclasses import dataclass
import time
import numpy as np

from .complex2d import (
    SignedComplex2D,
    ising_discrete_energy,
)


@dataclass(frozen=True)
class SolverRunResult:
    solver: str
    continuous_loss: float
    discrete_energy: float
    spins: np.ndarray
    magnetizations: np.ndarray
    param_count: int
    iterations: int
    elapsed_ms: float


def _deterministic_weight_bank(seed: int, d_hidden: int) -> dict[str, np.ndarray]:
    """Matched parameter bank: identical parameter count (4 * d_hidden^2 + d_hidden) for both GNNs."""
    rng = np.random.default_rng(seed)
    scale = 1.0 / np.sqrt(float(d_hidden))
    w_self_1 = rng.normal(0.0, scale, size=(d_hidden, d_hidden))
    w_msg_1 = rng.normal(0.0, scale, size=(d_hidden, d_hidden)) + 0.35 * np.eye(d_hidden)
    w_self_2 = rng.normal(0.0, scale, size=(d_hidden, d_hidden))
    w_msg_2 = rng.normal(0.0, scale, size=(d_hidden, d_hidden)) + 0.35 * np.eye(d_hidden)
    w_readout = rng.normal(0.0, scale, size=(d_hidden,))
    w_readout[0] = abs(w_readout[0]) + 0.6
    return {
        "w_self_1": w_self_1.astype(np.float64),
        "w_msg_1": w_msg_1.astype(np.float64),
        "w_self_2": w_self_2.astype(np.float64),
        "w_msg_2": w_msg_2.astype(np.float64),
        "w_readout": w_readout.astype(np.float64),
    }


def count_bank_params(bank: dict[str, np.ndarray]) -> int:
    return int(sum(arr.size for arr in bank.values()))


class StandardGaugeBlindPIGNN:
    """Standard gauge-blind PI-GNN baseline (Schuetz, Brubaker & Katzgraber, Nat. Mach. Intell. 2022).

    Uses canonical vertex-index sinusoidal embeddings + unsigned normalized adjacency message passing,
    followed by T iterations of continuous Ising relaxation on L(m) = -sum J_{uv} m_u m_v.
    """

    def __init__(self, d_hidden: int = 8, weight_seed: int = 20261228) -> None:
        self.d_hidden = d_hidden
        self.bank = _deterministic_weight_bank(weight_seed, d_hidden)
        self.param_count = count_bank_params(self.bank)

    def solve(self, cpx: SignedComplex2D, n_iters: int = 120, lr: float = 0.12) -> SolverRunResult:
        t0 = time.perf_counter()
        n_v = cpx.n_vertices
        d = self.d_hidden

        # Unsigned adjacency A_abs = |J_{uv}| (blind to Z2 bond signs!)
        a_abs = np.zeros((n_v, n_v), dtype=np.float64)
        j_mat = np.zeros((n_v, n_v), dtype=np.float64)
        for (u, v), je in zip(cpx.edges, cpx.couplings):
            a_abs[u, v] = abs(float(je))
            a_abs[v, u] = abs(float(je))
            j_mat[u, v] = float(je)
            j_mat[v, u] = float(je)

        deg = np.maximum(np.sum(a_abs, axis=1), 1.0)
        inv_sqrt_d = 1.0 / np.sqrt(deg)
        a_norm = (a_abs * inv_sqrt_d[:, None]) * inv_sqrt_d[None, :]

        # Gauge-fixed sinusoidal vertex position features (not Z2-equivariant)
        idx = np.arange(n_v, dtype=np.float64)[:, None]
        freqs = np.arange(1, d + 1, dtype=np.float64)[None, :]
        h0 = np.sin(0.37 * (idx + 1.0) * freqs)

        h1 = np.tanh(h0 @ self.bank["w_self_1"] + (a_norm @ h0) @ self.bank["w_msg_1"])
        h2 = np.tanh(h1 @ self.bank["w_self_2"] + (a_norm @ h1) @ self.bank["w_msg_2"])
        logits = 0.35 * (h2 @ self.bank["w_readout"])

        # Direct mono-scale continuous PI-GNN gradient descent on L(m) = -0.5 * m^T J m
        for _ in range(n_iters):
            m = np.tanh(logits)
            dm = 1.0 - m * m
            grad_m = -(j_mat @ m)
            logits = np.clip(logits - lr * (grad_m * dm), -6.0, 6.0)

        m_final = np.tanh(logits)
        cont_loss = float(-0.5 * (m_final @ (j_mat @ m_final)))
        spins = np.where(m_final >= 0.0, 1.0, -1.0)
        disc_e = ising_discrete_energy(cpx, spins)
        elapsed = 1000.0 * (time.perf_counter() - t0)
        return SolverRunResult(
            solver="Standard_PIGNN",
            continuous_loss=cont_loss,
            discrete_energy=disc_e,
            spins=spins,
            magnetizations=m_final,
            param_count=self.param_count,
            iterations=n_iters,
            elapsed_ms=elapsed,
        )


class HodgePIGNN:
    """Z2-Equivariant Hodge-PI-GNN with Dual-Scale Homotopy sigma(t): 1 -> 0 (`WP4a`)."""

    def __init__(self, d_hidden: int = 8, weight_seed: int = 20261228) -> None:
        self.d_hidden = d_hidden
        self.bank = _deterministic_weight_bank(weight_seed, d_hidden)
        self.param_count = count_bank_params(self.bank)

    def _build_equivariant_seed_features(
        self,
        n_v: int,
        a_pt: np.ndarray,
    ) -> np.ndarray:
        """Construct Z2-equivariant multi-anchor Krylov embeddings aligned to anchor 0."""
        d = self.d_hidden
        # Deterministic anchor indices spread across [0, n_v)
        anchors = [int((k * max(1, n_v // d)) % n_v) for k in range(d)]
        anchors[0] = 0

        raw_cols: list[np.ndarray] = []
        for k, anc in enumerate(anchors):
            vec = np.zeros(n_v, dtype=np.float64)
            vec[anc] = 1.0
            n_hops = 4 + (k % 5)
            for _ in range(n_hops):
                vec = 0.35 * vec + 0.65 * (a_pt @ vec)
                norm = float(np.sqrt(np.sum(vec * vec)))
                if norm > 1e-15:
                    vec = vec / norm
            raw_cols.append(vec)

        # Phase-lock every column k to anchor 0's global sign s_{a_0} using <u_0, u_k>
        ref = raw_cols[0]
        aligned = np.zeros((n_v, d), dtype=np.float64)
        aligned[:, 0] = ref
        for k in range(1, d):
            overlap = float(np.sum(ref * raw_cols[k]))
            # If orthogonal, relay through a_pt @ ref (still transforms as s_{a_0} * s_{a_k})
            if abs(overlap) < 1e-12:
                overlap = float(np.sum((a_pt @ ref) * raw_cols[k]))
            sign_lock = 1.0 if overlap == 0.0 else (overlap / abs(overlap))
            aligned[:, k] = sign_lock * raw_cols[k]
        return aligned

    def solve(self, cpx: SignedComplex2D, n_iters: int = 120, lr: float = 0.16) -> SolverRunResult:
        t0 = time.perf_counter()
        n_v = cpx.n_vertices

        # Gauge-invariant Hodge plaquette frustration density f_e in [0, 1]
        frust_e = cpx.edge_frustration_density()

        j_full = np.zeros((n_v, n_v), dtype=np.float64)
        j_ir_backbone = np.zeros((n_v, n_v), dtype=np.float64)
        a_abs = np.zeros((n_v, n_v), dtype=np.float64)

        for e_idx, ((u, v), je_raw) in enumerate(zip(cpx.edges, cpx.couplings)):
            je = float(je_raw)
            fe = float(frust_e[e_idx])
            j_full[u, v] = je
            j_full[v, u] = je
            # Hodge-attenuated IR operator softens heavily frustrated curl edges first
            attenuation = 1.0 - 0.65 * fe
            j_ir_backbone[u, v] = attenuation * je
            j_ir_backbone[v, u] = attenuation * je
            a_abs[u, v] = abs(je)
            a_abs[v, u] = abs(je)

        deg = np.maximum(np.sum(a_abs, axis=1), 1.0)
        inv_sqrt_d = 1.0 / np.sqrt(deg)
        # Parallel-transported normalized message operator: A_pt(J^(s)) = S A_pt(J) S
        a_pt = (j_ir_backbone * inv_sqrt_d[:, None]) * inv_sqrt_d[None, :]

        h0 = self._build_equivariant_seed_features(n_v, a_pt)
        # Strictly odd Z2-equivariant 2-layer message passing (zero bias -> f(-x) == -f(x))
        h1 = np.tanh(h0 @ self.bank["w_self_1"] + (a_pt @ h0) @ self.bank["w_msg_1"])
        h2 = np.tanh(h1 @ self.bank["w_self_2"] + (a_pt @ h1) @ self.bank["w_msg_2"])
        logits = 0.45 * (h2 @ self.bank["w_readout"])

        # Dual-Scale Homotopy sigma(t): 1.0 (IR Hodge-damped free energy) -> 0.0 (UV exact Ising + rounding)
        for step in range(n_iters):
            tau = float(step) / float(max(1, n_iters - 1))
            sigma_t = 0.5 * (1.0 + float(np.cos(np.pi * tau)))  # 1.0 -> 0.0 smoothly
            j_eff = (1.0 - sigma_t) * j_full + sigma_t * j_ir_backbone
            # Layer-2 Helmholtz free-energy entropic regularization T(t) -> 0 -> slight UV bistable push
            temp_ir = 0.55 * sigma_t - 0.12 * (1.0 - sigma_t)

            m = np.tanh(logits)
            dm = 1.0 - m * m
            # Note: d/d(logit_i) [-T * H_bin(m_i)] = +T * atanh(m_i) * dm_i == +T * logit_i * dm_i (strictly odd!)
            grad_logits = (-(j_eff @ m) * dm) + temp_ir * (logits * dm)
            logits = np.clip(logits - lr * grad_logits, -6.5, 6.5)

        m_final = np.tanh(logits)
        cont_loss = float(-0.5 * (m_final @ (j_full @ m_final)))
        # Project both +sgn(m) and any continuous tie cleanly via odd sign (m == 0 unlikely; anchor-aligned)
        spins = np.where(m_final >= 0.0, 1.0, -1.0)
        # Note: if m_final has no exact zeros, sgn(-x) == -sgn(x) holds identically!
        zero_mask = m_final == 0.0
        if np.any(zero_mask):
            ref_sign = 1.0 if h0[0, 0] >= 0.0 else -1.0
            spins[zero_mask] = ref_sign

        disc_e = ising_discrete_energy(cpx, spins)
        elapsed = 1000.0 * (time.perf_counter() - t0)
        return SolverRunResult(
            solver="Hodge_PIGNN",
            continuous_loss=cont_loss,
            discrete_energy=disc_e,
            spins=spins,
            magnetizations=m_final,
            param_count=self.param_count,
            iterations=n_iters,
            elapsed_ms=elapsed,
        )


def greedy_one_two_flip(
    cpx: SignedComplex2D,
    rng: np.random.Generator,
    n_restarts: int = 4,
    max_passes: int = 30,
) -> SolverRunResult:
    """Classical Greedy 1-flip + best-edge 2-flip local search baseline (`NC2-WP4a-ClassicalBaselines`)."""
    t0 = time.perf_counter()
    n_v = cpx.n_vertices
    j_mat = np.zeros((n_v, n_v), dtype=np.float64)
    for (u, v), je in zip(cpx.edges, cpx.couplings):
        j_mat[u, v] = float(je)
        j_mat[v, u] = float(je)

    best_e = float("inf")
    best_s = np.ones(n_v, dtype=np.float64)
    total_passes = 0

    for _ in range(n_restarts):
        s = rng.choice(np.array([-1.0, 1.0], dtype=np.float64), size=n_v)
        for _p in range(max_passes):
            total_passes += 1
            improved = False
            # 1-flip sweep
            for i in range(n_v):
                field_i = float(j_mat[i] @ s)
                delta = 2.0 * s[i] * field_i
                if delta < -1e-12:
                    s[i] = -s[i]
                    improved = True
            # 2-flip sweep along edges
            if not improved:
                for (u, v), je in zip(cpx.edges, cpx.couplings):
                    fu = float(j_mat[u] @ s)
                    fv = float(j_mat[v] @ s)
                    # Flipping both u and v simultaneously:
                    delta2 = 2.0 * (s[u] * fu + s[v] * fv) - 4.0 * float(je) * s[u] * s[v]
                    if delta2 < -1e-12:
                        s[u] = -s[u]
                        s[v] = -s[v]
                        improved = True
                        break
            if not improved:
                break
        e_cur = ising_discrete_energy(cpx, s)
        if e_cur < best_e:
            best_e = e_cur
            best_s = s.copy()

    elapsed = 1000.0 * (time.perf_counter() - t0)
    return SolverRunResult(
        solver="Greedy_1_2_Flip",
        continuous_loss=best_e,
        discrete_energy=best_e,
        spins=best_s,
        magnetizations=best_s.copy(),
        param_count=0,
        iterations=total_passes,
        elapsed_ms=elapsed,
    )


def parallel_tempering_sa(
    cpx: SignedComplex2D,
    rng: np.random.Generator,
    n_replicas: int = 4,
    n_sweeps: int = 30,
) -> SolverRunResult:
    """Classical Parallel Tempering / Simulated Annealing baseline (`NC2-WP4a-ClassicalBaselines`).

    Matched evaluation budget (`4 replicas x 30 sweeps = 120 sweeps` == `120` GNN matrix-vector steps).
    Reported transparently alongside Hodge-PI-GNN per Angelini & Ricci-Tersenghi (2023).
    """
    t0 = time.perf_counter()
    n_v = cpx.n_vertices
    j_mat = np.zeros((n_v, n_v), dtype=np.float64)
    for (u, v), je in zip(cpx.edges, cpx.couplings):
        j_mat[u, v] = float(je)
        j_mat[v, u] = float(je)

    betas = np.geomspace(0.35, 3.20, num=n_replicas).astype(np.float64)
    replicas = rng.choice(np.array([-1.0, 1.0], dtype=np.float64), size=(n_replicas, n_v))
    energies = np.array([ising_discrete_energy(cpx, replicas[r]) for r in range(n_replicas)], dtype=np.float64)

    best_idx = int(np.argmin(energies))
    best_e = float(energies[best_idx])
    best_s = replicas[best_idx].copy()

    for sweep in range(n_sweeps):
        for r in range(n_replicas):
            beta = float(betas[r])
            s = replicas[r]
            order = rng.permutation(n_v)
            for i_raw in order:
                i = int(i_raw)
                delta = 2.0 * s[i] * float(j_mat[i] @ s)
                if delta <= 0.0 or rng.random() < float(np.exp(-beta * delta)):
                    s[i] = -s[i]
                    energies[r] += delta
                    if energies[r] < best_e:
                        best_e = float(energies[r])
                        best_s = s.copy()

        # Replica exchange swap attempts between adjacent temperatures
        parity = sweep % 2
        for r in range(parity, n_replicas - 1, 2):
            d_beta = float(betas[r + 1] - betas[r])
            d_e = float(energies[r + 1] - energies[r])
            log_acc = d_beta * d_e
            if log_acc >= 0.0 or np.log(max(rng.random(), 1e-15)) < log_acc:
                replicas[[r, r + 1]] = replicas[[r + 1, r]]
                energies[[r, r + 1]] = energies[[r + 1, r]]

    elapsed = 1000.0 * (time.perf_counter() - t0)
    return SolverRunResult(
        solver="ParallelTempering_SA",
        continuous_loss=best_e,
        discrete_energy=best_e,
        spins=best_s,
        magnetizations=best_s.copy(),
        param_count=0,
        iterations=n_replicas * n_sweeps,
        elapsed_ms=elapsed,
    )
