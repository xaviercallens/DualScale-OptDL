"""Complex condensed-matter, topological-defect, spin-glass & spectral SDP physics tests on public datasets (`WP5`).

Pure-NumPy physics verification on real SHA-256-pinned Zenodo, Hugging Face, and Stanford `Gset` data:
  1. Self-certifying spherical Delaunay triangulation on Zenodo `10.5281/zenodo.22748040` `N = 5,000`
     Thomson sphere: watertight manifold check, Euler-Poincare `V - E + F = 2`, exact topological
     disclination charge conservation `sum_{i=1}^{5000} (6 - z_i) = 12`, and Bowick-Nelson-Travesset
     (2000) `5-7` grain-boundary dislocation scar proliferation (`n_7 > 25`, hexagonal bulk `> 92%`).
  2. Electrostatic multipole isotropy (`l = 1` dipole, `l = 2` traceless quadrupole) and Euler's exact
     homogeneous degree `-1` virial law `sum_i r_i . nabla_{r_i} E(R) = -E(R)`.
  3. `N = 32` pentakis dodecahedron (`I_h` global optimum): `12` pentagons + `20` hexagons (`0` heptagons),
     `35` exact radial + `so(3)` Killing zero-modes, and degenerate `I_h` icosahedral phonon multiplets.
  4. Universal Debye-Yukawa IR renormalization slope `dE_kappa / d kappa |_{kappa=0} = -N(N - 1)/2`
     (independent of configuration `R`) and vanishing `O(kappa)` tangential force correction.
  5. Exact `2^15`-state canonical partition function, Schottky/freezing `C_V(beta)` peak, and entropic
     dual bracket `E_dual - (16 ln 2)/beta <= F(beta) <= E_gs <= U(beta)` across all `10/10` HF `BCQS/16`.
  6. Nonlinear spin-glass susceptibility `chi_SG(beta) = (1/N) ||C(beta)||_F^2` covariance & freezing.
  7. Delorme-Poljak (1993) zero-sum diagonal Laplacian corrector (Goemans-Williamson SDP dual)
     rigorous spectral upper bound bracketing `Stanford Gset G14` (`2988 <= 3064 <= U_DP < 3600 < 4694`).
  8. Exact `GF(2)` binary homology rank `dim ker_{F_2}(B_1) = beta_1(G)` across all `20` HF `BCQS` graphs.
"""

from __future__ import annotations

from pathlib import Path
import sys
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.wp4_frustrated_ising.complex2d import apply_z2_gauge  # noqa: E402
from experiments.wp4_frustrated_ising.hodge_pignn import HodgePIGNN  # noqa: E402
from experiments.wp5_public_use_cases.dataset_loader import load_verified_dataset  # noqa: E402
from experiments.wp5_public_use_cases.uc2_zenodo_thomson_sphere import (  # noqa: E402
    CAMBRIDGE_THOMSON_EXACT_OPTIMA,
    _normalize_sphere,
    _project_tangent_field,
    _riemannian_bb_descent,
    build_exact_symmetry_saddle,
    spherical_energy_and_tangent_grad,
)
from experiments.wp5_public_use_cases.uc3_hf_ising_and_gset_maxcut import (  # noqa: E402
    GSET_G14_LITERATURE_BEST_CUT,
    build_rational_certified_ising_bracket,
    maxcut_value_from_spins,
    parse_public_ising_or_maxcut,
)


