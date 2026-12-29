"""Non-equilibrium Langevin thermodynamics, RG semigroup, SPD Kubo-Ando & E8 root-shell physics tests (`WP2`).

Verifies 8 theoretical physics foundations of Layers 2 & 3 of DualScale-OptDL:
  1. Exact Gaussian canonical Helmholtz free energy `F(T) = E_0 + (T/2) ln det A - (dT/2) ln(2 pi T)`,
     Gibbs-Bogoliubov KL variational inequality, and MacKay Occam flat-minimum selection via `GGN-SLQ`.
  2. Fokker-Planck / Ornstein-Uhlenbeck Langevin equipartition `<theta (nabla E)^T> = T I_d` and
     Einstein-Smoluchowski stationary covariance `Cov(theta) = T A^-1`.
  3. Jarzynski (1997) exact non-equilibrium work equality `-(1/beta) ln <exp(-beta W)> = Delta F`
     and Clausius Second-Law strict dissipation `<W> > Delta F` under fast non-adiabatic driving.
  4. Exact Fokker-Planck quadrature vs Eyring-Kramers double-well escape rate `tau ~ exp(Delta V / T)`
     and Dual-Scale homotopy barrier collapse (`Delta V(sigma=1) = 0`).
  5. Exact Abelian Renormalization-Group semigroup `R_{sigma_2} o R_{sigma_1} = R_{sqrt(sigma_1^2 + sigma_2^2)}`
     and Parseval spectral energy dissipation of `dualscale_filter_lora`.
  6. Kubo-Ando operator-geometric-mean geodesic convexity `D(G_0 # G_1) < 0.5 (D(G_0) + D(G_1))` and
     `O(d)` / T-duality symmetry of the self-dual U-bowl `tr(G) + tr(G^-1) >= 2d` on `SPD(8)`.
  7. Modular theta-series first shell of `E_8`: exact `240` minimal roots (`112 + 128`), `E_7` inner-product
     distribution `(1, 56, 126, 56, 1)`, `240/240` Voronoi sphere-packing decoding, and covering radius `1.0`.
  8. Landauer `k_B T ln 2` information-energy efficiency ordering & linear thermal-drift cancellation.
"""

from __future__ import annotations

from pathlib import Path
import sys
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.wp2_grokking_occam_probe.dualscale_svd import (  # noqa: E402
    dualscale_filter_lora,
    quantize_e8,
)
from experiments.wp2_grokking_occam_probe.energy_meter import (  # noqa: E402
    CalibratedCounterStream,
    EnergyMeter,
    williams_ab_ba_summary,
)
from experiments.wp2_grokking_occam_probe.ggn_slq_probe import (  # noqa: E402
    estimate_ggn_occam_slq,
)
from experiments.wp2_grokking_occam_probe.local_shapley_energy import (  # noqa: E402
    allocate_shapley_energy,
)


def _random_spd(rng: np.random.Generator, eigs: np.ndarray) -> np.ndarray:
    d = eigs.size
    q, _ = np.linalg.qr(rng.standard_normal((d, d)))
    return (q * eigs[None, :]) @ q.T


