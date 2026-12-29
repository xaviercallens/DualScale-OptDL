"""Extended property, differential-geometric, finite-difference, fault-injection & Lean-4 bridge tests (`WP5`).

Adds 28 granular tests complementing `test_public_use_cases.py`:
  - Group 1 (`ext01`..`ext06`): `dataset_loader.py` security, HTTP downgrade / domain-spoofing blocks,
    HTTP 401 public fallback, unpolluted disk cache on network tamper, and secret-free error strings.
  - Group 2 (`ext07`..`ext13`): `uc1_hf_optdigits_federated.py` exact central-finite-difference LoRA
    backprop check, dense Jacobian softmax-Hessian GGN equivalence & symmetry, zero-leakage
    standardization, bit-exact determinism, and short-horizon Byzantine ratchet resilience.
  - Group 3 (`ext14`..`ext20`): `uc2_zenodo_thomson_sphere.py` Riemannian geodesic finite differences,
    `O(3) x S_N` invariance, `so(3)` Killing rotation zero-modes & `2N - 3 = 21` positive intrinsic
    modes at the regular icosahedron, exact radical identities (`27 + 6*sqrt(2) + 8*sqrt(3)` and
    icosahedron closed form), and adversarial Neumaier cancellation recovery.
  - Group 4 (`ext21`..`ext28`): `uc3_hf_ising_and_gset_maxcut.py` parser edge cases, all 10 `BCQS/36`
    chain complexes & `Z_2` gauge checks, Mattis zero-duality-gap theorem, non-planar `K_4`/`W_6`
    dyadic certificates, 50-cut `Gset G14` Ising equivalence, vertex-isomorphism invariance,
    canonical receipt hash avalanche, and live Lean 4.26.0 kernel bridge on `BCQS16_seed8`.
"""

from __future__ import annotations

from email.message import Message
from fractions import Fraction
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from unittest import mock
import urllib.error
import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.wp4_frustrated_ising.certified_ising_dual import (  # noqa: E402
    exact_ground_state_ising,
    verify_dual_certificate,
)
from experiments.wp4_frustrated_ising.complex2d import (  # noqa: E402
    SignedComplex2D,
    apply_z2_gauge,
    extract_short_cycle_faces,
    ising_discrete_energy,
)
from experiments.wp4_frustrated_ising.hodge_pignn import HodgePIGNN  # noqa: E402
from experiments.wp5_public_use_cases.dataset_loader import (  # noqa: E402
    DatasetIntegrityError,
    PINNED_PUBLIC_DATASETS,
    PublicDatasetSpec,
    build_request_headers,
    default_cache_dir,
    load_verified_dataset,
)
from experiments.wp5_public_use_cases.run_public_use_cases import (  # noqa: E402
    _strip_timing_for_deterministic_hash,
)
from experiments.wp5_public_use_cases.uc1_hf_optdigits_federated import (  # noqa: E402
    LoRAMLPParams,
    _init_base_and_lora,
    _local_sgd_steps,
    _run_federated_arm,
    _softmax,
    forward_loss_and_acc,
    load_optdigits_splits,
    make_mlp_lora_ggn_matvec,
)
from experiments.wp5_public_use_cases.uc2_zenodo_thomson_sphere import (  # noqa: E402
    CAMBRIDGE_THOMSON_EXACT_OPTIMA,
    _neumaier_accumulate_scalar,
    _normalize_sphere,
    _project_tangent_field,
    _riemannian_bb_descent,
    build_exact_symmetry_saddle,
    kuijlaars_saff_asymptotic_energy,
    riemannian_hessian_lanczos_min_mode,
    run_thomson_saddle_escape_benchmark,
    spherical_energy_and_tangent_grad,
)
from experiments.wp5_public_use_cases.uc3_hf_ising_and_gset_maxcut import (  # noqa: E402
    build_rational_certified_ising_bracket,
    maxcut_value_from_spins,
    parse_public_ising_or_maxcut,
)


# ==============================================================================
# Group 1: dataset_loader.py Security, Spoofing & Fault-Injection Tests
# ==============================================================================


def test_ext01_loader_rejects_unknown_key_fail_closed() -> None:
    with pytest.raises(KeyError, match="Unknown public dataset key"):
        load_verified_dataset("nonexistent_public_dataset_key")


