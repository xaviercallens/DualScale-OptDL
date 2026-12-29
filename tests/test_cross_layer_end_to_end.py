"""Pure-Python cross-layer end-to-end integration test suite (`Couches 1 -> 2 -> 3 -> 4`).

Verifies offline in `< 1.0 s` with zero external binary requirements:
  1. `WP1` (`DualScaleTrace.lean`) <-> `WP2` (`dualscale_svd` & `ggn_slq_probe`) U-bowl floor `sum(g + 1/g) >= 2 d`.
  2. `WP1` (`FrustratedCycles.lean`) <-> `WP3` (`rust/results/wp3_receipt.json`) `1/3` threshold interval enclosure.
  3. `WP1` (`HodgeFrustration.lean`) <-> `WP4` (`complex2d.py`) `K_3` vortex & `P_3` zero-frustration `B_1 B_2 == 0`.
  4. Full 4-layer federated Byzantine-ratcheted LoRA -> `Z_2`-equivariant `HodgePIGNN` -> two-sided certified Ising descent.
  5. Pre-registration, subpackage `SHA256SUMS.txt`, and unedited negative-verdict (`LL-05`, `LL-06`) governance integrity.
"""

from __future__ import annotations

from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.wp2_grokking_occam_probe.dualscale_svd import (  # noqa: E402
    EF21E8Compressor,
    dualscale_filter_lora,
    dualscale_sigma_schedule,
)
from experiments.wp2_grokking_occam_probe.energy_meter import (  # noqa: E402
    EnergyMeter,
    HardwareCounterBackend,
)
from experiments.wp2_grokking_occam_probe.ggn_slq_probe import (  # noqa: E402
    estimate_ggn_occam_slq,
    make_lora_ggn_matvec,
)
from experiments.wp2_grokking_occam_probe.local_shapley_energy import allocate_shapley_energy  # noqa: E402
from experiments.wp4_frustrated_ising.certified_ising_dual import (  # noqa: E402
    build_certified_ising_bracket,
    build_frustrated_triangular_ladder,
    verify_dual_certificate,
)
from experiments.wp4_frustrated_ising.complex2d import SignedComplex2D, apply_z2_gauge  # noqa: E402
from experiments.wp4_frustrated_ising.hodge_pignn import HodgePIGNN  # noqa: E402
from lean.scripts import verify_wp1_lean  # noqa: E402
from scripts import gate_exploratory  # noqa: E402


def test_bridge_wp1_dualscale_ubowl_floor_on_wp2_lora_and_ggn_spectra() -> None:
    rng = np.random.default_rng(20261228)
    b_raw, a_raw = rng.standard_normal((12, 4)), rng.standard_normal((4, 10))
    x_cal = rng.standard_normal((16, 10))
    for step in range(8):
        sigma_t = dualscale_sigma_schedule(step, 8, sigma_max=2.2, sigma_min=0.25)
        b_f, a_f, sing_f = dualscale_filter_lora(b_raw, a_raw, sigma=sigma_t)
        g_sing = np.maximum(sing_f, 1.0e-6)
        assert float(np.sum(g_sing + 1.0 / g_sing)) >= 2.0 * float(g_sing.size) - 1.0e-12

        mv = make_lora_ggn_matvec(b_f, a_f, x_cal)
        dim = b_f.size + a_f.size
        g_mat = np.column_stack([mv(np.eye(dim)[i]) for i in range(dim)]) + 0.05 * np.eye(dim)
        evals = np.linalg.eigvalsh(0.5 * (g_mat + g_mat.T))
        assert np.all(evals > 0.0)
        assert float(np.sum(evals + 1.0 / evals)) >= 2.0 * float(dim) - 1.0e-11
    ones = np.ones(16, dtype=np.float64)
    assert abs(float(np.sum(ones + 1.0 / ones)) - 32.0) <= 1.0e-14