def test_thermo01_gaussian_helmholtz_free_energy_gibbs_variational_and_mackay_occam() -> None:
    rng = np.random.default_rng(20261228)
    d = 12
    temp = 0.75
    e0 = 1.25
    theta_star = rng.normal(0.0, 1.0, size=d)
    eigs = np.geomspace(0.4, 6.0, num=d)
    a_mat = _random_spd(rng, eigs)

    _, logdet_a = np.linalg.slogdet(a_mat)
    f_exact = e0 + 0.5 * temp * float(logdet_a) - 0.5 * d * temp * float(np.log(2.0 * np.pi * temp))

    def variational_free_energy(mu: np.ndarray, sigma: np.ndarray) -> float:
        diff = mu - theta_star
        expected_e = e0 + 0.5 * float(diff @ (a_mat @ diff)) + 0.5 * float(np.trace(a_mat @ sigma))
        _, ld_sig = np.linalg.slogdet(sigma)
        entropy_h = 0.5 * d * float(np.log(2.0 * np.pi * np.e)) + 0.5 * float(ld_sig)
        return expected_e - temp * entropy_h

    sigma_opt = temp * np.linalg.inv(a_mat)
    assert abs(variational_free_energy(theta_star, sigma_opt) - f_exact) <= 1.0e-13

    # Gibbs-Bogoliubov inequality: F_var(q) - F_exact == T * KL(q || p_Gibbs) > 0 for any q != p_Gibbs
    mu_bad = theta_star + 0.35 * np.ones(d)
    sigma_bad = 1.4 * sigma_opt + 0.1 * np.eye(d)
    f_bad = variational_free_energy(mu_bad, sigma_bad)
    inv_opt = a_mat / temp
    _, ld_ratio = np.linalg.slogdet(inv_opt @ sigma_bad)
    kl_qp = 0.5 * (
        float(np.trace(inv_opt @ sigma_bad))
        + float((mu_bad - theta_star) @ (inv_opt @ (mu_bad - theta_star)))
        - float(d)
        - float(ld_ratio)
    )
    assert kl_qp > 0.2 and abs((f_bad - f_exact) - temp * kl_qp) <= 1.0e-12

    # MacKay Occam selection: identical E_0 minimum energy, flat basin beats sharp basin via GGN-SLQ
    a_flat = _random_spd(rng, np.linspace(0.3, 1.2, d))
    a_sharp = _random_spd(rng, np.linspace(3.0, 12.0, d))
    rep_flat = estimate_ggn_occam_slq(lambda v: a_flat @ v, dim=d, epsilon=1e-5, num_probes=8, lanczos_steps=12)
    rep_sharp = estimate_ggn_occam_slq(lambda v: a_sharp @ v, dim=d, epsilon=1e-5, num_probes=8, lanczos_steps=12)
    assert (e0 + temp * rep_flat.half_log_det) < (e0 + temp * rep_sharp.half_log_det) - 5.0


def test_thermo02_fokker_planck_ornstein_uhlenbeck_equipartition_and_einstein_covariance() -> None:
    rng = np.random.default_rng(20261229)
    d = 6
    temp = 1.30
    eigs = np.array([0.6, 1.0, 1.5, 2.2, 3.1, 4.0], dtype=np.float64)
    a_mat = _random_spd(rng, eigs)

    # Vectorized overdamped Langevin ensemble d(theta) = -A theta dt + sqrt(2 T) dW_t
    n_ens = 8000
    dt = 0.008
    noise_scale = float(np.sqrt(2.0 * temp * dt))
    theta = rng.normal(0.0, 1.0, size=(n_ens, d)) @ np.linalg.cholesky(temp * np.linalg.inv(a_mat)).T
    for _ in range(250):
        grad = theta @ a_mat.T
        theta = theta - dt * grad + noise_scale * rng.standard_normal((n_ens, d))

    grad_final = theta @ a_mat.T
    # Generalized equipartition theorem: <theta_i (dE / dtheta_j)> == T * delta_{ij}
    virial_tensor = (theta.T @ grad_final) / float(n_ens)
    assert float(np.max(np.abs(virial_tensor - temp * np.eye(d)))) <= 0.06

    emp_cov = (theta.T @ theta) / float(n_ens)
    exact_cov = temp * np.linalg.inv(a_mat)
    rel_cov_err = float(np.linalg.norm(emp_cov - exact_cov)) / float(np.linalg.norm(exact_cov))
    assert rel_cov_err <= 0.05