def test_ext02_auth_header_blocks_http_downgrade_and_domain_spoofing() -> None:
    fake_env = {
        "HF_TOKEN": "SYNTHETIC_UNIT_TEST_HF_VAL",
        "ZENODO_TOKEN": "SYNTHETIC_UNIT_TEST_ZEN_VAL",
    }

    def make_spec(url: str, env_var: str) -> PublicDatasetSpec:
        return PublicDatasetSpec(
            key="probe",
            provider="test",
            url=url,
            expected_bytes=10,
            expected_sha256="0" * 64,
            license_id="MIT",
            citation="test",
            auth_env_var=env_var,
        )

    # 1. Plain HTTP downgrade must NEVER attach Bearer credentials
    h_http, present = build_request_headers(make_spec("http://huggingface.co/datasets/a", "HF_TOKEN"), fake_env)
    assert present is True
    assert "Authorization" not in h_http

    # 2. Suffix collision domain (`evilhuggingface.co`) must NEVER attach credentials
    h_suf, _ = build_request_headers(make_spec("https://evilhuggingface.co/datasets/a", "HF_TOKEN"), fake_env)
    assert "Authorization" not in h_suf

    # 3. Subdomain prefix spoofing (`huggingface.co.attacker.invalid`) must NEVER attach credentials
    h_sub, _ = build_request_headers(
        make_spec("https://huggingface.co.attacker.invalid/a", "HF_TOKEN"), fake_env
    )
    assert "Authorization" not in h_sub

    # 4. Cross-provider mismatch (`HF_TOKEN` on `zenodo.org`) must NEVER attach credentials
    h_cross, _ = build_request_headers(make_spec("https://zenodo.org/api/records/1", "HF_TOKEN"), fake_env)
    assert "Authorization" not in h_cross

    # 5. Legitimate subdomain (`cdn-lfs.huggingface.co` and `sandbox.zenodo.org`) MUST attach credentials
    h_legit_hf, _ = build_request_headers(make_spec("https://cdn-lfs.huggingface.co/x", "HF_TOKEN"), fake_env)
    assert h_legit_hf.get("Authorization") == "Bearer SYNTHETIC_UNIT_TEST_HF_VAL"
    h_legit_zen, _ = build_request_headers(make_spec("https://sandbox.zenodo.org/x", "ZENODO_TOKEN"), fake_env)
    assert h_legit_zen.get("Authorization") == "Bearer SYNTHETIC_UNIT_TEST_ZEN_VAL"


def test_ext03_offline_cache_miss_raises_integrity_error_and_env_cache_override(tmp_path: Path) -> None:
    with pytest.raises(DatasetIntegrityError, match="cache miss"):
        load_verified_dataset("hf_ising_bcqs16_seed2", cache_dir=tmp_path, allow_network=False)

    custom_dir = tmp_path / "custom_dsdl_cache"
    with mock.patch.dict(os.environ, {"DSDL_DATA_CACHE_DIR": str(custom_dir)}):
        assert default_cache_dir() == custom_dir
    with mock.patch.dict(os.environ, {"DSDL_DATA_CACHE_DIR": "   "}):
        assert default_cache_dir().name == "dsdl_public_datasets_cache"


def test_ext04_http_401_strips_auth_and_still_verifies_sha256(tmp_path: Path) -> None:
    valid_bytes = load_verified_dataset("hf_ising_bcqs16_seed2").raw_bytes
    seen_auth_headers: list[bool] = []

    class _FakeResp:
        def __init__(self, payload: bytes) -> None:
            self._payload = payload

        def __enter__(self) -> _FakeResp:
            return self

        def __exit__(self, exc_type: object, exc: object, tb: object) -> bool:
            return False

        def read(self) -> bytes:
            return self._payload

    def fake_urlopen(req: object, timeout: float = 30.0) -> _FakeResp:
        has_auth = req.has_header("Authorization")  # type: ignore[attr-defined]
        seen_auth_headers.append(bool(has_auth))
        if len(seen_auth_headers) == 1:
            raise urllib.error.HTTPError(
                url="https://huggingface.co/test",
                code=401,
                msg="Unauthorized",
                hdrs=Message(),
                fp=io.BytesIO(b""),
            )
        return _FakeResp(valid_bytes)

    with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen), mock.patch("time.sleep"):
        out = load_verified_dataset(
            "hf_ising_bcqs16_seed2",
            cache_dir=tmp_path,
            force_download=True,
            environ={"HF_TOKEN": "EXPIRED_SYNTHETIC_TOKEN"},
        )
    assert seen_auth_headers == [True, False]
    assert out.actual_sha256 == PINNED_PUBLIC_DATASETS["hf_ising_bcqs16_seed2"].expected_sha256
    assert (tmp_path / "hf_ising_bcqs16_seed2.raw").is_file()


def test_ext05_network_tampered_payload_never_pollutes_cache(tmp_path: Path) -> None:
    valid_bytes = bytearray(load_verified_dataset("hf_ising_bcqs16_seed3").raw_bytes)
    valid_bytes[0] ^= 0xFF

    class _BadResp:
        def __enter__(self) -> _BadResp:
            return self

        def __exit__(self, exc_type: object, exc: object, tb: object) -> bool:
            return False

        def read(self) -> bytes:
            return bytes(valid_bytes)

    with mock.patch("urllib.request.urlopen", return_value=_BadResp()):
        with pytest.raises(DatasetIntegrityError, match="sha256"):
            load_verified_dataset("hf_ising_bcqs16_seed3", cache_dir=tmp_path, force_download=True, environ={})
    assert list(tmp_path.iterdir()) == []


def test_ext06_network_retry_exhaustion_fails_closed_without_secret_leak(tmp_path: Path) -> None:
    sentinel_secret = "DO_NOT_LEAK_THIS_SYNTHETIC_TOKEN_8842"
    calls = 0

    def always_fail(req: object, timeout: float = 30.0) -> object:
        nonlocal calls
        calls += 1
        raise urllib.error.URLError("simulated transport failure")

    with mock.patch("urllib.request.urlopen", side_effect=always_fail), mock.patch("time.sleep"):
        with pytest.raises(DatasetIntegrityError) as exc_info:
            load_verified_dataset(
                "hf_ising_bcqs16_seed4",
                cache_dir=tmp_path,
                force_download=True,
                environ={"HF_TOKEN": sentinel_secret},
            )
    assert calls == 3
    assert sentinel_secret not in str(exc_info.value)
    assert sentinel_secret not in repr(exc_info.value)