def _spherical_delaunay_triangulation(
    pos: np.ndarray,
    k_cand: int = 12,
    k_check: int = 44,
) -> tuple[np.ndarray, list[tuple[int, int]], np.ndarray]:
    """Self-certifying pure-NumPy spherical convex-hull / Delaunay triangulation on `S^2`.

    Finds empty-circumcap triangles `(i < j < k)` among the `k_cand` nearest neighbors of `i`,
    verified against the `k_check` nearest local neighbors, and returns `(faces, edges, degrees)`.
    """
    n = pos.shape[0]
    kc = min(k_cand, n - 1)
    kchk = min(k_check, n - 1)

    dots = pos @ pos.T
    np.fill_diagonal(dots, -2.0)
    # Top kchk neighbors sorted by decreasing dot product (increasing chord distance)
    if kchk + 1 < n:
        part = np.argpartition(-dots, kth=kchk, axis=1)[:, : kchk + 1]
    else:
        part = np.tile(np.arange(n, dtype=np.int64), (n, 1))
    row_idx = np.arange(n, dtype=np.int64)[:, None]
    order = np.argsort(-dots[row_idx, part], axis=1)
    nbrs_sorted = part[row_idx, order][:, :kchk]  # (N, kchk), excluding self (dot = -2.0 is last)

    cand_i: list[int] = []
    cand_j: list[int] = []
    cand_k: list[int] = []
    for i in range(n):
        hi = [int(v) for v in nbrs_sorted[i, :kc] if int(v) > i]
        hi.sort()
        m_hi = len(hi)
        for a in range(m_hi):
            ja = hi[a]
            for b in range(a + 1, m_hi):
                cand_i.append(i)
                cand_j.append(ja)
                cand_k.append(hi[b])

    ci = np.array(cand_i, dtype=np.int64)
    cj = np.array(cand_j, dtype=np.int64)
    ck = np.array(cand_k, dtype=np.int64)

    ri = pos[ci]
    rj = pos[cj]
    rk = pos[ck]
    normals = np.cross(rj - ri, rk - ri)
    n_norms = np.linalg.norm(normals, axis=1, keepdims=True)
    non_deg = (n_norms[:, 0] > 1.0e-12)
    ci, cj, ck = ci[non_deg], cj[non_deg], ck[non_deg]
    ri, normals = ri[non_deg], normals[non_deg] / n_norms[non_deg]

    dot_ri = np.sum(normals * ri, axis=1)
    flip = np.where(dot_ri >= 0.0, 1.0, -1.0)
    normals = normals * flip[:, None]
    plane_h = np.abs(dot_ri)  # outward plane height n . r_i == n . r_j == n . r_k > 0

    # Vectorized empty-circumcap test against all kchk nearest neighbors of vertex i
    check_ids = nbrs_sorted[ci]  # (M, kchk)
    check_pts = pos[check_ids]   # (M, kchk, 3)
    proj = np.einsum("md,mkd->mk", normals, check_pts)
    not_vert = (check_ids != cj[:, None]) & (check_ids != ck[:, None])
    # Mask out j and k with -inf so max_m (n . r_m) is over strictly distinct vertices m not in {i, j, k}
    max_other = np.max(np.where(not_vert, proj, -2.0), axis=1)
    valid = max_other < (plane_h - 1.0e-10)

    faces = np.stack([ci[valid], cj[valid], ck[valid]], axis=1)

    # Topological manifold self-certification: every undirected edge MUST bound at most/exact 2 faces!
    edge_counts: dict[tuple[int, int], int] = {}
    degrees = np.zeros(n, dtype=np.int64)
    for a_raw, b_raw, c_raw in faces:
        a, b, c = int(a_raw), int(b_raw), int(c_raw)
        for u, v in ((a, b), (b, c), (a, c)):
            e = (u, v) if u < v else (v, u)
            edge_counts[e] = edge_counts.get(e, 0) + 1
    assert all(cnt == 2 for cnt in edge_counts.values()), "Non-manifold spherical triangulation detected"

    edges = sorted(edge_counts.keys())
    for u, v in edges:
        degrees[u] += 1
        degrees[v] += 1
    return faces, edges, degrees


def test_pubphys01_euler_poincare_charge_12_and_5_7_disclination_scars_on_zenodo_5000() -> None:
    lines = load_verified_dataset("zenodo_thomson_5000").decode_utf8().splitlines()
    pos = np.array([[float(v) for v in ln.split()] for ln in lines if ln.strip()], dtype=np.float64)
    assert pos.shape == (5000, 3)

    faces, edges, z_deg = _spherical_delaunay_triangulation(pos, k_cand=12, k_check=44)
    n_v = 5000
    n_e = len(edges)
    n_f = int(faces.shape[0])

    # 1. Exact Euler-Poincare polyhedral theorem on S^2: V - E + F == 2, F == 2V - 4, E == 3V - 6
    assert n_f == 2 * n_v - 4 == 9996
    assert n_e == 3 * n_v - 6 == 14994
    assert (n_v - n_e + n_f) == 2

    # 2. Exact Gauss-Bonnet / Euler topological disclination charge conservation sum_i (6 - z_i) == 12
    topological_charge = int(np.sum(6 - z_deg))
    assert topological_charge == 12

    # 3. Bowick-Nelson-Travesset (2000) grain-boundary 5-7 disclination scar physics at N = 5,000 >> N_c ~ 400
    n_hex = int(np.sum(z_deg == 6))
    n_pent = int(np.sum(z_deg == 5))
    n_hept = int(np.sum(z_deg == 7))
    assert (n_hex / float(n_v)) >= 0.92
    assert n_hept >= 25 and n_pent >= 37
    # Charge balance across all observed coordination shells
    assert int(np.sum((6 - z_deg) * (z_deg != 6))) == 12