def test_thermo03_jarzynski_nonequilibrium_work_equality_and_second_law_dissipation() -> None:
    rng = np.random.default_rng(20261230)
    beta = 1.25
    temp = 1.0 / beta
    k_init, k_final = 1.0, 4.0
    c_init, c_final = 0.0, 1.5
    # Exact analytical Delta F = (1 / (2 beta)) * ln(k_final / k_init), independent of center shift c_final!
    delta_f_exact = 0.5 * temp * float(np.log(k_final / k_init))

    n_traj = 60000
    n_steps = 25
    x = rng.normal(c_init, np.sqrt(temp / k_init), size=n_traj)
    work = np.zeros(n_traj, dtype=np.float64)

    kappas = np.linspace(k_init, k_final, n_steps + 1)
    centers = np.linspace(c_init, c_final, n_steps + 1)
    dt_sub = 0.04  # fast non-adiabatic relaxation between work steps -> large irreversible dissipation!

    for s in range(n_steps):
        k0, c0 = float(kappas[s]), float(centers[s])
        k1, c1 = float(kappas[s + 1]), float(centers[s + 1])
        # Protocol work increment dW = E(x; lambda_{s+1}) - E(x; lambda_s)
        work += 0.5 * k1 * ((x - c1) ** 2) - 0.5 * k0 * ((x - c0) ** 2)
        # Exact pi_{beta, lambda_{s+1}}-preserving Ornstein-Uhlenbeck thermal step at (k1, c1)
        decay = float(np.exp(-k1 * dt_sub))
        std_ou = float(np.sqrt((temp / k1) * (1.0 - decay * decay)))
        x = c1 + decay * (x - c1) + std_ou * rng.standard_normal(n_traj)

    mean_work = float(np.mean(work))
    # Log-sum-exp for Jarzynski estimator -(1/beta) ln <exp(-beta W)>
    w_min = float(np.min(work))
    jarzynski_df = w_min - temp * float(np.log(np.mean(np.exp(-beta * (work - w_min)))))

    # Second Law: strict dissipative work <W_diss> = <W> - Delta F > 0.30
    assert (mean_work - delta_f_exact) > 0.30
    # Jarzynski (1997) exact non-equilibrium fluctuation theorem:
    assert abs(jarzynski_df - delta_f_exact) <= 0.015


def test_thermo04_kramers_fokker_planck_escape_and_dualscale_homotopy_barrier_collapse() -> None:
    tilt = 0.12

    def v_pot(x: np.ndarray | float, sigma: float = 0.0) -> np.ndarray | float:
        return (1.0 - sigma) * (0.25 * ((x * x - 1.0) ** 2) - tilt * x) + 0.5 * sigma * ((x - 1.0) ** 2)

    def dv_dx(x: float, sigma: float = 0.0) -> float:
        return (1.0 - sigma) * (x * (x * x - 1.0) - tilt) + sigma * (x - 1.0)

    def d2v_dx2(x: float) -> float:
        return 3.0 * x * x - 1.0

    # Locate exact stationary points of V_0(x): x^3 - x - 0.12 = 0
    roots = np.sort(np.real(np.roots([1.0, 0.0, -1.0, -tilt])))
    x_meta, x_sad, x_glob = float(roots[0]), float(roots[1]), float(roots[2])
    barrier = float(v_pot(x_sad, 0.0) - v_pot(x_meta, 0.0))
    assert barrier > 0.10

    # Exact Fokker-Planck 1D double-quadrature Mean First-Passage Time tau(T) from x_meta to x_glob
    grid = np.linspace(-2.0, x_glob, 1600)
    dx = float(grid[1] - grid[0])
    v_grid = np.asarray(v_pot(grid, 0.0), dtype=np.float64)
    i_start = int(np.argmin(np.abs(grid - x_meta)))

    inv_temps = np.array([14.0, 20.0, 28.0, 36.0], dtype=np.float64)
    ln_taus: list[float] = []
    for beta in inv_temps:
        # Inner integral I(y) = int_{-2}^y exp(-beta * (V(z) - V(y))) dz evaluated stably
        outer_acc = 0.0
        for j in range(i_start, grid.size):
            exponent = beta * (v_grid[j] - v_grid[: j + 1])
            outer_acc += float(np.trapezoid(np.exp(np.minimum(exponent, 500.0)), dx=dx)) * dx
        ln_taus.append(float(np.log(beta * outer_acc)))

    # Arrhenius-Kramers slope d(ln tau)/d(beta) -> Delta V^dagger and prefactor match at beta = 36
    slope = (ln_taus[-1] - ln_taus[-2]) / float(inv_temps[-1] - inv_temps[-2])
    assert abs(slope - barrier) / barrier <= 0.04
    tau_kramers_36 = (2.0 * np.pi / np.sqrt(d2v_dx2(x_meta) * abs(d2v_dx2(x_sad)))) * np.exp(36.0 * barrier)
    assert 0.85 <= float(np.exp(ln_taus[-1]) / tau_kramers_36) <= 1.15

    # Zero-temperature T=0 comparison from x_0 = -1.0: mono-scale traps in x_meta, Dual-Scale reaches x_glob
    x_mono = -1.0
    x_dual = -1.0
    n_steps = 240
    for k in range(n_steps):
        x_mono -= 0.08 * dv_dx(x_mono, sigma=0.0)
        sig_t = max(0.0, 1.0 - float(k) / float(n_steps - 60))
        x_dual -= 0.08 * dv_dx(x_dual, sigma=sig_t)
    assert abs(x_mono - x_meta) <= 1.0e-6
    assert abs(x_dual - x_glob) <= 1.0e-6