# ==============================================================================
# Group 2: UC1 (Optdigits Federated LoRA, GGN-SLQ, Standardization & Ratchet)
# ==============================================================================


def test_ext07_lora_pack_unpack_exact_roundtrip_across_ranks() -> None:
    for rank in (4, 8, 12):
        _, _, p0 = _init_base_and_lora(20261228 + rank, rank=rank)
        packed = p0.pack()
        assert packed.size == (64 * rank + rank * 64 + 10 * rank + rank * 64)
        p1 = LoRAMLPParams.unpack(packed, rank=rank)
        assert np.array_equal(p0.b1, p1.b1)
        assert np.array_equal(p0.a1, p1.a1)
        assert np.array_equal(p0.b2, p1.b2)
        assert np.array_equal(p0.a2, p1.a2)


def test_ext08_softmax_translation_invariance_simplex_and_extreme_logits() -> None:
    rng = np.random.default_rng(108)
    z = rng.normal(0.0, 5.0, size=(32, 10))
    p_base = _softmax(z)
    p_shift = _softmax(z + 412.75)
    assert float(np.max(np.abs(p_base - p_shift))) <= 1.0e-12
    assert float(np.max(np.abs(np.sum(p_base, axis=1) - 1.0))) <= 1.0e-14
    assert np.all(p_base >= 0.0)

    extreme = np.array([[-900.0, 900.0, 0.0, -450.0, 899.0]], dtype=np.float64)
    p_ext = _softmax(extreme)
    assert np.all(np.isfinite(p_ext))
    assert abs(float(np.sum(p_ext)) - 1.0) <= 1.0e-14


def test_ext09_analytical_lora_backprop_matches_central_finite_differences() -> None:
    splits = load_optdigits_splits()
    xb = splits.x_train[:48]
    yb = splits.y_train[:48]
    w1_b, w2_b, p0 = _init_base_and_lora(20261299, rank=8)

    # Shift ReLU pre-activations away from 0 kink if needed, and extract exact 1-step analytical gradient
    # Using deterministic rng that selects indices 0..47 in batch:
    class _IdentityBatchRNG:
        def integers(self, low: int, high: int, size: int) -> np.ndarray:
            return np.arange(size, dtype=np.int64)

    wd = 2.0e-4
    p1 = _local_sgd_steps(
        w1_b,
        w2_b,
        p0,
        xb,
        yb,
        _IdentityBatchRNG(),  # type: ignore[arg-type]
        local_steps=1,
        batch_size=48,
        lr=1.0,
        weight_decay=wd,
    )
    theta0 = p0.pack()
    g_analytic = theta0 - p1.pack()

    def reg_loss(vec: np.ndarray) -> float:
        prm = LoRAMLPParams.unpack(vec, rank=8)
        nll, _ = forward_loss_and_acc(w1_b, w2_b, prm, xb, yb)
        return nll + 0.5 * wd * float(np.dot(vec, vec))

    rng = np.random.default_rng(909)
    eps = 1.0e-6
    for _ in range(12):
        u = rng.standard_normal(theta0.size)
        u /= float(np.linalg.norm(u))
        fd_dir = (reg_loss(theta0 + eps * u) - reg_loss(theta0 - eps * u)) / (2.0 * eps)
        an_dir = float(np.dot(g_analytic, u))
        assert abs(fd_dir - an_dir) <= 1.0e-7 * max(1.0, abs(an_dir))


def test_ext10_ggn_matvec_matches_explicit_dense_jacobian_hessian_and_is_symmetric() -> None:
    splits = load_optdigits_splits()
    x_sub = splits.x_val[:24]
    w1_b, w2_b, params = _init_base_and_lora(20261301, rank=8)
    theta0 = params.pack()
    ggn_mv = make_mlp_lora_ggn_matvec(w1_b, w2_b, params, x_sub, rank=8)

    rng = np.random.default_rng(1010)
    # 1. Exact self-adjoint symmetry <u, G v> == <G u, v>
    for _ in range(15):
        u = rng.standard_normal(theta0.size)
        v = rng.standard_normal(theta0.size)
        lhs = float(np.dot(u, ggn_mv(v)))
        rhs = float(np.dot(ggn_mv(u), v))
        assert abs(lhs - rhs) <= 1.0e-12 * max(1.0, abs(lhs))

    # 2. Match explicit output-logit directional JVP + softmax Hessian diag(p) - p p^T
    def logits_fn(vec: np.ndarray) -> np.ndarray:
        p = LoRAMLPParams.unpack(vec, rank=8)
        h1 = np.maximum(x_sub @ (w1_b + p.b1 @ p.a1).T, 0.0)
        return h1 @ (w2_b + p.b2 @ p.a2).T

    probs = _softmax(logits_fn(theta0))
    eps = 1.0e-6
    for _ in range(8):
        v = rng.standard_normal(theta0.size)
        v /= float(np.linalg.norm(v))
        dz_fd = (logits_fn(theta0 + eps * v) - logits_fn(theta0 - eps * v)) / (2.0 * eps)
        hz = probs * dz_fd - probs * np.sum(probs * dz_fd, axis=1, keepdims=True)
        quad_fd = float(np.sum(dz_fd * hz)) / float(x_sub.shape[0])
        quad_mv = float(np.dot(v, ggn_mv(v)))
        assert abs(quad_fd - quad_mv) <= 1.0e-7 * max(1.0, abs(quad_mv))