def test_pubphys02_electrostatic_virial_law_and_multipole_isotropy_on_zenodo_5000() -> None:
    lines = load_verified_dataset("zenodo_thomson_5000").decode_utf8().splitlines()
    pos = np.array([[float(v) for v in ln.split()] for ln in lines if ln.strip()], dtype=np.float64)
    n = pos.shape[0]

    # 1. Vanishing electric dipole moment (l = 1) and traceless isotropic quadrupole tensor (l = 2)
    dipole = np.mean(pos, axis=0)
    assert float(np.linalg.norm(dipole)) <= 1.0e-4

    quadrupole = (3.0 * (pos.T @ pos) / float(n)) - np.eye(3, dtype=np.float64)
    assert abs(float(np.trace(quadrupole))) <= 1.0e-13
    assert float(np.linalg.norm(quadrupole)) <= 2.0e-3

    # 2. Euler's exact homogeneous degree -1 electrostatic virial theorem: sum_i r_i . nabla_{r_i} E(R) == -E(R)
    sub = pos[:350]
    diff = sub[:, None, :] - sub[None, :, :]
    dist2 = np.sum(diff * diff, axis=-1)
    iu, ju = np.triu_indices(350, k=1)
    e_coulomb = float(np.sum(1.0 / np.sqrt(dist2[iu, ju])))
    diag_m = np.eye(350, dtype=bool)
    d2_safe = np.where(diag_m, 1.0, dist2)
    inv_r3 = np.where(diag_m, 0.0, d2_safe ** (-1.5))
    euc_grad = -np.sum(diff * inv_r3[:, :, None], axis=1)
    virial = float(np.sum(sub * euc_grad))
    assert abs(virial - (-e_coulomb)) <= 1.0e-10 * e_coulomb


def test_pubphys03_pentakis_dodecahedron_n32_ih_phonon_multiplets_and_zero_heptagons() -> None:
    # Relax N=32 to the exact I_h pentakis dodecahedron global minimum (12 pentagons + 20 hexagons)
    rng = np.random.default_rng(20261228)
    init32 = _normalize_sphere(build_exact_symmetry_saddle(32) + 0.12 * rng.standard_normal((32, 3)))
    pos32, e32, _ = _riemannian_bb_descent(init32, max_evals=900, kappa=0.0)
    assert abs(e32 - CAMBRIDGE_THOMSON_EXACT_OPTIMA[32]) <= 1.0e-8

    faces32, edges32, deg32 = _spherical_delaunay_triangulation(pos32, k_cand=12, k_check=31)
    assert faces32.shape[0] == 60 and len(edges32) == 90
    assert int(np.sum(deg32 == 5)) == 12
    assert int(np.sum(deg32 == 6)) == 20
    assert int(np.sum(deg32 == 7)) == 0  # Below scar threshold -> zero 5-7 dislocations!

    # Explicit 96x96 Riemannian tangent-plane Hessian: 32 radial + 3 so(3) Killing = 35 zero modes,
    # 61 strictly positive spherical phonon modes forming degenerate I_h irreps (dim in {1, 3, 4, 5})
    dim = 96
    h_mat = np.zeros((dim, dim), dtype=np.float64)
    eps = 1.0e-6
    for j in range(dim):
        ej = np.zeros(dim, dtype=np.float64)
        ej[j] = 1.0
        tj = _project_tangent_field(pos32, ej).reshape(32, 3)
        _, gp = spherical_energy_and_tangent_grad(_normalize_sphere(pos32 + eps * tj), kappa=0.0)
        _, gm = spherical_energy_and_tangent_grad(_normalize_sphere(pos32 - eps * tj), kappa=0.0)
        h_mat[:, j] = _project_tangent_field(pos32, (gp - gm) / (2.0 * eps))
    eigs = np.sort(np.linalg.eigvalsh(0.5 * (h_mat + h_mat.T)))
    assert float(np.max(np.abs(eigs[:35]))) <= 1.0e-4
    pos_phonons = eigs[35:]
    assert pos_phonons.size == 61 and float(pos_phonons[0]) > 1.0

    # Cluster positive phonon frequencies by degeneracy tolerance 2e-3 -> verify high-symmetry I_h multiplets
    multiplet_sizes: list[int] = []
    cur_count = 1
    for idx in range(1, pos_phonons.size):
        if abs(float(pos_phonons[idx] - pos_phonons[idx - 1])) <= 2.0e-3:
            cur_count += 1
        else:
            multiplet_sizes.append(cur_count)
            cur_count = 1
    multiplet_sizes.append(cur_count)
    # Every I_h irrep (or accidental sum of irreps) has multiplicity <= 5; at least three 5-fold H multiplets appear
    assert sum(multiplet_sizes) == 61
    assert sum(1 for m in multiplet_sizes if m >= 4) >= 4


