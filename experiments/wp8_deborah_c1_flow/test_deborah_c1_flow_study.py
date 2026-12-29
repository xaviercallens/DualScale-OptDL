"""Pre-registered test suite for WP8 W2 Jump-Geodesic & c1_checker Probability-Flow ODE (`DSDL-WP8-DEBORAH-C1FLOW-01`)."""

from __future__ import annotations
import copy, sys
from pathlib import Path
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp8_deborah_c1_flow.deborah_c1_flow_study import (
    PolynomialFlow2D, produce_c1_liouville_steps, run_wp8_campaign, verify_c1_liouville_flow,
)


def test_wp8_h1_h2_h3_nc1_nc3_nc4_campaign_and_deterministic_receipt() -> None:
    s1, s2 = run_wp8_campaign(), run_wp8_campaign()
    assert s1["deterministic_sha256"] == s2["deterministic_sha256"]
    reg = s1["regimes"]
    # H1(a): slow low-Deborah (De_0 = 0.3125) Sivak-Crooks beats both Linear and Fisher-Rao
    assert reg["slow_de031"]["ratio_sc_over_lin"] <= 0.35 and reg["slow_de031"]["ratio_sc_over_fr"] <= 0.90
    # H1(b)-(c): LL-08 fast-quench point (De_0 = 2.0833) W2 Schmiedl-Seifert rescue & unbiased Jarzynski
    assert reg["de2_ll08"]["ratio_ss_over_lin"] <= 0.58 and reg["de2_ll08"]["ratio_ss_over_fr"] <= 0.75
    assert s1["p_fail_fr_de2"] >= 0.75 and s1["p_fail_ss_de2"] <= 0.35
    assert (s1["p_fail_fr_de2"] - s1["p_fail_ss_de2"]) >= 0.40
    assert s1["max_jarzynski_bias_de2"] <= 0.08
    # H2: continuous Sivak-Crooks inversion at De_0 = 10.0 and ballistic sudden-switch boundary at De_0 = 62.5
    assert reg["fast_de10"]["ratio_sc_over_lin"] >= 1.25 and reg["fast_de10"]["ratio_ss_over_lin"] <= 0.85
    assert reg["ballistic_de62"]["ratio_ss_over_lin"] >= 0.88
    # H3: Voie A 2D frustrated double-well c1_checker OutwardIv enclosure
    assert s1["h3_certified_trajectories"] == 36 and s1["h3_reference_violations"] == 0
    assert s1["h3_f_var_interval"][1] >= s1["h3_f_exact_quadrature"]
    assert (s1["h3_f_var_interval"][1] - s1["h3_f_exact_quadrature"]) <= 2.50
    # NC1, NC3, NC4
    assert s1["nc1_certified"] == 25 and s1["nc1_violations"] == 0 and s1["nc1_max_ell_width"] <= 0.02
    assert s1["nc3_max_abs_work"] == 0.0 and s1["nc3_max_abs_jarzynski_df"] == 0.0
    assert s1["nc4_max_moment_ode_diff"] <= 0.14


def test_wp8_nc2_six_c1checker_and_liouville_mutants_rejected_fail_closed() -> None:
    flow = PolynomialFlow2D("double_well", t_end=0.60, gamma=0.35)
    base = produce_c1_liouville_steps(flow, np.array([0.85, -0.65]), n_steps=24)
    assert verify_c1_liouville_flow(flow, base)["certified"] is True

    m1, m2, m3, m4, m5, m6 = [copy.deepcopy(base) for _ in range(6)]
    m1["steps"][5]["d_hi"] *= 0.15            # M1: truncated Taylor defect (caught by C2b/C2c)
    m2["steps"][8]["c0"][0] += 1e-4           # M2: step chaining continuity gap (caught by C6)
    m3["steps"][4]["rho"] *= 0.20             # M3: shrunk tube box radius (caught by C4)
    m4["steps"][2]["nu_hi"] -= 1.50           # M4: optimistic smaller-eigenvalue nu (caught by C3b Rayleigh gate)
    m5["steps"][6]["eps_end"] *= 0.50         # M5: underestimated Gronwall terminal radius (caught by C5)
    m6["steps"][18]["delta_ell"] = [0.0, 0.0] # M6: omitted Liouville Jacobian divergence trace
    for mut in (m1, m2, m3, m4, m5, m6):
        res = verify_c1_liouville_flow(flow, mut)
        assert res["certified"] is False and res["penalty_energy"] == 1_000_000.0