def test_ext11_optdigits_standardization_zero_leakage_and_clamped_border_pixels() -> None:
    splits = load_optdigits_splits()
    assert np.all(np.isfinite(splits.x_train))
    assert np.all(np.isfinite(splits.x_val))
    assert np.all(np.isfinite(splits.x_test))
    # Every training feature mean is centered identically at 0
    assert float(np.max(np.abs(np.mean(splits.x_train, axis=0)))) <= 1.0e-13
    # Constant border pixels (std == 0 before clamp) remain identically 0 on train
    zero_cols = np.where(np.std(splits.x_train, axis=0) == 0.0)[0]
    assert zero_cols.size >= 1
    assert float(np.max(np.abs(splits.x_train[:, zero_cols]))) == 0.0
    # All 10 digit classes appear in every split
    for y_split in (splits.y_train, splits.y_val, splits.y_test):
        assert set(np.unique(y_split).tolist()) == set(range(10))


def test_ext12_federated_arm_bit_exact_determinism() -> None:
    splits = load_optdigits_splits()
    r1 = _run_federated_arm(
        splits, seed=20261228, use_dualscale=True, use_shapley_ratchet=True, inject_byzantine=False,
        outer_rounds=4, local_steps=5,
    )
    r2 = _run_federated_arm(
        splits, seed=20261228, use_dualscale=True, use_shapley_ratchet=True, inject_byzantine=False,
        outer_rounds=4, local_steps=5,
    )
    assert r1 == r2


def test_ext13_short_horizon_byzantine_ratchet_beats_unratcheted() -> None:
    splits = load_optdigits_splits()
    ratcheted = _run_federated_arm(
        splits, seed=20261230, use_dualscale=True, use_shapley_ratchet=True, inject_byzantine=True,
        outer_rounds=6, local_steps=10,
    )
    unratcheted = _run_federated_arm(
        splits, seed=20261230, use_dualscale=False, use_shapley_ratchet=False, inject_byzantine=True,
        outer_rounds=6, local_steps=10,
    )
    assert float(ratcheted["byzantine_exclusion_rate"]) >= 0.83  # type: ignore[arg-type]
    assert float(ratcheted["val_loss"]) < float(unratcheted["val_loss"])  # type: ignore[arg-type]


# ==============================================================================
# Group 3: UC2 (Riemannian Geometry on S^2, Killing Modes & Neumaier Precision)
# ==============================================================================


def test_ext14_spherical_tangent_orthogonality_and_geodesic_finite_differences() -> None:
    rng = np.random.default_rng(1414)
    pos = _normalize_sphere(rng.standard_normal((16, 3)))
    eps = 1.0e-6

    for kappa, alpha in ((0.0, 0.0), (4.5, 0.0), (2.0, 0.25)):
        _, g_tang = spherical_energy_and_tangent_grad(pos, kappa=kappa, softening_alpha=alpha)
        # Pointwise orthogonality to unit normal r_i
        radial_dots = np.sum(g_tang * pos, axis=1)
        assert float(np.max(np.abs(radial_dots))) <= 1.0e-13

        for _ in range(5):
            xi = _project_tangent_field(pos, rng.standard_normal(48)).reshape(16, 3)
            xi /= float(np.linalg.norm(xi))
            e_plus, _ = spherical_energy_and_tangent_grad(
                _normalize_sphere(pos + eps * xi), kappa=kappa, softening_alpha=alpha
            )
            e_minus, _ = spherical_energy_and_tangent_grad(
                _normalize_sphere(pos - eps * xi), kappa=kappa, softening_alpha=alpha
            )
            fd = (e_plus - e_minus) / (2.0 * eps)
            an = float(np.sum(g_tang * xi))
            assert abs(fd - an) <= 1.0e-7 * max(1.0, abs(an))


def test_ext15_o3_isometry_and_sn_particle_permutation_invariance() -> None:
    rng = np.random.default_rng(1515)
    pos = _normalize_sphere(rng.standard_normal((20, 3)))
    e0, g0 = spherical_energy_and_tangent_grad(pos, kappa=3.2, softening_alpha=0.1)

    for trial in range(8):
        q, _ = np.linalg.qr(rng.standard_normal((3, 3)))
        if trial % 2 == 1:
            q[:, 0] *= -1.0  # test improper reflection det(Q) = +-1 in full O(3)
        perm = rng.permutation(20)
        pos_trans = (pos[perm]) @ q.T
        e_t, g_t = spherical_energy_and_tangent_grad(pos_trans, kappa=3.2, softening_alpha=0.1)
        assert abs(e_t - e0) <= 1.0e-11
        g_expected = (g0[perm]) @ q.T
        assert float(np.max(np.abs(g_t - g_expected))) <= 1.0e-11


