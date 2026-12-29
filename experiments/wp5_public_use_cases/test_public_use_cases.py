"""Unit and end-to-end integration tests for WP5 Public Dataset Use Cases (`DSDL-UC-PUBLIC-01`)."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.wp4_frustrated_ising.certified_ising_dual import (
    generate_ten_adversarial_certificates,
    verify_dual_certificate,
)
from experiments.wp4_frustrated_ising.complex2d import apply_z2_gauge
from experiments.wp4_frustrated_ising.hodge_pignn import HodgePIGNN, StandardGaugeBlindPIGNN
from experiments.wp5_public_use_cases.dataset_loader import (
    DatasetIntegrityError,
    PINNED_PUBLIC_DATASETS,
    build_request_headers,
    load_verified_dataset,
)
from experiments.wp5_public_use_cases.uc1_hf_optdigits_federated import (
    _init_base_and_lora,
    load_optdigits_splits,
    make_mlp_lora_ggn_matvec,
    run_uc1_optdigits_benchmark,
)
from experiments.wp5_public_use_cases.uc2_zenodo_thomson_sphere import (
    CAMBRIDGE_THOMSON_EXACT_OPTIMA,
    build_exact_symmetry_saddle,
    run_thomson_saddle_escape_benchmark,
    run_yukawa_spherical_jamming_benchmark,
    spherical_energy_and_tangent_grad,
    verify_zenodo_thomson_5000,
)
from experiments.wp5_public_use_cases.uc3_hf_ising_and_gset_maxcut import (
    GSET_G14_LITERATURE_BEST_CUT,
    build_rational_certified_ising_bracket,
    maxcut_value_from_spins,
    parse_public_ising_or_maxcut,
)


def test_manifest_has_23_pinned_plain_text_files() -> None:
    assert len(PINNED_PUBLIC_DATASETS) == 23
    for key, spec in PINNED_PUBLIC_DATASETS.items():
        assert spec.key == key
        assert spec.url.startswith("https://")
        assert spec.expected_bytes > 0
        assert len(spec.expected_sha256) == 64
        assert all(ch in "0123456789abcdef" for ch in spec.expected_sha256)


def test_auth_header_domain_isolation_and_ci_fallback(tmp_path: Path) -> None:
    fake_env = {
        "HF_TOKEN": "TEST_ONLY_SYNTHETIC_HF_MARKER",
        "ZENODO_TOKEN": "TEST_ONLY_SYNTHETIC_ZENODO_MARKER",
    }
    hf_spec = PINNED_PUBLIC_DATASETS["hf_optdigits"]
    zen_spec = PINNED_PUBLIC_DATASETS["zenodo_thomson_5000"]
    g14_spec = PINNED_PUBLIC_DATASETS["stanford_gset_g14"]

    hf_hdrs, hf_present = build_request_headers(hf_spec, environ=fake_env)
    assert hf_present is True
    assert hf_hdrs.get("Authorization") == "Bearer TEST_ONLY_SYNTHETIC_HF_MARKER"

    zen_hdrs, zen_present = build_request_headers(zen_spec, environ=fake_env)
    assert zen_present is True
    assert zen_hdrs.get("Authorization") == "Bearer TEST_ONLY_SYNTHETIC_ZENODO_MARKER"

    g14_hdrs, g14_present = build_request_headers(g14_spec, environ=fake_env)
    assert g14_present is False
    assert "Authorization" not in g14_hdrs

    # Empty environment fallback (mirrors unauthenticated GitHub Actions runner)
    empty_hdrs, empty_present = build_request_headers(hf_spec, environ={})
    assert empty_present is False
    assert "Authorization" not in empty_hdrs

    # Live public HTTPS download without token still enforces exact SHA-256 verification
    unauth_payload = load_verified_dataset("hf_ising_bcqs16_seed0", cache_dir=tmp_path, environ={})
    assert unauth_payload.actual_sha256 == PINNED_PUBLIC_DATASETS["hf_ising_bcqs16_seed0"].expected_sha256
    assert unauth_payload.from_cache is False

    cached_payload = load_verified_dataset(
        "hf_ising_bcqs16_seed0", cache_dir=tmp_path, allow_network=False, environ={}
    )
    assert cached_payload.from_cache is True
    assert cached_payload.actual_sha256 == unauth_payload.actual_sha256


def test_nc1_fail_closed_on_sha256_or_length_tamper(tmp_path: Path) -> None:
    valid = load_verified_dataset("hf_ising_bcqs16_seed1")
    cache_file = tmp_path / "hf_ising_bcqs16_seed1.raw"

    # 1-bit flip with identical byte length -> must raise DatasetIntegrityError
    flipped = bytearray(valid.raw_bytes)
    flipped[10] ^= 0x04
    cache_file.write_bytes(bytes(flipped))
    with pytest.raises(DatasetIntegrityError, match="sha256"):
        load_verified_dataset("hf_ising_bcqs16_seed1", cache_dir=tmp_path, allow_network=False)

    # 1-byte truncation -> must raise DatasetIntegrityError
    cache_file.write_bytes(valid.raw_bytes[:-1])
    with pytest.raises(DatasetIntegrityError, match="byte count"):
        load_verified_dataset("hf_ising_bcqs16_seed1", cache_dir=tmp_path, allow_network=False)


def test_uc1_optdigits_splits_and_psd_ggn_operator() -> None:
    splits = load_optdigits_splits()
    assert splits.x_train.shape == (3000, 64)
    assert splits.x_val.shape == (223, 64)
    assert splits.x_test.shape == (600, 64)
    assert set(np.unique(splits.y_train).tolist()) == set(range(10))

    w1_b, w2_b, params = _init_base_and_lora(20261228, rank=8)
    dim = params.pack().size
    assert dim == 1616
    ggn_mv = make_mlp_lora_ggn_matvec(w1_b, w2_b, params, splits.x_val, rank=8)

    rng = np.random.default_rng(42)
    for _ in range(10):
        v = rng.standard_normal(dim)
        gv = ggn_mv(v)
        quad = float(np.dot(v, gv))
        assert quad >= -1.0e-14, f"GGN quadratic form must be PSD, got {quad}"


def test_uc1_federated_live_replay_2_seeds() -> None:
    res = run_uc1_optdigits_benchmark(n_seeds=2, base_seed=20261228)
    summary = res["summary"]  # type: ignore[index]
    sub = summary["subcriteria"]  # type: ignore[index]
    assert float(summary["mean_test_acc_clean_dualscale"]) >= 0.90  # type: ignore[index]
    assert bool(sub["clean_test_acc_ge_0_90"]) is True  # type: ignore[index]
    assert float(summary["byzantine_exclusion_rate"]) >= 0.95  # type: ignore[index]
    assert bool(sub["byzantine_exclusion_rate_ge_0_95"]) is True  # type: ignore[index]
    assert float(summary["byzantine_accuracy_gain"]) >= 0.10  # type: ignore[index]
    assert bool(sub["byzantine_accuracy_gain_ge_0_10"]) is True  # type: ignore[index]
    # Exploratory single-envelope diagnostic recovers >= 0.96 accuracy
    exp_diag = res["exploratory_not_preregistered"]  # type: ignore[index]
    assert float(exp_diag["single_envelope_mean_test_acc"]) >= 0.95  # type: ignore[index]


def test_uc2_zenodo_thomson_5000_and_symmetry_saddle_escape() -> None:
    z5 = verify_zenodo_thomson_5000()
    assert int(z5["n_particles"]) == 5000
    assert int(z5["n_pairs"]) == 12_497_500
    assert float(z5["max_unit_sphere_deviation"]) <= 1.0e-12
    assert float(z5["normalized_rms_tangential_grad"]) <= 1.0e-5
    assert float(z5["rel_error_vs_kuijlaars_saff"]) <= 1.0e-4
    assert float(z5["abs_f64_vs_f32_drift"]) >= 0.1

    for n_p in CAMBRIDGE_THOMSON_EXACT_OPTIMA:
        s0 = build_exact_symmetry_saddle(n_p)
        _, g0 = spherical_energy_and_tangent_grad(s0, kappa=0.0)
        assert float(np.linalg.norm(g0)) <= 1.0e-12

    saddle_rows = run_thomson_saddle_escape_benchmark(base_seed=20261228)
    assert len(saddle_rows) == 3
    for row in saddle_rows:
        assert float(row["initial_saddle_min_riemannian_eig"]) < -1.0e-3
        assert float(row["first_order_abs_gap"]) > 0.1
        assert bool(row["reached_exact_optimum_1e6"]) is True


def test_uc2_yukawa_spherical_jamming_live_replay() -> None:
    yuk = run_yukawa_spherical_jamming_benchmark(n_particles=64, kappa_target=4.5, n_seeds=4, budget=420)
    assert float(yuk["mean_energy_dualscale_homotopy"]) < float(yuk["mean_energy_direct_quench"])


def test_uc3_bcqs16_all_10_rational_dual_brackets_and_adversarial_gate() -> None:
    first_cert = None
    for s_idx in range(10):
        payload = load_verified_dataset(f"hf_ising_bcqs16_seed{s_idx}")
        cpx, fracs = parse_public_ising_or_maxcut(payload.decode_utf8(), name=f"BCQS16_{s_idx}", max_cycle_len=6)
        cert = build_rational_certified_ising_bracket(cpx, fracs, seed=20261228 + s_idx)
        verdict = verify_dual_certificate(cert)
        assert verdict["status"] == "VERIFIED"
        assert float(verdict["penalty_energy"]) == 0.0
        assert float(cert["e_dual_float"]) <= float(cert["e_gs_exact"]) + 1.0e-12
        assert float(cert["e_gs_exact"]) <= float(cert["e_best_spin"]) + 1.0e-12
        assert float(cert["e_best_spin"]) <= float(cert["f_var_upper"]) + 1.0e-12
        # Packing frustrated cycles strictly improves over trivial -sum |J_e|
        neg_l1 = -float(sum(abs(f) for f in fracs))
        assert float(cert["e_dual_float"]) > neg_l1 + 1.0e-6
        if first_cert is None:
            first_cert = cert

    assert first_cert is not None
    attacks = generate_ten_adversarial_certificates(first_cert)
    assert len(attacks) == 10
    for atk_name, bad_cert in attacks:
        res = verify_dual_certificate(bad_cert)
        assert res["status"] == "UNVERIFIED", f"{atk_name} unexpectedly passed!"
        assert float(res["penalty_energy"]) == 1_000_000.0


def test_uc3_stanford_gset_g14_z2_gauge_and_maxcut() -> None:
    g14_raw = load_verified_dataset("stanford_gset_g14").decode_utf8()
    g14_cpx, _ = parse_public_ising_or_maxcut(
        g14_raw,
        name="Stanford_Gset_G14",
        max_cycle_len=5,
        negate_weights_for_maxcut=True,
    )
    assert g14_cpx.n_vertices == 800
    assert g14_cpx.n_edges == 4694

    std_gnn = StandardGaugeBlindPIGNN(d_hidden=8, weight_seed=20261228)
    hod_gnn = HodgePIGNN(d_hidden=8, weight_seed=20261228)
    assert std_gnn.param_count == hod_gnn.param_count == 264

    r_std = std_gnn.solve(g14_cpx, n_iters=120, lr=0.08)
    r_hod = hod_gnn.solve(g14_cpx, n_iters=120, lr=0.08)
    cut_std = maxcut_value_from_spins(g14_cpx, r_std.spins)
    cut_hod = maxcut_value_from_spins(g14_cpx, r_hod.spins)

    assert abs(cut_hod - 0.5 * (g14_cpx.n_edges - r_hod.discrete_energy)) <= 1.0e-9
    assert cut_hod > cut_std
    assert cut_hod >= int(0.90 * GSET_G14_LITERATURE_BEST_CUT)

    rng = np.random.default_rng(20261228)
    std_gauged_energies: list[float] = []
    for _ in range(5):
        s_vec = rng.choice(np.array([-1.0, 1.0], dtype=np.float64), size=g14_cpx.n_vertices)
        gauged = apply_z2_gauge(g14_cpx, s_vec)
        rh = hod_gnn.solve(gauged, n_iters=120, lr=0.08)
        rs = std_gnn.solve(gauged, n_iters=120, lr=0.08)
        assert abs(rh.continuous_loss - r_hod.continuous_loss) <= 1.0e-12
        std_gauged_energies.append(rs.discrete_energy)
    assert max(std_gauged_energies) - min(std_gauged_energies) > 1.0


def test_sealed_receipt_and_zero_secret_leakage() -> None:
    base_dir = Path(__file__).resolve().parent
    receipt_file = base_dir / "results" / "wp5_public_use_cases_receipt.json"
    report_file = base_dir / "REPORT_PUBLIC_USE_CASES.md"
    assert receipt_file.is_file()
    assert report_file.is_file()

    raw_receipt = receipt_file.read_text(encoding="utf-8")
    raw_report = report_file.read_text(encoding="utf-8")

    # Never leak actual environment tokens into tracked artifacts
    for env_name in ("HF_TOKEN", "ZENODO_TOKEN"):
        secret_val = os.environ.get(env_name, "").strip()
        if len(secret_val) >= 8:
            assert secret_val not in raw_receipt
            assert secret_val not in raw_report

    data = json.loads(raw_receipt)
    assert data["prereg_id"] == "DSDL-UC-PUBLIC-01"
    assert data["auto_merge_eligible"] is False
    assert data["nc1_tamper_control"]["tampered_bytes_rejected"] is True
    assert data["uc2_zenodo_thomson"]["summary"]["h2_uc2_pass"] is True
    assert data["uc3_hf_ising_and_gset"]["summary"]["h3_uc3_pass"] is True
    # Honest Elenchus v2.0 negative sub-criterion reporting: 3/4 UC1 subcriteria pass, GGN ratio > 1 recorded unedited
    uc1_sub = data["uc1_hf_optdigits"]["summary"]["subcriteria"]
    assert uc1_sub["clean_test_acc_ge_0_90"] is True
    assert uc1_sub["byzantine_exclusion_rate_ge_0_95"] is True
    assert uc1_sub["byzantine_accuracy_gain_ge_0_10"] is True
    assert uc1_sub["clean_ggn_lambda_max_lower_than_monoscale"] is False
    assert data["uc1_hf_optdigits"]["summary"]["h1_uc1_pass"] is False
    assert "exploratory_not_preregistered" in data["uc1_hf_optdigits"]
