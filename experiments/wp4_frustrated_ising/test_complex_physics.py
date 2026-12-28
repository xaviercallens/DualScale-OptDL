"""Advanced statistical mechanics & Z2 lattice gauge-theory physics tests for WP4.

Verifies 8 non-perturbative laws of disordered spin-glass & lattice-gauge physics:
  1. Exact canonical fluctuation-dissipation identities (`U = -d ln Z / d beta`,
     `C_V = beta^2 Var(E) = -beta^2 dU / d beta`), high-T cumulant expansion, and
     zero-temperature Wannier/Pauling residual entropy `S(inf) = ln Omega_gs`.
  2. Nishimori (1981) exact spin-glass gauge theorem `<[E]>_{beta_p} = -|E| (2p - 1)`
     and specific-heat bound along `beta_p = 0.5 ln(p / (1 - p))`.
  3. van der Waerden (1941) high-temperature Eulerian cycle expansion over `ker_{F_2}(B_1)`.
  4. Exact `4x4` transfer-matrix trace equivalence on frustrated periodic two-leg ladders.
  5. Toulouse (1977) even vortex parity on `T^2` and pure `H^1(T^2; Z_2)` non-contractible
     Wilson-loop topological domain wall (`0` frustrated local plaquettes, `+2L` energy jump).
  6. Parisi / Edwards-Anderson replica overlap distribution `P(q)` moments, `<q^2>` identity,
     and `Z_2` gauge invariance.
  7. Exact Markov transition matrix detailed balance for Metropolis & Parallel Tempering
     replica exchange plus Arrhenius spectral-gap barrier slowdown.
  8. Lee-Yang (1952) unit-circle root theorem (`|z_m| = 1` for `J_e > 0`) vs frustrated departure.
"""

from __future__ import annotations

from pathlib import Path
import sys
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.wp4_frustrated_ising.certified_ising_dual import (  # noqa: E402
    build_certified_ising_bracket,
    build_frustrated_triangular_ladder,
    exact_ground_state_ising,
)
from experiments.wp4_frustrated_ising.complex2d import (  # noqa: E402
    SignedComplex2D,
    apply_z2_gauge,
    build_ea_2d_torus,
    build_frustrated_3regular,
    extract_short_cycle_faces,
)


def _all_spin_states(n_vertices: int) -> np.ndarray:
    """Return all `2^N` Ising spin configurations of shape `(2^N, N)` in `{-1.0, +1.0}`."""
    masks = np.arange(1 << n_vertices, dtype=np.uint32)[:, None]
    shifts = np.arange(n_vertices, dtype=np.uint32)[None, :]
    return 2.0 * ((masks >> shifts) & 1).astype(np.float64) - 1.0


def _all_energies(cpx: SignedComplex2D, states: np.ndarray) -> np.ndarray:
    u_idx = np.array([e[0] for e in cpx.edges], dtype=np.int64)
    v_idx = np.array([e[1] for e in cpx.edges], dtype=np.int64)
    return -((states[:, u_idx] * states[:, v_idx]) @ cpx.couplings)


def _canonical_thermo(energies: np.ndarray, beta: float) -> tuple[float, float, float, float, float]:
    """Exact `(ln_z, free_energy_F, internal_energy_U, entropy_S, specific_heat_Cv)`."""
    e_min = float(np.min(energies))
    boltz = np.exp(-beta * (energies - e_min))
    z_shift = float(np.sum(boltz))
    ln_z = -beta * e_min + float(np.log(z_shift))
    probs = boltz / z_shift
    u_val = float(np.sum(probs * energies))
    e2_val = float(np.sum(probs * (energies * energies)))
    f_val = -ln_z / beta if beta > 0.0 else float("-inf")
    s_val = beta * (u_val - f_val) if beta > 0.0 else float(np.log(energies.size))
    cv_val = (beta * beta) * max(0.0, e2_val - u_val * u_val)
    return ln_z, f_val, u_val, s_val, cv_val