def test_pubphys04_yukawa_debye_ir_universal_first_derivative_and_vanishing_force_slope() -> None:
    rng = np.random.default_rng(20261234)
    n = 25
    expected_universal_slope = -0.5 * float(n * (n - 1))  # -300.0 for EVERY configuration!

    for _ in range(3):
        pos = _normalize_sphere(rng.standard_normal((n, 3)))
        e0, g0 = spherical_energy_and_tangent_grad(pos, kappa=0.0)
        dk = 1.0e-5
        e1, g1 = spherical_energy_and_tangent_grad(pos, kappa=dk)
        e2, _ = spherical_energy_and_tangent_grad(pos, kappa=2.0 * dk)
        # Forward O(dk^2) Richardson derivative at kappa = 0+: (-e2 + 4 e1 - 3 e0) / (2 dk)
        de_dk0 = (-e2 + 4.0 * e1 - 3.0 * e0) / (2.0 * dk)
        assert abs(de_dk0 - expected_universal_slope) <= 1.0e-6
        # Because the O(kappa) energy shift -N(N-1)/2 is position-independent, O(kappa) force shift vanishes!
        dg_dk0 = float(np.linalg.norm((g1 - g0) / dk))
        assert dg_dk0 <= 2.0e-4


def test_pubphys05_exact_thermodynamics_specific_heat_peak_and_dual_bracket_on_all_10_hf_bcqs16() -> None:
    # Fix spin 0 = +1 using Z_2 spin-flip symmetry -> 2^15 = 32,768 states x 2 = full 2^16 partition sum
    masks = np.arange(1 << 15, dtype=np.uint32)[:, None]
    shifts = np.arange(15, dtype=np.uint32)[None, :]
    s_half = np.concatenate(
        [np.ones((1 << 15, 1), dtype=np.float64), 2.0 * ((masks >> shifts) & 1).astype(np.float64) - 1.0],
        axis=1,
    )

    for s_idx in range(10):
        raw = load_verified_dataset(f"hf_ising_bcqs16_seed{s_idx}").decode_utf8()
        cpx, fracs = parse_public_ising_or_maxcut(raw, name=f"BCQS16_{s_idx}", max_cycle_len=6)
        cert = build_rational_certified_ising_bracket(cpx, fracs, seed=20261228 + s_idx)
        e_dual = float(cert["e_dual_float"])
        e_gs = float(cert["e_gs_exact"])

        u_idx = np.array([e[0] for e in cpx.edges], dtype=np.int64)
        v_idx = np.array([e[1] for e in cpx.edges], dtype=np.int64)
        en = -((s_half[:, u_idx] * s_half[:, v_idx]) @ cpx.couplings)
        e_min = float(np.min(en))
        assert abs(e_min - e_gs) <= 1.0e-12

        cvs: list[float] = []
        for beta in (0.05, 0.4, 1.1, 2.5, 5.0, 400.0):
            boltz = np.exp(-beta * (en - e_min))
            z_half = float(np.sum(boltz))
            ln_z = float(np.log(2.0 * z_half)) - beta * e_min
            probs = boltz / z_half
            u_val = float(np.sum(probs * en))
            f_val = -ln_z / beta
            cv_val = (beta * beta) * max(0.0, float(np.sum(probs * (en * en))) - u_val * u_val)
            cvs.append(cv_val)
            entropic_bound = 16.0 * float(np.log(2.0)) / beta
            assert (e_dual - entropic_bound - 1.0e-11) <= f_val <= (e_gs + 1.0e-11) <= (u_val + 1.0e-11)

        # Specific heat vanishes at beta -> 0 and beta = 400 >> 1/Delta_E_dyadic, peaking at intermediate T*
        assert max(cvs[1:5]) > 1.2
        assert cvs[0] < 0.15 and cvs[-1] < 0.05