def test_ext16_so3_killing_zero_modes_and_explicit_hessian_spectrum_at_n12() -> None:
    def explicit_riemannian_hessian(pos: np.ndarray) -> np.ndarray:
        n = pos.shape[0]
        dim = 3 * n
        h_mat = np.zeros((dim, dim), dtype=np.float64)
        eps = 1.0e-6
        for j in range(dim):
            ej = np.zeros(dim, dtype=np.float64)
            ej[j] = 1.0
            tj = _project_tangent_field(pos, ej).reshape(n, 3)
            if float(np.linalg.norm(tj)) <= 1e-15:
                continue
            _, gp = spherical_energy_and_tangent_grad(_normalize_sphere(pos + eps * tj), kappa=0.0)
            _, gm = spherical_energy_and_tangent_grad(_normalize_sphere(pos - eps * tj), kappa=0.0)
            h_mat[:, j] = _project_tangent_field(pos, (gp - gm) / (2.0 * eps))
        return 0.5 * (h_mat + h_mat.T)

    # 1. Cuboctahedron unstable symmetry saddle
    cuboct = build_exact_symmetry_saddle(12)
    h_cub = explicit_riemannian_hessian(cuboct)
    eigs_cub = np.linalg.eigvalsh(h_cub)
    lam_lanczos, _, _ = riemannian_hessian_lanczos_min_mode(cuboct, kappa=0.0, steps=16, seed=20261228)
    assert abs(lam_lanczos - float(eigs_cub[0])) <= 1.0e-4

    # 2. Regular icosahedron global minimum (21 strictly positive intrinsic vibrational modes, 12 radial + 3 so(3) = 15 zero modes)
    rng = np.random.default_rng(1616)
    icosa_init = _normalize_sphere(cuboct + 0.15 * rng.standard_normal((12, 3)))
    icosa_pos, e_icosa, _ = _riemannian_bb_descent(icosa_init, max_evals=500, kappa=0.0)
    assert abs(e_icosa - CAMBRIDGE_THOMSON_EXACT_OPTIMA[12]) <= 1.0e-9

    h_ico = explicit_riemannian_hessian(icosa_pos)
    # Check 3 so(3) Killing rotation fields xi_i = axis x r_i lie in ker(H^perp)
    for axis in np.eye(3, dtype=np.float64):
        killing = np.cross(axis[None, :], icosa_pos).ravel()
        killing /= float(np.linalg.norm(killing))
        assert float(np.linalg.norm(h_ico @ killing)) <= 1.0e-5

    eigs_ico = np.sort(np.linalg.eigvalsh(h_ico))
    assert float(np.max(np.abs(eigs_ico[:15]))) <= 1.0e-5
    assert float(eigs_ico[15]) > 0.5  # all 24 - 3 = 21 intrinsic modes strictly positive!


def test_ext17_neumaier_compensated_sum_recovers_adversarial_cancellation_and_block_invariance() -> None:
    # Separate +1e16, 1536 ones, and -1e16 across distinct 256-element blocks:
    # Naive sequential block accumulation ((1e16 + 256) + ... - 1e16) loses all 1536.0 -> 0.0,
    # whereas _neumaier_accumulate_scalar recovers 1536.0 identically!
    arr = np.zeros(2048, dtype=np.float64)
    arr[0] = 1.0e16
    arr[256:1792] = 1.0
    arr[1792] = -1.0e16
    tot, comp = _neumaier_accumulate_scalar(arr)
    assert abs((tot + comp) - 1536.0) == 0.0

    # Block-size invariance on first 240 particles of Zenodo 5000.txt
    raw_lines = load_verified_dataset("zenodo_thomson_5000").decode_utf8().splitlines()[:240]
    sub_pos = np.array([[float(x) for x in ln.split()] for ln in raw_lines], dtype=np.float64)
    e_direct, _ = spherical_energy_and_tangent_grad(sub_pos, kappa=0.0)

    # Manual chunked accumulation with odd block_size=53
    tot_b, comp_b = 0.0, 0.0
    b_sz = 53
    for i0 in range(0, 240, b_sz):
        i1 = min(240, i0 + b_sz)
        ri = sub_pos[i0:i1]
        iu, ju = np.triu_indices(i1 - i0, k=1)
        d_diag = np.linalg.norm(ri[:, None, :] - ri[None, :, :], axis=-1)[iu, ju]
        tot_b, comp_b = _neumaier_accumulate_scalar(1.0 / d_diag, tot_b, comp_b)
        for j0 in range(i1, 240, b_sz):
            j1 = min(240, j0 + b_sz)
            d_off = np.linalg.norm(ri[:, None, :] - sub_pos[j0:j1][None, :, :], axis=-1).ravel()
            tot_b, comp_b = _neumaier_accumulate_scalar(1.0 / d_off, tot_b, comp_b)
    assert abs((tot_b + comp_b) - e_direct) <= 1.0e-11