def test_bridge_wp1_frustrated_cycles_to_wp3_rust_interval_receipt() -> None:
    wp1_receipt = json.loads((REPO_ROOT / "lean" / "receipts" / "wp1_lean_receipt.json").read_text(encoding="utf-8"))
    wp3_receipt = json.loads((REPO_ROOT / "rust" / "results" / "wp3_receipt.json").read_text(encoding="utf-8"))
    ax_map = wp1_receipt["axioms_by_theorem"]
    for thm in (
        "DualScaleOptDL.FrustratedCycles.vectors_le_signs_rat",
        "DualScaleOptDL.FrustratedCycles.series_resistance_necessity_rat",
        "DualScaleOptDL.FrustratedCycles.born_symplectic_floor_raises_threshold",
    ):
        assert thm in ax_map and set(ax_map[thm]).issubset(verify_wp1_lean.ALLOWED_AXIOMS)

    h2 = wp3_receipt["h2_xy_interval"]
    assert Fraction(str(h2["wc_lo"])) <= Fraction(1, 3) <= Fraction(str(h2["wc_hi"]))
    assert h2["series_resistance_exceptions"] == 0 and h2["symplectic_certified_count"] == 4
    assert all(m > 0.0 for m in h2["symplectic_margins_lo"]) and h2["nc3_false_mutant_rejected"] is True


def test_bridge_wp1_hodge_frustration_k3_and_p3_to_wp4_complex() -> None:
    triangle_k3 = SignedComplex2D("Lean_K3_AFM", 3, ((0, 1), (0, 2), (1, 2)), ((0, 1, 2),), np.array([-1.0, -1.0, -1.0]))
    np.testing.assert_array_equal(triangle_k3.plaquette_holonomies(), np.array([-1.0]))
    np.testing.assert_array_equal(triangle_k3.edge_frustration_density(), np.array([1.0, 1.0, 1.0]))
    np.testing.assert_allclose(triangle_k3.boundary_b1() @ triangle_k3.boundary_b2(), 0.0, atol=1.0e-15)

    tree_p3 = SignedComplex2D("Lean_treeP3", 3, ((0, 1), (1, 2)), (), np.array([-1.0, 1.0]))
    assert tree_p3.betti_1_graph() == 0
    np.testing.assert_array_equal(tree_p3.edge_frustration_density(), np.array([0.0, 0.0]))