def test_phys01_exact_canonical_thermodynamics_fluctuation_dissipation_and_degeneracy() -> None:
    cpx = build_frustrated_triangular_ladder(12)
    states = _all_spin_states(12)
    energies = _all_energies(cpx, states)
    cert = build_certified_ising_bracket(cpx, seed=20261228)
    e_dual = float(cert["e_dual_float"])

    beta0 = 0.85
    h = 2.0e-4
    _, f0, u0, _, cv0 = _canonical_thermo(energies, beta0)
    lnz_p2, _, _, _, _ = _canonical_thermo(energies, beta0 + 2.0 * h)
    lnz_p1, _, u_p1, _, _ = _canonical_thermo(energies, beta0 + h)
    lnz_m1, _, u_m1, _, _ = _canonical_thermo(energies, beta0 - h)
    lnz_m2, _, _, _, _ = _canonical_thermo(energies, beta0 - 2.0 * h)

    # 1. Fluctuation-dissipation: U(beta) == -d(ln Z)/d(beta) and C_V == -beta^2 dU/d(beta)
    d_lnz = (-lnz_p2 + 8.0 * lnz_p1 - 8.0 * lnz_m1 + lnz_m2) / (12.0 * h)
    du_dbeta = (u_p1 - u_m1) / (2.0 * h)
    e_gs = float(np.min(energies))
    max_entropic_drop = 12.0 * float(np.log(2.0)) / beta0
    assert abs(u0 - (-d_lnz)) <= 1.0e-10
    assert abs(cv0 - (-(beta0 * beta0) * du_dbeta)) <= 1.0e-7
    assert cv0 > 0.0 and (e_dual - max_entropic_drop) <= f0 <= e_gs <= u0 and e_dual <= e_gs

    # 2. High-temperature cumulant expansion up to 3rd-order triangle holonomy flux:
    # ln Z(beta) = N ln 2 + 0.5 * beta^2 * sum(J_e^2) + beta^3 * sum_{triangle in F} (J_1 J_2 J_3) + O(beta^4)
    b_hi = 1.0e-3
    lnz_hi, _, _, _, _ = _canonical_thermo(energies, b_hi)
    tri_flux = float(np.sum(cpx.plaquette_holonomies()))  # 12 frustrated unit triangles -> -12.0
    expected_hi = (
        12.0 * float(np.log(2.0))
        + 0.5 * (b_hi ** 2) * float(np.sum(cpx.couplings ** 2))
        + (b_hi ** 3) * tri_flux
    )
    assert abs(lnz_hi - expected_hi) <= 1.0e-10

    # 3. Zero-temperature Wannier/Pauling residual entropy S(beta -> inf) = ln(Omega_gs)
    omega_gs = int(np.sum(np.abs(energies - e_gs) <= 1.0e-12))
    assert omega_gs > 2 and (omega_gs % 2) == 0
    _, f_low, u_low, s_low, _ = _canonical_thermo(energies, 60.0)
    assert abs(u_low - e_gs) <= 1.0e-12
    assert abs(f_low - (e_gs - float(np.log(omega_gs)) / 60.0)) <= 1.0e-12
    assert abs(s_low - float(np.log(omega_gs))) <= 1.0e-10


