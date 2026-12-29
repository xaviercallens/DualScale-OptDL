"""Use Case 3 (`UC3`): Real 2D Spin-Glass Certification (`SecureFinAI-Lab`) & Canonical `Gset G14` Max-Cut.

Exercises Layer 4 (`WP4a` + `WP4b`) of DualScale-OptDL on real public combinatorial optimization datasets:
  - Sub-benchmark 3A (`BCQS/16`, `10` real Hugging Face instances `N16_seed0..9.txt`, `|V|=16, |E|=28`,
    dyadic couplings `J_e in Z * 2^-7`): constructs exact rational frustrated-cycle packings in `Fraction`
    arithmetic + dyadic `RealNVP` `OutwardIv` upper bounds, verifies `10/10` certificates via `WP4b`'s
    `verify_dual_certificate` (`E_dual <= E_gs_exact <= E_best_spin <= F_var_upper`), and checks `10/10`
    adversarial corruptions fail closed (`UNVERIFIED`, `penalty_energy = 1e6`).
  - Sub-benchmark 3B (`BCQS/36`, `10` real Hugging Face instances `N36_seed0..9.txt`, `|V|=36, |E|=66`)
    and canonical Stanford `Gset G14` (`|V|=800, |E|=4,694`, best-known literature Max-Cut `= 3,064`,
    Goemans-Williamson `0.87856 * 3064 = 2691.9`): evaluates all 4 solvers (`Standard PI-GNN`,
    `Hodge-PI-GNN`, `Greedy 1+2-flip`, `Parallel Tempering SA`) side-by-side and verifies exact `Z_2`
    spin-gauge invariance across `20` random vertex gauge transforms.
"""

from __future__ import annotations

from fractions import Fraction
import hashlib
import json
from pathlib import Path
from typing import Any
import numpy as np

from experiments.wp4_frustrated_ising.certified_ising_dual import (
    DYADIC_SCALE_BITS,
    DyadicRealNVP,
    OutwardIv,
    exact_ground_state_ising,
    generate_ten_adversarial_certificates,
    verify_dual_certificate,
)
from experiments.wp4_frustrated_ising.complex2d import (
    SignedComplex2D,
    apply_z2_gauge,
    extract_short_cycle_faces,
    ising_discrete_energy,
)
from experiments.wp4_frustrated_ising.hodge_pignn import (
    HodgePIGNN,
    StandardGaugeBlindPIGNN,
    greedy_one_two_flip,
    parallel_tempering_sa,
)
from .dataset_loader import load_verified_dataset


GSET_G14_LITERATURE_BEST_CUT: int = 3064
GOEMANS_WILLIAMSON_RATIO: float = 0.878567