def test_thermo05_dualscale_renormalization_group_semigroup_and_parseval_flow() -> None:
    rng = np.random.default_rng(20261231)
    for _ in range(8):
        b0 = rng.standard_normal((48, 10))
        a0 = rng.standard_normal((10, 36))
        s1, s2 = float(rng.uniform(0.2, 1.1)), float(rng.uniform(0.3, 1.4))
        s_eff = float(np.sqrt(s1 * s1 + s2 * s2))

        b1, a1, sing1 = dualscale_filter_lora(b0, a0, sigma=s1)
        b12, a12, sing12 = dualscale_filter_lora(b1, a1, sigma=s2)
        b_eff, a_eff, sing_eff = dualscale_filter_lora(b0, a0, sigma=s_eff)

        # Exact Abelian RG semigroup composition R_{s2} o R_{s1} == R_{sqrt(s1^2 + s2^2)}
        assert float(np.linalg.norm((b12 @ a12) - (b_eff @ a_eff))) <= 1.0e-11
        assert float(np.max(np.abs(sing12 - sing_eff))) <= 1.0e-12

        # Parseval spectral identity ||Delta W(sigma)||_F^2 == sum_k s_k(sigma)^2 & strict UV dissipation
        frob2_1 = float(np.sum((b1 @ a1) ** 2))
        frob2_12 = float(np.sum((b12 @ a12) ** 2))
        assert abs(frob2_1 - float(np.sum(sing1 ** 2))) <= 1.0e-13 * max(1.0, frob2_1)
        assert frob2_12 < frob2_1 < float(np.sum((b0 @ a0) ** 2))