def test_phys02_nishimori_line_exact_gauge_disorder_internal_energy_theorem() -> None:
    # Non-bipartite 3-prism (|V|=6, |E|=9: two triangles + three C4 rungs); exact sum over ALL 2^9=512 bond configs
    edges = ((0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5), (0, 3), (1, 4), (2, 5))
    states = _all_spin_states(6)  # (64, 6)
    u_idx = np.array([e[0] for e in edges], dtype=np.int64)
    v_idx = np.array([e[1] for e in edges], dtype=np.int64)
    spin_bonds = states[:, u_idx] * states[:, v_idx]  # (64, 9)
    all_j = _all_spin_states(9)  # (512, 9) in {-1, +1}
    n_plus = np.sum(all_j > 0.0, axis=1)
    n_minus = 9 - n_plus
    e_table = -(all_j @ spin_bonds.T)  # (512, 64) energy for every (J, sigma)

    for p in (0.60, 0.75, 0.88):
        beta_p = 0.5 * float(np.log(p / (1.0 - p)))
        weights_j = (p ** n_plus) * ((1.0 - p) ** n_minus)
        assert abs(float(np.sum(weights_j)) - 1.0) <= 1.0e-13

        shift = np.min(e_table, axis=1, keepdims=True)
        boltz = np.exp(-beta_p * (e_table - shift))
        probs_s = boltz / np.sum(boltz, axis=1, keepdims=True)
        u_per_j = np.sum(probs_s * e_table, axis=1)
        e2_per_j = np.sum(probs_s * (e_table * e_table), axis=1)
        cv_per_j = (beta_p * beta_p) * (e2_per_j - u_per_j * u_per_j)

        # Nishimori (1981) exact internal energy: <[E]>_{beta_p} = -|E| tanh(beta_p) = -9 (2p - 1)
        disorder_avg_u = float(np.sum(weights_j * u_per_j))
        exact_nishimori_u = -9.0 * (2.0 * p - 1.0)
        assert abs(disorder_avg_u - exact_nishimori_u) <= 1.0e-13

        # Nishimori specific-heat upper bound: <[C_V]>_{beta_p} <= |E| * beta_p^2 * sech^2(beta_p)
        disorder_avg_cv = float(np.sum(weights_j * cv_per_j))
        cv_upper = 9.0 * (beta_p * beta_p) * (4.0 * p * (1.0 - p))
        assert disorder_avg_cv <= cv_upper + 1.0e-12

    # Off-Nishimori negative control (beta = 2.2 * beta_p at p = 0.75 breaks equality)
    p_nc = 0.75
    beta_off = 2.2 * 0.5 * float(np.log(p_nc / (1.0 - p_nc)))
    w_nc = (p_nc ** n_plus) * ((1.0 - p_nc) ** n_minus)
    boltz_off = np.exp(-beta_off * (e_table - np.min(e_table, axis=1, keepdims=True)))
    u_off = float(np.sum(w_nc * np.sum((boltz_off / np.sum(boltz_off, axis=1, keepdims=True)) * e_table, axis=1)))
    assert abs(u_off - (-9.0 * (2.0 * p_nc - 1.0))) > 0.25