def parse_public_ising_or_maxcut(
    raw_text: str,
    name: str,
    max_cycle_len: int = 6,
    negate_weights_for_maxcut: bool = False,
) -> tuple[SignedComplex2D, list[Fraction]]:
    """Parse 1-indexed `N M` + `u v w` plain-text graph into `SignedComplex2D` and exact `Fraction` couplings."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    hdr = lines[0].split()
    n_v = int(hdr[0])
    n_e_decl = int(hdr[1])

    edge_map: dict[tuple[int, int], Fraction] = {}
    for ln in lines[1:]:
        parts = ln.split()
        if len(parts) < 3:
            continue
        u = int(parts[0]) - 1
        v = int(parts[1]) - 1
        if u == v:
            continue
        key = (u, v) if u < v else (v, u)
        w_frac = Fraction(parts[2])
        j_frac = -w_frac if negate_weights_for_maxcut else w_frac
        edge_map[key] = edge_map.get(key, Fraction(0, 1)) + j_frac

    if len(edge_map) != n_e_decl:
        raise ValueError(f"{name}: parsed {len(edge_map)} unique edges != declared {n_e_decl}")

    edges = tuple(sorted(edge_map.keys()))
    fracs = [edge_map[e] for e in edges]
    couplings = np.array([float(f) for f in fracs], dtype=np.float64)
    faces = extract_short_cycle_faces(n_v, edges, max_cycle_len=max_cycle_len)
    cpx = SignedComplex2D(
        name=name,
        n_vertices=n_v,
        edges=edges,
        faces=faces,
        couplings=couplings,
    )
    return cpx, fracs


def maxcut_value_from_spins(cpx: SignedComplex2D, spins: np.ndarray) -> int:
    """Direct combinatorial edge-cut verifier `sum_{(u,v) in E} [sigma_u != sigma_v]`."""
    s = np.where(np.asarray(spins, dtype=np.float64) >= 0.0, 1, -1)
    cut = 0
    for u, v in cpx.edges:
        if int(s[u]) != int(s[v]):
            cut += 1
    return cut


def _canonical_sha256(cert_no_hash: dict[str, Any]) -> str:
    blob = json.dumps(cert_no_hash, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def build_rational_certified_ising_bracket(
    cpx: SignedComplex2D,
    j_fracs: list[Fraction],
    seed: int = 20261228,
) -> dict[str, Any]:
    """Construct an exact rational frustrated-cycle packing + dyadic `RealNVP` `OutwardIv` certificate.

    Compatible verbatim with `WP4b`'s fail-closed `verify_dual_certificate(cert)` for non-unit
    rational spin-glass couplings `J_e in Q` (`BCQS/16` uses exact dyadics `k * 2^{-7}`).
    """
    e_gs_exact, gs_spins = exact_ground_state_ising(cpx)

    edge_index = {e: idx for idx, e in enumerate(cpx.edges)}
    rem: list[Fraction] = list(j_fracs)
    motifs: list[dict[str, Any]] = []

    # Candidate cycle faces with frustrated Z2 holonomy (odd number of negative couplings)
    candidate_faces: list[tuple[Fraction, int, tuple[int, ...], list[int]]] = []
    for f_idx, cyc in enumerate(cpx.faces):
        if len(cyc) > 8:
            continue
        fe = [
            edge_index[(cyc[pos], cyc[(pos + 1) % len(cyc)]) if cyc[pos] < cyc[(pos + 1) % len(cyc)] else (cyc[(pos + 1) % len(cyc)], cyc[pos])]
            for pos in range(len(cyc))
        ]
        neg_cnt = sum(1 for e_i in fe if j_fracs[e_i] < 0)
        if (neg_cnt % 2) == 1:
            min_abs = min(abs(j_fracs[e_i]) for e_i in fe)
            candidate_faces.append((min_abs, f_idx, cyc, fe))

    # Pack heaviest frustrated plaquettes first so each packed weight w_f tightens E_dual by +2 * w_f
    candidate_faces.sort(key=lambda item: (-item[0], item[1]))

    motif_counter = 0
    for _prio, _f_idx, cyc, fe in candidate_faces:
        # Pack only while all edges on the cycle retain non-zero same-sign capacity
        same_sign = all(
            (rem[e_i] > 0 and j_fracs[e_i] > 0) or (rem[e_i] < 0 and j_fracs[e_i] < 0)
            for e_i in fe
        )
        if not same_sign:
            continue
        w_p = min(abs(rem[e_i]) for e_i in fe)
        if w_p <= 0:
            continue

        v_list = sorted(set(cyc))
        v_pos = {v: i for i, v in enumerate(v_list)}
        motif_edges: list[dict[str, Any]] = []
        for e_i in fe:
            u, v = cpx.edges[e_i]
            j_sign = 1 if rem[e_i] > 0 else -1
            motif_edges.append(
                {
                    "edge_idx": e_i,
                    "u": u,
                    "v": v,
                    "j_motif": str(Fraction(j_sign, 1)),
                }
            )
            rem[e_i] -= w_p * Fraction(j_sign, 1)

        best_motif_e = Fraction(10**9, 1)
        for mask in range(1 << len(v_list)):
            ev = Fraction(0, 1)
            for me in motif_edges:
                su = 1 if ((mask >> v_pos[int(me["u"])]) & 1) else -1
                sv = 1 if ((mask >> v_pos[int(me["v"])]) & 1) else -1
                ev -= Fraction(me["j_motif"]) * Fraction(su * sv, 1)
            if ev < best_motif_e:
                best_motif_e = ev

        motifs.append(
            {
                "motif_id": motif_counter,
                "vertices": v_list,
                "weight": str(w_p),
                "e_min": str(best_motif_e),
                "edges": motif_edges,
            }
        )
        motif_counter += 1

    e_dual_frac = sum((Fraction(m["weight"]) * Fraction(m["e_min"]) for m in motifs), Fraction(0, 1))
    residuals = [str(r_e) for r_e in rem]
    for r_e in rem:
        e_dual_frac -= abs(r_e)

    # Dyadic RealNVP outward interval upper bound F_var_upper
    flow = DyadicRealNVP(dim=cpx.n_vertices, target_spin=gs_spins, seed=seed)
    rng = np.random.default_rng(seed + 700 + cpx.n_vertices)
    latents = [np.zeros(cpx.n_vertices, dtype=np.float64)] + [
        rng.normal(0.0, 0.25, size=cpx.n_vertices) for _ in range(3)
    ]

    sample_enclosures: list[dict[str, Any]] = []
    best_upper = float("inf")
    best_iv = OutwardIv(0.0, 0.0)
    for z in latents:
        m_iv, ldj_iv = flow.forward_interval(z)
        e_iv = OutwardIv.point(0.0)
        for (u, v), j_raw in zip(cpx.edges, cpx.couplings):
            e_iv = e_iv - OutwardIv.point(float(j_raw)) * (m_iv[u] * m_iv[v])
        sample_enclosures.append(
            {
                "z": z.tolist(),
                "energy_iv": [e_iv.lo, e_iv.hi],
                "ldj_iv": [ldj_iv.lo, ldj_iv.hi],
            }
        )
        if e_iv.hi < best_upper:
            best_upper = e_iv.hi
            best_iv = e_iv

    e_best_spin = ising_discrete_energy(cpx, gs_spins)
    payload: dict[str, Any] = {
        "graph_name": cpx.name,
        "n_vertices": cpx.n_vertices,
        "edges": [list(e) for e in cpx.edges],
        "couplings": [str(jf) for jf in j_fracs],
        "motifs": motifs,
        "residuals": residuals,
        "e_dual_rational": str(e_dual_frac),
        "e_dual_float": float(e_dual_frac),
        "e_gs_exact": e_gs_exact,
        "e_best_spin": e_best_spin,
        "f_var_interval": [best_iv.lo, best_iv.hi],
        "f_var_upper": best_upper,
        "dyadic_bits": DYADIC_SCALE_BITS,
        "realnvp_weights": flow.all_weight_lists(),
        "sample_enclosures": sample_enclosures,
        "lean_proof_obligation": {
            "theorem": "DualScaleOptDL.plaquette_two_sided_bracket",
            "snippet": "theorem plaquette_two_sided_bracket : eDual <= eTrue := by grind",
            "axioms": ["propext", "Quot.sound"],
        },
    }
    payload["payload_sha256"] = _canonical_sha256(payload)
    return payload


def run_uc3_ising_and_gset_benchmark(
    base_seed: int = 20261228,
    n_gauge_trials: int = 20,
    cache_dir: Path | None = None,
) -> dict[str, object]:
    """Execute full Use Case 3 (`H3-UC3-HF-Ising-And-Gset-MaxCut` & `NC4-UC3`)."""
    # 3A: All 10 real Hugging Face BCQS/16 2D spin-glass instances
    bcqs16_rows: list[dict[str, object]] = []
    first_valid_cert: dict[str, Any] | None = None

    for s_idx in range(10):
        payload = load_verified_dataset(f"hf_ising_bcqs16_seed{s_idx}", cache_dir=cache_dir)
        cpx16, fracs16 = parse_public_ising_or_maxcut(
            payload.decode_utf8(),
            name=f"HF_BCQS16_seed{s_idx}",
            max_cycle_len=6,
        )
        cert = build_rational_certified_ising_bracket(cpx16, fracs16, seed=base_seed + s_idx)
        verdict = verify_dual_certificate(cert)
        if first_valid_cert is None:
            first_valid_cert = cert

        trivial_neg_l1 = -float(sum(abs(f) for f in fracs16))
        e_dual = float(cert["e_dual_float"])
        e_gs = float(cert["e_gs_exact"])
        e_best = float(cert["e_best_spin"])
        f_up = float(cert["f_var_upper"])
        bracket_ok = bool(
            verdict["status"] == "VERIFIED"
            and float(verdict["penalty_energy"]) == 0.0
            and e_dual <= e_gs + 1e-12
            and e_gs <= e_best + 1e-12
            and e_best <= f_up + 1e-12
        )
        bcqs16_rows.append(
            {
                "instance": cpx16.name,
                "sha256": payload.actual_sha256,
                "n_vertices": cpx16.n_vertices,
                "n_edges": cpx16.n_edges,
                "n_packed_frustrated_motifs": len(cert["motifs"]),
                "trivial_neg_l1_bound": trivial_neg_l1,
                "e_dual": e_dual,
                "dual_tightening_over_l1": e_dual - trivial_neg_l1,
                "e_gs_exact": e_gs,
                "e_best_spin": e_best,
                "f_var_upper": f_up,
                "status": verdict["status"],
                "bracket_valid": bracket_ok,
            }
        )

    assert first_valid_cert is not None
    adv_certs = generate_ten_adversarial_certificates(first_valid_cert)
    adv_rejected = sum(
        1
        for _lbl, bad in adv_certs
        if verify_dual_certificate(bad)["status"] == "UNVERIFIED"
        and float(verify_dual_certificate(bad)["penalty_energy"]) == 1_000_000.0
    )

    # 3B-1: All 10 real Hugging Face BCQS/36 2D spin-glass instances across all 4 solvers
    std_gnn = StandardGaugeBlindPIGNN(d_hidden=8, weight_seed=base_seed)
    hodge_gnn = HodgePIGNN(d_hidden=8, weight_seed=base_seed)

    bcqs36_rows: list[dict[str, object]] = []
    for s_idx in range(10):
        payload = load_verified_dataset(f"hf_ising_bcqs36_seed{s_idx}", cache_dir=cache_dir)
        cpx36, _ = parse_public_ising_or_maxcut(
            payload.decode_utf8(),
            name=f"HF_BCQS36_seed{s_idx}",
            max_cycle_len=6,
        )
        r_std = std_gnn.solve(cpx36, n_iters=120, lr=0.14)
        r_hod = hodge_gnn.solve(cpx36, n_iters=120, lr=0.14)
        r_grd = greedy_one_two_flip(cpx36, np.random.default_rng(base_seed + 300 + s_idx))
        r_pt = parallel_tempering_sa(cpx36, np.random.default_rng(base_seed + 400 + s_idx))
        bcqs36_rows.append(
            {
                "instance": cpx36.name,
                "sha256": payload.actual_sha256,
                "standard_pignn_energy": r_std.discrete_energy,
                "hodge_pignn_energy": r_hod.discrete_energy,
                "greedy_1_2_flip_energy": r_grd.discrete_energy,
                "parallel_tempering_sa_energy": r_pt.discrete_energy,
            }
        )

    # Z2 gauge invariance check on BCQS/36 seed 0 across 20 random gauges
    bcqs36_0, _ = parse_public_ising_or_maxcut(
        load_verified_dataset("hf_ising_bcqs36_seed0", cache_dir=cache_dir).decode_utf8(),
        name="HF_BCQS36_seed0",
        max_cycle_len=6,
    )
    rng_g = np.random.default_rng(base_seed + 888)
    hod_36_base = hodge_gnn.solve(bcqs36_0, n_iters=120, lr=0.14).continuous_loss
    bcqs36_hod_drifts: list[float] = []
    bcqs36_std_vals: list[float] = []
    for _ in range(n_gauge_trials):
        g_vec = rng_g.choice(np.array([-1.0, 1.0], dtype=np.float64), size=bcqs36_0.n_vertices)
        g_cpx = apply_z2_gauge(bcqs36_0, g_vec)
        bcqs36_hod_drifts.append(abs(hodge_gnn.solve(g_cpx, n_iters=120, lr=0.14).continuous_loss - hod_36_base))
        bcqs36_std_vals.append(std_gnn.solve(g_cpx, n_iters=120, lr=0.14).discrete_energy)

    # 3B-2: Canonical Stanford Gset G14 Max-Cut (|V|=800, |E|=4,694, best-known literature cut = 3,064)
    g14_payload = load_verified_dataset("stanford_gset_g14", cache_dir=cache_dir)
    g14_cpx, _ = parse_public_ising_or_maxcut(
        g14_payload.decode_utf8(),
        name="Stanford_Gset_G14",
        max_cycle_len=5,
        negate_weights_for_maxcut=True,
    )
    # Matched neural learning rate lr=0.08 appropriate for G14 mean degree 11.74 on BOTH GNNs
    g14_std = std_gnn.solve(g14_cpx, n_iters=120, lr=0.08)
    g14_hod = hodge_gnn.solve(g14_cpx, n_iters=120, lr=0.08)
    g14_grd = greedy_one_two_flip(g14_cpx, np.random.default_rng(base_seed + 1400), n_restarts=3, max_passes=25)
    g14_pt = parallel_tempering_sa(g14_cpx, np.random.default_rng(base_seed + 1500), n_replicas=4, n_sweeps=30)

    cut_std = maxcut_value_from_spins(g14_cpx, g14_std.spins)
    cut_hod = maxcut_value_from_spins(g14_cpx, g14_hod.spins)
    cut_grd = maxcut_value_from_spins(g14_cpx, g14_grd.spins)
    cut_pt = maxcut_value_from_spins(g14_cpx, g14_pt.spins)

    # Cross-check exact algebraic identity Cut(s) == (|E| - E_Ising(s; J=-1)) / 2
    assert abs(cut_hod - 0.5 * (g14_cpx.n_edges - g14_hod.discrete_energy)) <= 1e-9

    # Z2 spin-gauge invariance audit on 800-vertex Gset G14 (Mattis gauge-disguised Max-Cut) across 20 gauges
    g14_hod_drifts: list[float] = []
    g14_std_energies: list[float] = []
    for _ in range(n_gauge_trials):
        g_vec = rng_g.choice(np.array([-1.0, 1.0], dtype=np.float64), size=g14_cpx.n_vertices)
        g14_gauged = apply_z2_gauge(g14_cpx, g_vec)
        r_hg = hodge_gnn.solve(g14_gauged, n_iters=120, lr=0.08)
        r_sg = std_gnn.solve(g14_gauged, n_iters=120, lr=0.08)
        g14_hod_drifts.append(abs(r_hg.continuous_loss - g14_hod.continuous_loss))
        g14_std_energies.append(r_sg.discrete_energy)

    bcqs16_verified = sum(1 for r in bcqs16_rows if bool(r["bracket_valid"]))
    mean_bcqs36_std = float(np.mean([float(r["standard_pignn_energy"]) for r in bcqs36_rows]))
    mean_bcqs36_hod = float(np.mean([float(r["hodge_pignn_energy"]) for r in bcqs36_rows]))
    mean_bcqs36_grd = float(np.mean([float(r["greedy_1_2_flip_energy"]) for r in bcqs36_rows]))
    mean_bcqs36_pt = float(np.mean([float(r["parallel_tempering_sa_energy"]) for r in bcqs36_rows]))

    max_g14_hod_drift = float(max(g14_hod_drifts))
    g14_std_gauge_spread = float(max(g14_std_energies) - min(g14_std_energies))
    bcqs36_std_gauge_spread = float(max(bcqs36_std_vals) - min(bcqs36_std_vals))

    h3_pass = bool(
        bcqs16_verified == 10
        and adv_rejected == 10
        and mean_bcqs36_hod < mean_bcqs36_std
        and max_g14_hod_drift <= 1.0e-12
        and cut_hod > cut_std
        and cut_hod >= 2758
    )

    return {
        "use_case": "UC3_HF_BCQS_SpinGlass_And_Stanford_Gset_G14",
        "bcqs16_certification": {
            "verified_count": f"{bcqs16_verified}/10",
            "nc4_adversarial_rejected": f"{adv_rejected}/10",
            "mean_dual_tightening_over_neg_l1": float(
                np.mean([float(r["dual_tightening_over_l1"]) for r in bcqs16_rows])
            ),
            "instances": bcqs16_rows,
        },
        "bcqs36_benchmark": {
            "n_instances": 10,
            "mean_energy_standard_pignn": mean_bcqs36_std,
            "mean_energy_hodge_pignn": mean_bcqs36_hod,
            "mean_energy_greedy_1_2_flip": mean_bcqs36_grd,
            "mean_energy_parallel_tempering_sa": mean_bcqs36_pt,
            "max_z2_gauge_drift_hodge_pignn": float(max(bcqs36_hod_drifts)),
            "z2_gauge_energy_spread_standard_pignn": bcqs36_std_gauge_spread,
            "instances": bcqs36_rows,
        },
        "stanford_gset_g14": {
            "sha256": g14_payload.actual_sha256,
            "n_vertices": g14_cpx.n_vertices,
            "n_edges": g14_cpx.n_edges,
            "n_short_cycle_faces": g14_cpx.n_faces,
            "literature_best_known_cut": GSET_G14_LITERATURE_BEST_CUT,
            "goemans_williamson_878_floor": round(GOEMANS_WILLIAMSON_RATIO * GSET_G14_LITERATURE_BEST_CUT, 2),
            "matched_gnn_param_count": g14_hod.param_count,
            "solvers": {
                "Standard_PIGNN": {
                    "cut": cut_std,
                    "ratio_vs_3064": cut_std / float(GSET_G14_LITERATURE_BEST_CUT),
                    "ising_energy": g14_std.discrete_energy,
                    "elapsed_ms": g14_std.elapsed_ms,
                },
                "Hodge_PIGNN": {
                    "cut": cut_hod,
                    "ratio_vs_3064": cut_hod / float(GSET_G14_LITERATURE_BEST_CUT),
                    "ising_energy": g14_hod.discrete_energy,
                    "elapsed_ms": g14_hod.elapsed_ms,
                },
                "Greedy_1_2_Flip": {
                    "cut": cut_grd,
                    "ratio_vs_3064": cut_grd / float(GSET_G14_LITERATURE_BEST_CUT),
                    "ising_energy": g14_grd.discrete_energy,
                    "elapsed_ms": g14_grd.elapsed_ms,
                },
                "ParallelTempering_SA": {
                    "cut": cut_pt,
                    "ratio_vs_3064": cut_pt / float(GSET_G14_LITERATURE_BEST_CUT),
                    "ising_energy": g14_pt.discrete_energy,
                    "elapsed_ms": g14_pt.elapsed_ms,
                },
            },
            "z2_gauge_audit_20_trials": {
                "max_continuous_loss_drift_hodge_pignn": max_g14_hod_drift,
                "discrete_energy_spread_standard_pignn": g14_std_gauge_spread,
            },
        },
        "summary": {
            "bcqs16_verified_10_of_10": bcqs16_verified == 10,
            "nc4_adversarial_rejected_10_of_10": adv_rejected == 10,
            "bcqs36_mean_hodge_vs_standard": (mean_bcqs36_hod, mean_bcqs36_std),
            "g14_cut_hodge_vs_standard": (cut_hod, cut_std),
            "g14_ratio_hodge_vs_3064": cut_hod / float(GSET_G14_LITERATURE_BEST_CUT),
            "g14_max_z2_gauge_drift_hodge": max_g14_hod_drift,
            "h3_uc3_pass": h3_pass,
        },
    }