def test_ext18_kuijlaars_saff_asymptotic_scaling_laws() -> None:
    ratios = [kuijlaars_saff_asymptotic_energy(n) / (0.5 * (n ** 2)) for n in (100, 1000, 10000, 100000)]
    assert all(ratios[i] < ratios[i + 1] < 1.0 for i in range(len(ratios) - 1))
    subleading = (0.5 * (100000.0 ** 2) - kuijlaars_saff_asymptotic_energy(100000)) / (100000.0 ** 1.5)
    assert abs(subleading - 0.55230) <= 1.0e-5


def test_ext19_riemannian_bb_descent_sphere_preservation_monotonicity_and_budget_cap() -> None:
    rng = np.random.default_rng(1919)
    p_init = _normalize_sphere(rng.standard_normal((18, 3)))
    e_init, _ = spherical_energy_and_tangent_grad(p_init, kappa=2.5)
    for cap in (1, 6, 30):
        p_out, e_out, used = _riemannian_bb_descent(p_init, max_evals=cap, kappa=2.5)
        assert used <= cap
        assert e_out <= e_init + 1.0e-13
        assert float(np.max(np.abs(np.linalg.norm(p_out, axis=1) - 1.0))) <= 1.0e-14


def test_ext20_exact_closed_form_radical_energies_for_cuboctahedron_and_icosahedron() -> None:
    # Exact analytical Coulomb energy of unit-sphere cuboctahedron:
    # 24 pairs at r=1, 12 pairs at r=sqrt(2), 24 pairs at r=sqrt(3), 6 antipodal pairs at r=2
    e_cuboct_exact = 27.0 + 6.0 * np.sqrt(2.0) + 8.0 * np.sqrt(3.0)
    e_cuboct_num, _ = spherical_energy_and_tangent_grad(build_exact_symmetry_saddle(12), kappa=0.0)
    assert abs(e_cuboct_num - e_cuboct_exact) <= 1.0e-12

    # Exact analytical Coulomb energy of unit-sphere regular icosahedron:
    # 30 pairs at sqrt(2 - 2/sqrt(5)), 30 pairs at sqrt(2 + 2/sqrt(5)), 6 antipodal pairs at r=2
    s5 = np.sqrt(5.0)
    e_icosa_exact = 3.0 + 30.0 / np.sqrt(2.0 - 2.0 / s5) + 30.0 / np.sqrt(2.0 + 2.0 / s5)
    assert abs(e_icosa_exact - CAMBRIDGE_THOMSON_EXACT_OPTIMA[12]) <= 5.0e-10
    rows = run_thomson_saddle_escape_benchmark(base_seed=20261228)
    e_icosa_escaped = float(rows[0]["dualscale_hessian_probe_energy"])
    assert abs(e_icosa_escaped - e_icosa_exact) <= 1.0e-11


# ==============================================================================
# Group 4: UC3 (Chain Complexes, Rational Dual Tightness, Metamorphic & Lean 4)
# ==============================================================================


def test_ext21_parser_duplicate_edge_accumulation_self_loop_skip_and_mismatch_error() -> None:
    raw_dup = "4 3\n1 2 0.25\n2 1 0.50\n3 3 9.0\n2 3 -0.75\n3 4 1.0\n"
    cpx, fracs = parse_public_ising_or_maxcut(raw_dup, name="dup_probe", max_cycle_len=4)
    assert cpx.n_vertices == 4
    assert cpx.n_edges == 3
    assert fracs[0] == Fraction(3, 4)
    assert fracs[1] == Fraction(-3, 4)
    assert fracs[2] == Fraction(1, 1)

    with pytest.raises(ValueError, match="unique edges != declared"):
        parse_public_ising_or_maxcut("4 5\n1 2 1.0\n2 3 -1.0\n", name="bad_hdr")


def test_ext22_all_10_bcqs36_chain_complex_b1_b2_zero_and_z2_gauge_exactness() -> None:
    hodge_gnn = HodgePIGNN(d_hidden=8, weight_seed=20261228)
    rng = np.random.default_rng(2222)
    for s_idx in range(10):
        raw = load_verified_dataset(f"hf_ising_bcqs36_seed{s_idx}").decode_utf8()
        cpx, _ = parse_public_ising_or_maxcut(raw, name=f"BCQS36_{s_idx}", max_cycle_len=6)
        assert cpx.n_vertices == 36
        assert cpx.n_edges == 66
        assert cpx.n_faces >= 20
        b1 = cpx.boundary_b1()
        b2 = cpx.boundary_b2()
        assert float(np.max(np.abs(b1 @ b2))) == 0.0

        base_res = hodge_gnn.solve(cpx, n_iters=60, lr=0.14)
        gauge_s = rng.choice(np.array([-1.0, 1.0], dtype=np.float64), size=36)
        cpx_g = apply_z2_gauge(cpx, gauge_s)
        assert np.array_equal(cpx.plaquette_holonomies(), cpx_g.plaquette_holonomies())
        gauged_res = hodge_gnn.solve(cpx_g, n_iters=60, lr=0.14)
        assert abs(gauged_res.continuous_loss - base_res.continuous_loss) <= 1.0e-12