def test_phys03_van_der_waerden_high_temp_eulerian_cycle_expansion_via_ker_b1() -> None:
    # Frustrated 8-vertex Mobius ladder with inhomogeneous continuous couplings (|V|=8, |E|=12, beta_1=5)
    raw_edges = [
        (0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (0, 7),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    edges = tuple(sorted((min(a, b), max(a, b)) for a, b in raw_edges))
    rng = np.random.default_rng(20261228)
    couplings = rng.uniform(-1.1, 1.1, size=len(edges))
    cpx = SignedComplex2D(name="Mobius8", n_vertices=8, edges=edges, faces=(), couplings=couplings)

    beta = 0.65
    lnz_exact, _, _, _, _ = _canonical_thermo(_all_energies(cpx, _all_spin_states(8)), beta)
    z_exact = float(np.exp(lnz_exact))

    # Enumerate Eulerian subgraph 1-cycles z in {0,1}^|E| satisfying B_1 z == 0 (mod 2)
    b1_mod2 = np.abs(cpx.boundary_b1()).astype(np.int64)
    edge_masks = _all_spin_states(len(edges)) > 0.0  # (4096, 12) boolean
    degrees_mod2 = (edge_masks.astype(np.int64) @ b1_mod2.T) % 2
    cycle_subgraphs = edge_masks[np.all(degrees_mod2 == 0, axis=1)]
    assert cycle_subgraphs.shape[0] == (1 << cpx.betti_1_graph())

    tanh_w = np.tanh(beta * couplings)
    loop_sum = float(np.sum(np.prod(np.where(cycle_subgraphs, tanh_w[None, :], 1.0), axis=1)))
    z_vdw = float(1 << 8) * float(np.prod(np.cosh(beta * couplings))) * loop_sum
    assert abs(z_vdw - z_exact) <= 1.0e-11 * abs(z_exact)


def test_phys04_transfer_matrix_trace_matches_exact_frustrated_two_leg_ladder() -> None:
    # Periodic L=6 frustrated two-leg ladder (|V|=12, 2^12=4096 spin configs) with inhomogeneous signed couplings
    n_rungs = 6
    rng = np.random.default_rng(20261230)
    j_rung = rng.uniform(-1.2, 1.2, size=n_rungs)
    j_top = rng.uniform(-1.2, 1.2, size=n_rungs)
    j_bot = rng.uniform(-1.2, 1.2, size=n_rungs)
    j_diag = rng.uniform(-1.2, 1.2, size=n_rungs)

    edge_map: dict[tuple[int, int], float] = {}
    for k in range(n_rungs):
        kn = (k + 1) % n_rungs
        t0, t1, b0, b1 = k, kn, n_rungs + k, n_rungs + kn
        for (a, b), jv in (((t0, b0), j_rung[k]), ((t0, t1), j_top[k]), ((b0, b1), j_bot[k]), ((t1, b0), j_diag[k])):
            key = (a, b) if a < b else (b, a)
            edge_map[key] = float(jv)

    edges = tuple(sorted(edge_map.keys()))
    cpx = SignedComplex2D(
        name="Ladder12", n_vertices=12, edges=edges, faces=(),
        couplings=np.array([edge_map[e] for e in edges], dtype=np.float64),
    )
    energies = _all_energies(cpx, _all_spin_states(12))
    rung_states = np.array([[-1.0, -1.0], [-1.0, 1.0], [1.0, -1.0], [1.0, 1.0]], dtype=np.float64)

    for beta in (0.35, 1.15, 2.40):
        lnz_exact, _, _, _, _ = _canonical_thermo(energies, beta)
        prod_t = np.eye(4, dtype=np.float64)
        for k in range(n_rungs):
            t_k = np.zeros((4, 4), dtype=np.float64)
            for a_i, (st0, sb0) in enumerate(rung_states):
                for b_i, (st1, sb1) in enumerate(rung_states):
                    e_slice = -(
                        j_rung[k] * st0 * sb0 + j_top[k] * st0 * st1
                        + j_bot[k] * sb0 * sb1 + j_diag[k] * st1 * sb0
                    )
                    t_k[a_i, b_i] = float(np.exp(-beta * e_slice))
            prod_t = prod_t @ t_k
        lnz_tm = float(np.log(np.trace(prod_t)))
        assert abs(lnz_tm - lnz_exact) <= 1.0e-11


def test_phys05_toulouse_vortex_even_parity_and_cohomological_h1_wilson_loop_domain_wall() -> None:
    rng = np.random.default_rng(20261231)
    # 1. Closed 2-torus Gauss/Bianchi law: total number of frustrated plaquettes is ALWAYS even
    for _ in range(50):
        tor = build_ea_2d_torus(4, rng)
        hol = tor.plaquette_holonomies()
        assert int(np.sum(hol < 0.0)) % 2 == 0
        assert float(np.prod(hol)) == 1.0

    # 2. Pure cohomological H^1(T^2; Z_2) frustration: 0 frustrated local C4 plaquettes, non-trivial Wilson loop!
    ferro_tor = build_ea_2d_torus(4, rng)
    ferro = SignedComplex2D(
        name="FerroTorus4x4", n_vertices=16, edges=ferro_tor.edges, faces=ferro_tor.faces,
        couplings=np.ones(ferro_tor.n_edges, dtype=np.float64),
    )
    e_gs_ferro, _ = exact_ground_state_ising(ferro)
    assert abs(e_gs_ferro - (-32.0)) <= 1.0e-12

    # Flip J_e = -1 along the closed dual vertical seam {(r,0)--(r,1) for r=0..3}
    seam_edges = {tuple(sorted((4 * r + 0, 4 * r + 1))) for r in range(4)}
    h1_couplings = np.array([-1.0 if e in seam_edges else 1.0 for e in ferro.edges], dtype=np.float64)
    h1_torus = SignedComplex2D(
        name="AharonovBohm_H1_Torus4x4", n_vertices=16, edges=ferro.edges, faces=ferro.faces,
        couplings=h1_couplings,
    )
    # Every local C4 plaquette intersects the dual seam in 0 or 2 edges -> ALL 16 local holonomies are +1!
    assert np.all(h1_torus.plaquette_holonomies() == 1.0)
    assert float(np.max(h1_torus.edge_frustration_density())) == 0.0
    # Non-contractible horizontal cycle (0 -> 1 -> 2 -> 3 -> 0) has Wilson holonomy -1 -> domain wall costs +2*L = +8!
    e_gs_h1, _ = exact_ground_state_ising(h1_torus)
    assert abs(e_gs_h1 - (-24.0)) <= 1.0e-12


def test_phys06_parisi_edwards_anderson_overlap_distribution_moments_and_gauge_invariance() -> None:
    rng = np.random.default_rng(20261232)
    cpx = build_frustrated_3regular(8, rng, p_neg=0.75)
    states = _all_spin_states(8)  # (256, 8)
    beta = 1.10

    def overlap_stats(graph: SignedComplex2D) -> tuple[dict[int, float], float, np.ndarray]:
        en = _all_energies(graph, states)
        boltz = np.exp(-beta * (en - np.min(en)))
        p = boltz / np.sum(boltz)
        corr = (states * p[:, None]).T @ states  # C_{ij} = <sigma_i sigma_j>_beta
        q_mat = ((states @ states.T) / 8.0)
        w_pair = np.outer(p, p)
        dist: dict[int, float] = {}
        for k_num in range(-8, 9, 2):
            mask = np.abs(q_mat * 8.0 - float(k_num)) <= 1.0e-9
            dist[k_num] = float(np.sum(w_pair[mask]))
        q2 = float(np.sum(w_pair * (q_mat * q_mat)))
        return dist, q2, corr

    dist0, q2_0, corr0 = overlap_stats(cpx)
    assert abs(sum(dist0.values()) - 1.0) <= 1.0e-13
    q1 = sum((k / 8.0) * w for k, w in dist0.items())
    q3 = sum(((k / 8.0) ** 3) * w for k, w in dist0.items())
    assert abs(q1) <= 1.0e-14 and abs(q3) <= 1.0e-14
    # Exact replica identity: <q^2>_beta == (1 / N^2) * sum_{i,j} <sigma_i sigma_j>_beta^2
    assert abs(q2_0 - float(np.sum(corr0 * corr0)) / 64.0) <= 1.0e-13

    gauge_s = rng.choice(np.array([-1.0, 1.0], dtype=np.float64), size=8)
    dist_g, q2_g, corr_g = overlap_stats(apply_z2_gauge(cpx, gauge_s))
    assert abs(q2_g - q2_0) <= 1.0e-13
    for k in dist0:
        assert abs(dist_g[k] - dist0[k]) <= 1.0e-13
    assert float(np.max(np.abs(corr_g - np.outer(gauge_s, gauge_s) * corr0))) <= 1.0e-13


def test_phys07_metropolis_and_replica_exchange_exact_detailed_balance_and_arrhenius_gap() -> None:
    edges = ((0, 1), (1, 2), (0, 2), (2, 3), (3, 4), (4, 5), (3, 5), (0, 5), (1, 4))
    couplings = np.array([-1.0, 0.8, -0.9, 0.7, -1.1, 0.6, -0.8, 0.5, -0.7], dtype=np.float64)
    cpx = SignedComplex2D(name="Glass6", n_vertices=6, edges=edges, faces=(), couplings=couplings)
    states = _all_spin_states(6)  # 64 states
    en = _all_energies(cpx, states)

    def metropolis_matrix(beta: float) -> tuple[np.ndarray, np.ndarray, float]:
        boltz = np.exp(-beta * (en - np.min(en)))
        pi = boltz / np.sum(boltz)
        m_mat = np.zeros((64, 64), dtype=np.float64)
        for s_idx in range(64):
            stay = 0.0
            for bit in range(6):
                nbr = s_idx ^ (1 << bit)
                de = float(en[nbr] - en[s_idx])
                acc = 1.0 if de <= 0.0 else float(np.exp(-beta * de))
                p_move = acc / 6.0
                m_mat[s_idx, nbr] = p_move
                stay += p_move
            m_mat[s_idx, s_idx] = 1.0 - stay
        # Symmetrized similarity pi^{1/2} M pi^{-1/2} has real spectrum 1 = lam_1 > lam_2 >= ...
        rt = np.sqrt(pi)
        sym = (rt[:, None] * m_mat) / rt[None, :]
        eigs = np.sort(np.linalg.eigvalsh(0.5 * (sym + sym.T)))
        gap = 1.0 - float(eigs[-2])
        return m_mat, pi, gap

    m_hot, pi_hot, gap_hot = metropolis_matrix(0.45)
    m_cold, pi_cold, gap_cold = metropolis_matrix(2.40)

    for m_op, pi_v in ((m_hot, pi_hot), (m_cold, pi_cold)):
        assert float(np.max(np.abs(np.sum(m_op, axis=1) - 1.0))) <= 1.0e-14
        flux = pi_v[:, None] * m_op
        assert float(np.max(np.abs(flux - flux.T))) <= 1.0e-15
        assert float(np.sum(np.abs(m_op.T @ pi_v - pi_v))) <= 1.0e-14

    # Arrhenius barrier slowdown: low-T spectral gap shrinks sharply relative to high-T
    assert gap_cold > 0.0 and (1.0 / gap_cold) > 5.0 * (1.0 / gap_hot)

    # Exact Parallel Tempering replica-exchange detailed balance wrt product measure pi_hot x pi_cold
    b_diff = 2.40 - 0.45
    for i in range(0, 64, 5):
        for j in range(0, 64, 7):
            de_swap = float(en[j] - en[i])
            acc_ij = 1.0 if (b_diff * de_swap) >= 0.0 else float(np.exp(b_diff * de_swap))
            acc_ji = 1.0 if (-b_diff * de_swap) >= 0.0 else float(np.exp(-b_diff * de_swap))
            lhs = pi_hot[i] * pi_cold[j] * acc_ij
            rhs = pi_hot[j] * pi_cold[i] * acc_ji
            assert abs(lhs - rhs) <= 1.0e-15


def test_phys08_lee_yang_unit_circle_theorem_and_antiferromagnetic_frustration_departure() -> None:
    k4_edges = ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))
    states = _all_spin_states(4)
    up_counts = np.sum(states > 0.0, axis=1).astype(np.int64)

    def fugacity_roots(j_sign: float, beta: float = 0.9) -> np.ndarray:
        cpx = SignedComplex2D(
            name="K4_LY", n_vertices=4, edges=k4_edges,
            faces=extract_short_cycle_faces(4, k4_edges, 4),
            couplings=j_sign * np.array([1.0, 0.7, 1.2, 0.8, 1.1, 0.9], dtype=np.float64),
        )
        en = _all_energies(cpx, states)
        # P(z) = sum_{k=0}^N c_k z^k where z = exp(2 beta h); np.roots expects descending [c_N, ..., c_0]
        coeffs = np.zeros(5, dtype=np.float64)
        for k in range(5):
            coeffs[4 - k] = float(np.sum(np.exp(-beta * en[up_counts == k])))
        return np.roots(coeffs)

    # Ferromagnetic Lee-Yang (1952) Theorem: ALL roots lie strictly on the complex unit circle |z| == 1
    ferro_roots = fugacity_roots(j_sign=1.0, beta=0.95)
    assert float(np.max(np.abs(np.abs(ferro_roots) - 1.0))) <= 1.0e-10

    # Frustrated antiferromagnetic K4: roots depart strictly from the unit circle onto the negative real axis
    afm_roots = fugacity_roots(j_sign=-1.0, beta=1.10)
    assert float(np.max(np.abs(np.abs(afm_roots) - 1.0))) > 0.50
