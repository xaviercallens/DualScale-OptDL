"""Pytest suite for WP12 Sparse CSR Hodge-PI-GNN Scale-Up (N<=512) & Fail-Closed GPU Campaign Gate [DSDL-WP12-GPU-HARNESS-HODGE-SCALE-01]."""
from __future__ import annotations
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp12_gpu_hodge_scale.gpu_hodge_scale import (
    plan_gpu_campaign,
    run_gpu_receipt_mutant_suite,
    run_wp12_scale_and_gpu_harness_study,
    seal_gpu_receipt,
    validate_gpu_campaign_receipt,
)

def test_turnkey_gpu_campaign_plans_and_10_mutant_receipt_gate() -> None:
    rtx, t4, mut = plan_gpu_campaign("rtx2070"), plan_gpu_campaign("t4"), run_gpu_receipt_mutant_suite()
    assert rtx["within_cap"] and rtx["estimated_peak_plan_mib"] <= 6500.0
    assert t4["within_cap"] and t4["leaves_ge_4300_mib_free"] and t4["bf16"] is False
    assert mut["ref_t4_ok"] and mut["ref_rtx_ok"] and mut["mutants_rejected"] == 10 and mut["require_gpu_on_cpu_fails_closed"]


def test_v2_claude_forged_cpu_receipt_requires_external_attestation() -> None:
    forged_cpu = seal_gpu_receipt({
        "target": "t4",
        "device": "NVIDIA Tesla T4 (cuda:0)",
        "mode": "physical_gpu_execute",
        "cuda_active": True,
        "peak_vram_mib": 3420.0,
        "free_vram_after_mib": 11180.0,
        "start_utc_hour": 13,
        "bf16": False,
        "wall_clock_s": 412.5,
    })
    syntactic = validate_gpu_campaign_receipt(forged_cpu)
    assert syntactic["verified"] is True and syntactic["attestation_tier"] == "syntactic_self_seal_only"
    strict = validate_gpu_campaign_receipt(forged_cpu, require_external_attestation=True)
    assert strict["verified"] is False and "missing_external_host_or_lease_attestation" in strict["problems"]
    invented_refs = seal_gpu_receipt({
        **forged_cpu,
        "amcp_host_event_id": "amcp-0123456789abcdef",
        "gpu_lease_sha256": "a" * 64,
    })
    unverified_origin = validate_gpu_campaign_receipt(invented_refs, require_external_attestation=True, trusted_host_leases={"amcp-0123456789abcdef": "a" * 64})
    assert unverified_origin["verified"] is False and unverified_origin["attestation_tier"] == "attestation_fields_present_unverified"
    assert "missing_verified_cryptographic_host_signature" in unverified_origin["problems"]
    for bad in ({"peak_vram_mib": float("nan")}, {"free_vram_after_mib": float("inf")}, {"start_utc_hour": 13.9}):
        assert not validate_gpu_campaign_receipt(seal_gpu_receipt({**forged_cpu, **bad}))["verified"]
    from experiments.wp12_gpu_hodge_scale.gpu_hodge_scale import _ed25519_derive_and_sign
    seed32 = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    att = seal_gpu_receipt({**forged_cpu, "git_commit": "b" * 40, "amcp_host_event_id": "amcp-0123456789abcdef", "gpu_lease_sha256": "a" * 64, "exec_utc": 48300})
    pk_hex, sig_hex = _ed25519_derive_and_sign(seed32, f"{att['self_seal_sha256']}:{'b'*40}:amcp-0123456789abcdef:{'a'*64}".encode())
    leases = {"amcp-0123456789abcdef": {"lease_sha256": "a" * 64, "start_utc": 46800, "end_utc": 50400, "consumed": False}}
    signed = {**att, "host_ed25519_sig_hex": sig_hex}
    ok = validate_gpu_campaign_receipt(signed, require_external_attestation=True, trusted_host_leases=leases, trusted_host_pubkey_hex=pk_hex)
    assert ok["verified"] is True and ok["attestation_tier"] == "externally_attested" and leases["amcp-0123456789abcdef"]["consumed"] is True
    # Replay of the exact same signed receipt on the consumed lease must fail closed
    assert not validate_gpu_campaign_receipt(signed, require_external_attestation=True, trusted_host_leases=leases, trusted_host_pubkey_hex=pk_hex)["verified"]
    # Mismatched real UNIX epoch exec_utc=87900 (00h25 UTC) vs start_utc_hour=13 must fail closed
    bad_hr = seal_gpu_receipt({**forged_cpu, "git_commit": "b" * 40, "amcp_host_event_id": "amcp-0123456789abcdef", "gpu_lease_sha256": "a" * 64, "exec_utc": 87900})
    _, bad_hr_sig = _ed25519_derive_and_sign(seed32, f"{bad_hr['self_seal_sha256']}:{'b'*40}:amcp-0123456789abcdef:{'a'*64}".encode())
    assert not validate_gpu_campaign_receipt({**bad_hr, "host_ed25519_sig_hex": bad_hr_sig}, require_external_attestation=True, trusted_host_leases={"amcp-0123456789abcdef": {"lease_sha256": "a" * 64, "start_utc": 86400, "end_utc": 90000, "consumed": False}}, trusted_host_pubkey_hex=pk_hex)["verified"]

def test_wp12_large_graph_scaleup_angelini_boundary_and_determinism() -> None:
    r1, r2 = run_wp12_scale_and_gpu_harness_study(), run_wp12_scale_and_gpu_harness_study()
    assert r1["summary_sha256"] == r2["summary_sha256"] and r1["gpu_vram_used_mib"] == 0
    assert r1["h1"]["max_hodge_z2_gauge_drift_n512"] <= 1e-12 and r1["h1"]["mean_std_z2_gauge_drift_n512"] >= 8.0
    assert r1["h1"]["s1_s3_mean_energy_gain_over_std"] >= 18.0 and r1["h1"]["overall_win_rate_over_std"] >= 0.72
    assert r1["h2_angelini_ll17"]["s4_mean_plaquette_cov"] <= 0.15 and r1["h2_angelini_ll17"]["s4_hodge_minus_sa_gap"] >= 15.0
    assert r1["nc1_mattis_3d"]["max_frustration"] == 0.0 and r1["nc1_mattis_3d"]["mean_energy_ratio"] >= 0.985
    assert r1["nc3_dense_vs_sparse"]["max_mag_inf_diff"] <= 1e-11 and r1["nc3_dense_vs_sparse"]["energy_mismatches"] == 0
    assert r1["nc4_budget"] == {"clean_budget_mismatches": 0, "tampered_rejections": 2}