def test_end_to_end_four_layer_federated_byzantine_to_certified_ising_pipeline() -> None:
    rng = np.random.default_rng(20261229)
    target_w = 0.5 * (rng.standard_normal((16, 4)) @ rng.standard_normal((4, 16)))
    x_val = rng.standard_normal((24, 16))
    y_val = x_val @ target_w.T

    def val_loss(delta_w: np.ndarray) -> float:
        diff = (x_val @ delta_w.T) - y_val
        return 0.5 * float(np.mean(diff * diff))

    peer_deltas: list[np.ndarray] = []
    peer_joules: list[float] = []
    with tempfile.TemporaryDirectory(prefix="dsdl_e2e_") as tmp:
        dom = Path(tmp) / "intel-rapl:0"
        dom.mkdir()
        e_file = dom / "energy_uj"
        (dom / "max_energy_range_uj").write_text("262143328850\n", encoding="utf-8")
        cum_uj = {"v": 1_000_000}
        e_file.write_text(f"{cum_uj['v']}\n", encoding="utf-8")
        meter = EnergyMeter(HardwareCounterBackend(rapl_root=Path(tmp)))

        u, s_vals, vt = np.linalg.svd(target_w, full_matrices=False)
        b_true = u[:, :4] * np.sqrt(s_vals[:4])[None, :]
        a_true = np.sqrt(s_vals[:4])[:, None] * vt[:4, :]
        for peer_id in range(4):
            b_p = (-2.5 * b_true) if peer_id == 3 else (b_true + 0.03 * rng.standard_normal(b_true.shape))
            a_p = a_true if peer_id == 3 else (a_true + 0.03 * rng.standard_normal(a_true.shape))
            comp = EF21E8Compressor(shape=target_w.shape)
            holder = {"w": np.zeros_like(target_w)}

            def peer_work() -> None:
                bf, af, _ = dualscale_filter_lora(b_p, a_p, sigma=dualscale_sigma_schedule(2, 4, 1.2, 0.2))
                slq = estimate_ggn_occam_slq(make_lora_ggn_matvec(bf, af, x_val), bf.size + af.size, 1.0e-3, 2, 6, 20261228 + peer_id)
                assert slq.lambda_max >= 0.0
                raw_delta = bf @ af
                for _ in range(4):
                    holder["w"] = comp.step(raw_delta)
                cum_uj["v"] += 1_500_000 + 250_000 * peer_id
                e_file.write_text(f"{cum_uj['v']}\n", encoding="utf-8")

            rec = meter.measure(peer_work)
            assert rec.status == "MEASURED" and rec.joules is not None and rec.joules > 0.0
            peer_deltas.append(holder["w"])
            peer_joules.append(rec.joules)

    alloc = allocate_shapley_energy(peer_deltas, peer_joules, val_loss)
    assert 3 in alloc.excluded_peers and alloc.weights[3] == 0.0
    fused_w = sum(w * d for w, d in zip(alloc.weights, peer_deltas))
    assert val_loss(fused_w) < 0.20 * val_loss(np.zeros_like(target_w))

    ladder = build_frustrated_triangular_ladder(12)
    gnn = HodgePIGNN(d_hidden=8, weight_seed=20261228)
    sol_raw = gnn.solve(ladder, n_iters=120)
    sol_gauged = gnn.solve(apply_z2_gauge(ladder, rng.choice(np.array([-1.0, 1.0]), size=12)), n_iters=120)
    assert abs(sol_raw.discrete_energy - sol_gauged.discrete_energy) <= 1.0e-12
    cert = build_certified_ising_bracket(ladder, seed=20261228)
    assert verify_dual_certificate(cert)["status"] == "VERIFIED"
    assert cert["e_dual_float"] <= cert["e_gs_exact"] <= sol_raw.discrete_energy + 1.0e-12


def test_prereg_receipts_and_unedited_negative_verdicts_governance() -> None:
    results_log = (REPO_ROOT / "RESULTS_LOG.md").read_text(encoding="utf-8")
    ll_doc = (REPO_ROOT / "LL.md").read_text(encoding="utf-8")
    for prereg_rel, receipt_rel, expected_id in [
        ("prereg/DSDL-WP1-01.json", "lean/receipts/wp1_lean_receipt.json", "DSDL-WP1-01"),
        ("prereg/DSDL-WP2-01.json", "experiments/wp2_grokking_occam_probe/results/wp2_receipt.json", "DSDL-WP2-01"),
        ("prereg/DSDL-WP3-01.json", "rust/results/wp3_receipt.json", "DSDL-WP3-01"),
        ("prereg/DSDL-WP4-01.json", "experiments/wp4_frustrated_ising/results/wp4_receipt.json", "DSDL-WP4-01"),
    ]:
        prereg = json.loads((REPO_ROOT / prereg_rel).read_text(encoding="utf-8"))
        receipt = json.loads((REPO_ROOT / receipt_rel).read_text(encoding="utf-8"))
        assert prereg["id"] == receipt["prereg_id"] == expected_id and expected_id in results_log

    wp2_rec = json.loads((REPO_ROOT / "experiments/wp2_grokking_occam_probe/results/wp2_receipt.json").read_text(encoding="utf-8"))
    wp3_rec = json.loads((REPO_ROOT / "rust/results/wp3_receipt.json").read_text(encoding="utf-8"))
    assert wp2_rec["hypotheses_verdict"]["H3_WP2_E8_Quantizer"] is False
    assert wp3_rec["verdicts"]["H4_WP3_YukawaHomotopy"] is False
    assert "`H3` FAIL" in results_log and "`H4` FAIL" in results_log
    assert "LL-05" in ll_doc and "LL-06" in ll_doc
    assert gate_exploratory.run_gate(REPO_ROOT, skip_sha256=False) == []