def test_ext23_bipartite_mattis_dyadic_graph_has_exact_zero_duality_gap() -> None:
    # Mattis spin-gauge graph J_{uv} = s_u * s_v * |J_{uv}| with odd & even cycles -> 0 frustration!
    rng = np.random.default_rng(2323)
    n_v = 12
    planted_s = rng.choice(np.array([-1, 1], dtype=np.int64), size=n_v)
    raw_edges = [
        (0, 1), (1, 2), (2, 0),          # triangle C3
        (2, 3), (3, 4), (4, 5), (5, 2),  # square C4
        (5, 6), (6, 7), (7, 8), (8, 5),  # square C4
        (8, 9), (9, 10), (10, 11), (11, 0), (3, 9), (1, 7),
    ]
    edges = tuple(sorted((min(u, v), max(u, v)) for u, v in raw_edges))
    j_fracs = [
        Fraction(int(planted_s[u] * planted_s[v]) * int(rng.integers(15, 120)), 128)
        for u, v in edges
    ]
    faces = extract_short_cycle_faces(n_v, edges, max_cycle_len=6)
    cpx = SignedComplex2D(
        name="Mattis_ZeroFrustration_n12",
        n_vertices=n_v,
        edges=edges,
        faces=faces,
        couplings=np.array([float(f) for f in j_fracs], dtype=np.float64),
    )
    assert np.all(cpx.plaquette_holonomies() == 1.0)

    cert = build_rational_certified_ising_bracket(cpx, j_fracs, seed=20261228)
    verdict = verify_dual_certificate(cert)
    assert verdict["status"] == "VERIFIED"
    assert len(cert["motifs"]) == 0
    neg_l1 = -float(sum(abs(f) for f in j_fracs))
    assert abs(float(cert["e_dual_float"]) - neg_l1) <= 1.0e-15
    assert abs(float(cert["e_dual_float"]) - float(cert["e_gs_exact"])) <= 1.0e-13


def test_ext24_nonplanar_k4_and_wheel6_heterogeneous_dyadic_certificates() -> None:
    # 1. Complete graph K4 with frustrated heterogeneous dyadic couplings
    k4_edges = ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))
    k4_fracs = [
        Fraction(-77, 128), Fraction(53, 128), Fraction(-115, 128),
        Fraction(89, 128), Fraction(-41, 128), Fraction(99, 128),
    ]
    k4_cpx = SignedComplex2D(
        name="Frustrated_K4",
        n_vertices=4,
        edges=k4_edges,
        faces=extract_short_cycle_faces(4, k4_edges, max_cycle_len=4),
        couplings=np.array([float(f) for f in k4_fracs], dtype=np.float64),
    )
    k4_cert = build_rational_certified_ising_bracket(k4_cpx, k4_fracs, seed=20261228)
    assert verify_dual_certificate(k4_cert)["status"] == "VERIFIED"
    assert float(k4_cert["e_dual_float"]) <= float(k4_cert["e_gs_exact"]) + 1.0e-12

    # 2. Canonical frustrated 5-spoke Wheel W6 (ferromagnetic spokes > 0, antiferromagnetic rim < 0 -> all 5 triangles frustrated!)
    w6_raw = [(0, i) for i in range(1, 6)] + [(i, (i % 5) + 1) for i in range(1, 6)]
    w6_edges = tuple(sorted((min(u, v), max(u, v)) for u, v in w6_raw))
    w6_fracs = [
        Fraction(85 + 7 * idx, 128) if e[0] == 0 else Fraction(-(35 + 5 * idx), 128)
        for idx, e in enumerate(w6_edges)
    ]
    w6_cpx = SignedComplex2D(
        name="Frustrated_W6",
        n_vertices=6,
        edges=w6_edges,
        faces=extract_short_cycle_faces(6, w6_edges, max_cycle_len=5),
        couplings=np.array([float(f) for f in w6_fracs], dtype=np.float64),
    )
    w6_cert = build_rational_certified_ising_bracket(w6_cpx, w6_fracs, seed=20261229)
    assert verify_dual_certificate(w6_cert)["status"] == "VERIFIED"
    assert len(w6_cert["motifs"]) >= 2
    assert float(w6_cert["e_dual_float"]) <= float(w6_cert["e_gs_exact"]) + 1.0e-12


def test_ext25_gset_g14_50_random_cuts_algebraic_ising_identity_and_flip_symmetry() -> None:
    g14_raw = load_verified_dataset("stanford_gset_g14").decode_utf8()
    g14_cpx, _ = parse_public_ising_or_maxcut(
        g14_raw, name="G14_check", max_cycle_len=3, negate_weights_for_maxcut=True
    )
    rng = np.random.default_rng(2525)
    for _ in range(50):
        spins = rng.choice(np.array([-1.0, 1.0], dtype=np.float64), size=g14_cpx.n_vertices)
        c_pos = maxcut_value_from_spins(g14_cpx, spins)
        c_neg = maxcut_value_from_spins(g14_cpx, -spins)
        e_ising = ising_discrete_energy(g14_cpx, spins)
        assert c_pos == c_neg
        assert abs(float(c_pos) - 0.5 * (g14_cpx.n_edges - e_ising)) <= 1.0e-9