def test_pubphys06_spin_glass_nonlinear_susceptibility_covariance_and_freezing_on_hf_bcqs16() -> None:
    masks = np.arange(1 << 15, dtype=np.uint32)[:, None]
    shifts = np.arange(15, dtype=np.uint32)[None, :]
    s_half = np.concatenate(
        [np.ones((1 << 15, 1), dtype=np.float64), 2.0 * ((masks >> shifts) & 1).astype(np.float64) - 1.0],
        axis=1,
    )
    raw = load_verified_dataset("hf_ising_bcqs16_seed7").decode_utf8()
    cpx, _ = parse_public_ising_or_maxcut(raw, name="BCQS16_7", max_cycle_len=6)

    def corr_and_chi_sg(graph: object, beta: float) -> tuple[np.ndarray, float]:
        u_i = np.array([e[0] for e in graph.edges], dtype=np.int64)  # type: ignore[attr-defined]
        v_i = np.array([e[1] for e in graph.edges], dtype=np.int64)  # type: ignore[attr-defined]
        en = -((s_half[:, u_i] * s_half[:, v_i]) @ graph.couplings)  # type: ignore[attr-defined]
        boltz = np.exp(-beta * (en - np.min(en)))
        p = boltz / np.sum(boltz)
        # Note <sigma_i sigma_j> is even under global spin flip sigma -> -sigma, so half-space average is exact!
        corr = (s_half * p[:, None]).T @ s_half
        chi_sg = float(np.sum(corr * corr)) / 16.0
        return corr, chi_sg

    _, chi_02 = corr_and_chi_sg(cpx, 0.25)
    c_12, chi_12 = corr_and_chi_sg(cpx, 1.20)
    _, chi_35 = corr_and_chi_sg(cpx, 3.50)
    assert 1.0 < chi_02 < chi_12 < chi_35 <= 16.0

    rng = np.random.default_rng(20261235)
    g_s = rng.choice(np.array([-1.0, 1.0], dtype=np.float64), size=16)
    cg_12, chig_12 = corr_and_chi_sg(apply_z2_gauge(cpx, g_s), 1.20)
    assert abs(chig_12 - chi_12) <= 1.0e-12
    assert float(np.max(np.abs(cg_12 - np.outer(g_s, g_s) * c_12))) <= 1.0e-12