def test_thermo06_spd_riemannian_kubo_ando_geodesic_convexity_and_self_dual_ubowl() -> None:
    rng = np.random.default_rng(20261232)
    d = 8

    def dual_action(g_mat: np.ndarray) -> float:
        return float(np.trace(g_mat) + np.trace(np.linalg.inv(g_mat)))

    def spd_sqrt_and_invsqrt(g_mat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        w, v = np.linalg.eigh(0.5 * (g_mat + g_mat.T))
        return (v * np.sqrt(w)[None, :]) @ v.T, (v * (1.0 / np.sqrt(w))[None, :]) @ v.T

    for _ in range(40):
        g0 = _random_spd(rng, rng.uniform(0.25, 4.5, size=d))
        g1 = _random_spd(rng, rng.uniform(0.25, 4.5, size=d))
        u_orth, _ = np.linalg.qr(rng.standard_normal((d, d)))

        d0 = dual_action(g0)
        d1 = dual_action(g1)
        assert d0 >= 2.0 * d + 1.0e-6
        assert abs(dual_action(np.linalg.inv(g0)) - d0) <= 1.0e-11
        assert abs(dual_action(u_orth @ g0 @ u_orth.T) - d0) <= 1.0e-11

        # Riemannian SPD geodesic midpoint (Kubo-Ando operator geometric mean G_0 # G_1)
        s0, is0 = spd_sqrt_and_invsqrt(g0)
        mid_inner, _ = spd_sqrt_and_invsqrt(is0 @ g1 @ is0)
        g_mid = s0 @ mid_inner @ s0
        assert dual_action(g_mid) < 0.5 * (d0 + d1) - 1.0e-7


def test_thermo07_e8_modular_theta_240_roots_voronoi_packing_and_deep_hole() -> None:
    roots_list: list[np.ndarray] = []
    # 112 integer roots in D_8: (+-1, +-1, 0^6)
    for i in range(8):
        for j in range(i + 1, 8):
            for si in (-1.0, 1.0):
                for sj in (-1.0, 1.0):
                    v = np.zeros(8, dtype=np.float64)
                    v[i], v[j] = si, sj
                    roots_list.append(v)
    # 128 spinor roots in D_8 + 1/2: (+-1/2)^8 with even number of minus signs
    for mask in range(256):
        if (bin(mask).count("1") % 2) == 0:
            v = np.array([-0.5 if ((mask >> b) & 1) else 0.5 for b in range(8)], dtype=np.float64)
            roots_list.append(v)

    roots = np.stack(roots_list, axis=0)
    assert roots.shape == (240, 8)
    assert np.allclose(np.sum(roots * roots, axis=1), 2.0)

    # Exact E_7 subset inner-product shell structure wrt any fixed E_8 root: (1, 56, 126, 56, 1)
    dots = np.rint(roots @ roots[0]).astype(np.int64)
    counts = [int(np.sum(dots == val)) for val in (-2, -1, 0, 1, 2)]
    assert counts == [1, 56, 126, 56, 1]

    # Exact sphere-packing Voronoi radius r_pack = sqrt(2)/2: perturbations ||delta|| < r_pack decode 240/240
    rng = np.random.default_rng(20261233)
    dirs = rng.standard_normal((240, 8))
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    perturbed = roots + 0.69 * dirs  # 0.69 < 1/sqrt(2) = 0.70710678
    decoded = quantize_e8(perturbed, scale=1.0)
    assert float(np.max(np.abs(decoded - roots))) <= 1.0e-14

    # Orthoplex deep hole h = (1, 0^7) lies at exact covering radius R_cov = 1.0
    deep_hole = np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=np.float64)
    q_hole = quantize_e8(deep_hole, scale=1.0)
    assert abs(float(np.linalg.norm(deep_hole - q_hole)) - 1.0) <= 1.0e-14


def test_thermo08_landauer_energy_per_bit_ordering_and_thermal_drift_williams_cancellation() -> None:
    kb_t_ln2 = 1.380649e-23 * 300.0 * float(np.log(2.0))
    assert kb_t_ln2 > 2.8e-21

    # Peer 0 achieves identical validation drop at 3x lower Joule budget -> receives 3x Shapley weight
    target = np.array([1.0, -1.0, 0.5, -0.5], dtype=np.float64)
    alloc = allocate_shapley_energy(
        peer_deltas=[0.6 * target, 0.6 * target, -1.5 * target],
        peer_joules=[10.0, 30.0, 15.0],
        val_loss_fn=lambda d: float(np.sum((d - target) ** 2)),
    )
    assert alloc.weights[2] == 0.0
    assert abs(alloc.weights[0] / alloc.weights[1] - 3.0) <= 1.0e-12

    # Balanced AB/BA Williams crossover cancels linear ambient thermal power drift P_drift(step) = 0.8 * step
    stream = CalibratedCounterStream()
    meter = EnergyMeter(backend=stream)
    step_clock = 0

    def run_with_linear_drift(true_joules: float) -> None:
        nonlocal step_clock
        step_clock += 1
        stream.advance(true_joules + 0.8 * float(step_clock))

    summary = williams_ab_ba_summary(
        meter,
        arm_a=lambda: run_with_linear_drift(40.0),
        arm_b=lambda: run_with_linear_drift(40.0),
        blocks=4,
    )
    assert summary["status"] == "MEASURED"
    assert abs(float(summary["mean_joules_a"]) - float(summary["mean_joules_b"])) <= 1.0e-12  # type: ignore[arg-type]