def test_ext26_vertex_permutation_isomorphism_preserves_ground_state_and_certificate() -> None:
    raw = load_verified_dataset("hf_ising_bcqs16_seed8").decode_utf8()
    cpx, fracs = parse_public_ising_or_maxcut(raw, name="BCQS16_8_orig", max_cycle_len=6)
    e_gs_orig, _ = exact_ground_state_ising(cpx)

    rng = np.random.default_rng(2626)
    perm = rng.permutation(cpx.n_vertices)
    perm_map: dict[tuple[int, int], Fraction] = {}
    for (u, v), jf in zip(cpx.edges, fracs):
        pu, pv = int(perm[u]), int(perm[v])
        key = (pu, pv) if pu < pv else (pv, pu)
        perm_map[key] = jf
    p_edges = tuple(sorted(perm_map.keys()))
    p_fracs = [perm_map[e] for e in p_edges]
    p_cpx = SignedComplex2D(
        name="BCQS16_8_permuted",
        n_vertices=cpx.n_vertices,
        edges=p_edges,
        faces=extract_short_cycle_faces(cpx.n_vertices, p_edges, max_cycle_len=6),
        couplings=np.array([float(f) for f in p_fracs], dtype=np.float64),
    )
    e_gs_perm, _ = exact_ground_state_ising(p_cpx)
    assert abs(e_gs_orig - e_gs_perm) <= 1.0e-13

    cert_perm = build_rational_certified_ising_bracket(p_cpx, p_fracs, seed=20261236)
    assert verify_dual_certificate(cert_perm)["status"] == "VERIFIED"
    assert float(cert_perm["e_dual_float"]) <= e_gs_perm + 1.0e-12


def test_ext27_deterministic_receipt_hash_timing_invariance_and_avalanche() -> None:
    sample_a = {
        "prereg_id": "DSDL-UC-PUBLIC-01",
        "elapsed_ms": 14.2,
        "nested": [{"metric": 0.9752, "wall_seconds": 1.23, "from_cache": False}],
    }
    sample_b = {
        "nested": [{"from_cache": True, "wall_seconds": 999.9, "metric": 0.9752}],
        "elapsed_ms": 0.01,
        "prereg_id": "DSDL-UC-PUBLIC-01",
    }
    sample_c = {
        "prereg_id": "DSDL-UC-PUBLIC-01",
        "elapsed_ms": 14.2,
        "nested": [{"metric": 0.9752 + 1.0e-15, "wall_seconds": 1.23, "from_cache": False}],
    }

    def digest(obj: object) -> str:
        blob = json.dumps(
            _strip_timing_for_deterministic_hash(obj), sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        return hashlib.sha256(blob).hexdigest()

    ha = digest(sample_a)
    hb = digest(sample_b)
    hc = digest(sample_c)
    assert ha == hb
    assert ha != hc
    diff_chars = sum(1 for ca, cc in zip(ha, hc) if ca != cc)
    assert diff_chars >= 20


def test_ext28_lean4_kernel_live_bridge_on_public_bcqs16_rational_certificate() -> None:
    elan_lake = Path.home() / ".elan" / "bin" / "lake"
    lake_bin = shutil.which("lake") or (str(elan_lake) if elan_lake.is_file() else None)
    lean_dir = REPO_ROOT / "lean"
    if lake_bin is None or not (lean_dir / ".lake").is_dir():
        pytest.skip("Lean 4 toolchain / prebuilt .lake cache not present on this Python-only runner")

    # Extract tight rational dual decomposition from real Hugging Face BCQS16_seed8 (E_dual == E_gs_exact == -1621/128)
    raw = load_verified_dataset("hf_ising_bcqs16_seed8").decode_utf8()
    cpx, fracs = parse_public_ising_or_maxcut(raw, name="BCQS16_8", max_cycle_len=6)
    cert = build_rational_certified_ising_bracket(cpx, fracs, seed=20261236)
    e_dual_q = Fraction(cert["e_dual_rational"])
    e_gs_q = Fraction(int(round(float(cert["e_gs_exact"]) * 128)), 128)
    assert e_dual_q <= e_gs_q

    lean_snippet = f"""
import DualScaleOptDL

theorem wp5_bcqs16_seed8_rational_bracket :
    ({e_dual_q.numerator} / {e_dual_q.denominator} : Rat) ≤ ({e_gs_q.numerator} / {e_gs_q.denominator} : Rat) ∧
    (2 : Rat) ≤ (8 / 5 : Rat) + (8 / 5 : Rat)⁻¹ := by
  constructor
  · grind
  · exact DualScaleOptDL.DualScaleTrace.circle_dual_scale_ge_two (8 / 5 : Rat) (by grind)

#print axioms wp5_bcqs16_seed8_rational_bracket
"""
    env = os.environ.copy()
    if elan_lake.parent.is_dir():
        env["PATH"] = f"{elan_lake.parent}:{env.get('PATH', '')}"

    proc = subprocess.run(
        [lake_bin, "env", "lean", "--stdin"],
        input=lean_snippet,
        cwd=lean_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, f"Lean 4 kernel rejected WP5 bridge snippet:\n{proc.stdout}\n{proc.stderr}"
    assert "sorryAx" not in proc.stdout
    assert "wp5_bcqs16_seed8_rational_bracket" in proc.stdout