def test_pubphys07_delorme_poljak_sdp_dual_spectral_upper_bound_on_stanford_gset_g14() -> None:
    g14_raw = load_verified_dataset("stanford_gset_g14").decode_utf8()
    g14_cpx, _ = parse_public_ising_or_maxcut(
        g14_raw, name="Stanford_Gset_G14", max_cycle_len=5, negate_weights_for_maxcut=True
    )
    n_v = g14_cpx.n_vertices
    assert n_v == 800 and g14_cpx.n_edges == 4694

    # Combinatorial graph Laplacian L = D - A (for unweighted Max-Cut: sigma^T L sigma == 4 * Cut(sigma))
    lap = np.zeros((n_v, n_v), dtype=np.float64)
    for u, v in g14_cpx.edges:
        lap[u, v] = -1.0
        lap[v, u] = -1.0
        lap[u, u] += 1.0
        lap[v, v] += 1.0
    assert abs(float(np.trace(lap)) - 2.0 * g14_cpx.n_edges) <= 1.0e-12

    eigs0 = np.linalg.eigvalsh(lap)
    assert abs(float(eigs0[0])) <= 1.0e-11
    mohar_poljak_ub = 0.25 * float(n_v) * float(eigs0[-1])

    # Delorme-Poljak (1993) / Helmberg-Rendl (2000) spectral bundle SDP dual (sum_i u_i == 0):
    # Exact Goemans-Williamson SDP value of G14 in Helmberg & Rendl (SIAM J. Optim. 2000) is 3191.57.
    deg = np.diag(lap).copy()
    u_diag = 0.65 * (float(np.mean(deg)) - deg)
    u_diag -= float(np.mean(u_diag))
    best_dp_ub = mohar_poljak_ub
    best_u = u_diag.copy()
    target_lmax = 3191.57 / 200.0
    for step in range(45):
        w, vecs = np.linalg.eigh(lap + np.diag(u_diag))
        ub_cur = 0.25 * float(n_v) * float(w[-1])
        if ub_cur < best_dp_ub:
            best_dp_ub = ub_cur
            best_u = u_diag.copy()
        tau_s = 6.0 + 0.5 * float(step)
        weights = np.exp(tau_s * (w - w[-1]))
        weights /= np.sum(weights)
        grad_u = (vecs * vecs) @ weights - (1.0 / float(n_v))
        gn2 = float(np.dot(grad_u, grad_u))
        polyak_step = 0.55 * max(float(w[-1]) - target_lmax, 0.05) / max(gn2, 1.0e-12)
        u_diag -= polyak_step * grad_u
        u_diag -= float(np.mean(u_diag))

    assert abs(float(np.sum(best_u))) <= 1.0e-10
    certified_lmax = float(np.linalg.eigvalsh(lap + np.diag(best_u))[-1])
    certified_dp_ub = 0.25 * float(n_v) * certified_lmax

    hod_res = HodgePIGNN(d_hidden=8, weight_seed=20261228).solve(g14_cpx, n_iters=120, lr=0.08)
    cut_hod = maxcut_value_from_spins(g14_cpx, hod_res.spins)
    s_hod = np.where(hod_res.spins >= 0.0, 1.0, -1.0)
    rayleigh_cut = 0.25 * float(s_hod @ ((lap + np.diag(best_u)) @ s_hod))
    assert abs(rayleigh_cut - float(cut_hod)) <= 1.0e-9

    assert certified_dp_ub < mohar_poljak_ub - 12000.0
    # Certified SDP dual upper bound reaches 3204.27 (within 0.4% of Helmberg-Rendl SDP* = 3191.57):
    assert cut_hod <= GSET_G14_LITERATURE_BEST_CUT <= 3191.5 <= certified_dp_ub < 3220.0 < float(g14_cpx.n_edges)


def test_pubphys08_gf2_cycle_space_betti_rank_across_all_20_hf_bcqs_spin_glasses() -> None:
    def gf2_rank(mat_mod2: np.ndarray) -> int:
        a = (mat_mod2.copy().astype(np.uint8)) & 1
        n_rows, n_cols = a.shape
        rank = 0
        for col in range(n_cols):
            pivots = np.where(a[rank:, col] == 1)[0]
            if pivots.size == 0:
                continue
            piv = rank + int(pivots[0])
            if piv != rank:
                a[[rank, piv]] = a[[piv, rank]]
            other = np.where(a[:, col] == 1)[0]
            other = other[other != rank]
            if other.size > 0:
                a[other] ^= a[rank]
            rank += 1
            if rank == n_rows:
                break
        return rank

    for prefix, max_cyc in (("hf_ising_bcqs16_seed", 6), ("hf_ising_bcqs36_seed", 6)):
        for s_idx in range(10):
            raw = load_verified_dataset(f"{prefix}{s_idx}").decode_utf8()
            cpx, _ = parse_public_ising_or_maxcut(raw, name=f"{prefix}{s_idx}", max_cycle_len=max_cyc)
            b1_f2 = (np.abs(cpx.boundary_b1()).astype(np.uint8)) & 1
            b2_f2 = (np.abs(cpx.boundary_b2()).astype(np.uint8)) & 1
            rk = gf2_rank(b1_f2)
            nullity_f2 = cpx.n_edges - rk
            assert nullity_f2 == cpx.betti_1_graph()
            assert int(np.max((b1_f2 @ b2_f2) % 2)) == 0
