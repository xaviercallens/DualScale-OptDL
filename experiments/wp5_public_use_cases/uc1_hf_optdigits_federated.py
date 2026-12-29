"""Use Case 1 (`UC1`): Federated Low-Rank Classification on Hugging Face `mstz/optdigits`.

Exercises Layer 1–3 (`WP2`) of DualScale-OptDL on a real public vision benchmark:
  - Dataset: UCI Optical Recognition of Handwritten Digits (`mstz/optdigits` on Hugging Face Hub,
    `3,823` images of `8x8` pixels across `10` digit classes `0..9`).
  - Architecture: 2-layer ReLU neural network with frozen orthogonal base projections (`64 -> 64 -> 10`)
    and trainable rank-8 LoRA adapters `(B1, A1)` and `(B2, A2)` (`1,616` trainable parameters).
  - Federated protocol: `M = 4` peers (`20` outer sync rounds x `20` local mini-batch SGD steps = `400`
    gradient updates per peer) communicating through rotated Conway-Sloane `E8-EF21` lattice quantization:
      1. Clean 4-peer benchmark (`5` paired seeds): compares `DualScale-SVD` (`sigma(t): 1.6 -> 0.25`)
         against `Mono-Scale` (`sigma = 0.0`) on held-out test accuracy (`600` digits) and exact
         softmax cross-entropy GGN spectrum (`lambda_max`, `0.5 * log det(G_GGN + eps I)` via SLQ).
      2. Byzantine 3+1-peer benchmark (`5` paired seeds): peer 3 transmits sign-flipped updates
         `-3.0 * delta_honest`; compares `DualScale + E8-EF21 + Local Shapley Ratchet` against
         unratcheted `Standard FedAvg LoRA`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable
import numpy as np

from experiments.wp2_grokking_occam_probe.dualscale_svd import (
    EF21E8Compressor,
    dualscale_filter_lora,
    dualscale_sigma_schedule,
)
from experiments.wp2_grokking_occam_probe.energy_meter import EnergyMeter
from experiments.wp2_grokking_occam_probe.ggn_slq_probe import (
    GGNSLQReport,
    estimate_ggn_occam_slq,
)
from experiments.wp2_grokking_occam_probe.local_shapley_energy import allocate_shapley_energy
from .dataset_loader import load_verified_dataset


@dataclass(frozen=True)
class OptdigitsSplits:
    x_train: np.ndarray  # (3000, 64)
    y_train: np.ndarray  # (3000,)
    x_val: np.ndarray    # (223, 64)
    y_val: np.ndarray    # (223,)
    x_test: np.ndarray   # (600, 64)
    y_test: np.ndarray   # (600,)
    dataset_sha256: str
    auth_env_present: bool


def load_optdigits_splits(cache_dir: Path | None = None) -> OptdigitsSplits:
    """Load, verify SHA-256, and split `mstz/optdigits` (`3000` train / `223` val / `600` test)."""
    payload = load_verified_dataset("hf_optdigits", cache_dir=cache_dir)
    lines = [ln.strip() for ln in payload.decode_utf8().splitlines() if ln.strip()]
    if len(lines) != 3823:
        raise ValueError(f"Expected 3823 rows in optdigits.data, got {len(lines)}")

    mat = np.zeros((3823, 65), dtype=np.float64)
    for idx, ln in enumerate(lines):
        parts = ln.split(",")
        if len(parts) != 65:
            raise ValueError(f"Row {idx} in optdigits.data has {len(parts)} columns (expected 65)")
        mat[idx] = [float(v) for v in parts]

    x_raw = mat[:, :64]
    y_all = mat[:, 64].astype(np.int64)

    x_tr_raw = x_raw[:3000]
    x_va_raw = x_raw[3000:3223]
    x_te_raw = x_raw[3223:3823]

    # Standardize strictly using training-split statistics (clamping low-variance border pixels >= 1.0)
    mean_tr = np.mean(x_tr_raw, axis=0, keepdims=True)
    std_tr = np.maximum(np.std(x_tr_raw, axis=0, keepdims=True), 1.0)

    return OptdigitsSplits(
        x_train=(x_tr_raw - mean_tr) / std_tr,
        y_train=y_all[:3000],
        x_val=(x_va_raw - mean_tr) / std_tr,
        y_val=y_all[3000:3223],
        x_test=(x_te_raw - mean_tr) / std_tr,
        y_test=y_all[3223:3823],
        dataset_sha256=payload.actual_sha256,
        auth_env_present=payload.auth_env_present,
    )


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=1, keepdims=True)
    exps = np.exp(shifted)
    return exps / np.sum(exps, axis=1, keepdims=True)


@dataclass
class LoRAMLPParams:
    b1: np.ndarray  # (64, r)
    a1: np.ndarray  # (r, 64)
    b2: np.ndarray  # (10, r)
    a2: np.ndarray  # (r, 64)

    def pack(self) -> np.ndarray:
        return np.concatenate([self.b1.ravel(), self.a1.ravel(), self.b2.ravel(), self.a2.ravel()])

    @staticmethod
    def unpack(vec: np.ndarray, rank: int = 8) -> LoRAMLPParams:
        n_b1 = 64 * rank
        n_a1 = rank * 64
        n_b2 = 10 * rank
        o1 = n_b1
        o2 = o1 + n_a1
        o3 = o2 + n_b2
        return LoRAMLPParams(
            b1=vec[:o1].reshape(64, rank).copy(),
            a1=vec[o1:o2].reshape(rank, 64).copy(),
            b2=vec[o2:o3].reshape(10, rank).copy(),
            a2=vec[o3:].reshape(rank, 64).copy(),
        )


def _init_base_and_lora(seed: int, rank: int = 8) -> tuple[np.ndarray, np.ndarray, LoRAMLPParams]:
    rng = np.random.default_rng(seed)
    q1, _ = np.linalg.qr(rng.standard_normal((64, 64)))
    q2, _ = np.linalg.qr(rng.standard_normal((64, 64)))
    w1_base = (0.40 * q1).astype(np.float64)
    w2_base = (0.15 * q2[:10, :]).astype(np.float64)

    # Small broken-symmetry initial LoRA factors so both B and A carry non-degenerate subspaces
    s_init = 1.0 / np.sqrt(64.0)
    params = LoRAMLPParams(
        b1=rng.normal(0.0, 0.05 * s_init, size=(64, rank)).astype(np.float64),
        a1=rng.normal(0.0, s_init, size=(rank, 64)).astype(np.float64),
        b2=rng.normal(0.0, 0.05 * s_init, size=(10, rank)).astype(np.float64),
        a2=rng.normal(0.0, s_init, size=(rank, 64)).astype(np.float64),
    )
    return w1_base, w2_base, params


def forward_loss_and_acc(
    w1_base: np.ndarray,
    w2_base: np.ndarray,
    params: LoRAMLPParams,
    x: np.ndarray,
    y: np.ndarray,
) -> tuple[float, float]:
    w1 = w1_base + (params.b1 @ params.a1)
    w2 = w2_base + (params.b2 @ params.a2)
    h1 = np.maximum(x @ w1.T, 0.0)
    logits = h1 @ w2.T
    probs = _softmax(logits)
    n = x.shape[0]
    nll = float(-np.mean(np.log(np.maximum(probs[np.arange(n), y], 1e-15))))
    acc = float(np.mean(np.argmax(probs, axis=1) == y))
    return nll, acc


def _local_sgd_steps(
    w1_base: np.ndarray,
    w2_base: np.ndarray,
    start_params: LoRAMLPParams,
    x_shard: np.ndarray,
    y_shard: np.ndarray,
    rng: np.random.Generator,
    local_steps: int = 20,
    batch_size: int = 100,
    lr: float = 0.24,
    weight_decay: float = 2.0e-4,
) -> LoRAMLPParams:
    cur = LoRAMLPParams(
        b1=start_params.b1.copy(),
        a1=start_params.a1.copy(),
        b2=start_params.b2.copy(),
        a2=start_params.a2.copy(),
    )
    n_s = x_shard.shape[0]
    for _ in range(local_steps):
        idx = rng.integers(0, n_s, size=batch_size)
        xb = x_shard[idx]
        yb = y_shard[idx]

        w1 = w1_base + (cur.b1 @ cur.a1)
        w2 = w2_base + (cur.b2 @ cur.a2)
        u1 = xb @ w1.T
        mask1 = (u1 > 0.0).astype(np.float64)
        h1 = u1 * mask1
        probs = _softmax(h1 @ w2.T)

        dz = probs
        dz[np.arange(batch_size), yb] -= 1.0
        dz /= float(batch_size)

        gw2 = dz.T @ h1
        gb2 = gw2 @ cur.a2.T + weight_decay * cur.b2
        ga2 = cur.b2.T @ gw2 + weight_decay * cur.a2

        gh1 = (dz @ w2) * mask1
        gw1 = gh1.T @ xb
        gb1 = gw1 @ cur.a1.T + weight_decay * cur.b1
        ga1 = cur.b1.T @ gw1 + weight_decay * cur.a1

        cur.b1 -= lr * gb1
        cur.a1 -= lr * ga1
        cur.b2 -= lr * gb2
        cur.a2 -= lr * ga2
    return cur


def make_mlp_lora_ggn_matvec(
    w1_base: np.ndarray,
    w2_base: np.ndarray,
    params: LoRAMLPParams,
    x_cal: np.ndarray,
    rank: int = 8,
) -> Callable[[np.ndarray], np.ndarray]:
    """Exact PSD matrix-free Generalized Gauss-Newton operator `J^T (diag(p) - p p^T) J / N`."""
    w1 = w1_base + (params.b1 @ params.a1)
    w2 = w2_base + (params.b2 @ params.a2)
    u1 = x_cal @ w1.T
    mask1 = (u1 > 0.0).astype(np.float64)
    h1 = u1 * mask1
    probs = _softmax(h1 @ w2.T)
    n_cal = float(max(x_cal.shape[0], 1))

    def matvec(vec: np.ndarray) -> np.ndarray:
        dp = LoRAMLPParams.unpack(vec, rank=rank)
        dw1 = dp.b1 @ params.a1 + params.b1 @ dp.a1
        dw2 = dp.b2 @ params.a2 + params.b2 @ dp.a2

        dh1 = (x_cal @ dw1.T) * mask1
        dz = (dh1 @ w2.T) + (h1 @ dw2.T)
        # Softmax cross-entropy output Hessian H_out(p) = diag(p) - p p^T
        hz = (probs * dz - probs * np.sum(probs * dz, axis=1, keepdims=True)) / n_cal

        gw2 = hz.T @ h1
        gb2 = gw2 @ params.a2.T
        ga2 = params.b2.T @ gw2

        gu1 = (hz @ w2) * mask1
        gw1 = gu1.T @ x_cal
        gb1 = gw1 @ params.a1.T
        ga1 = params.b1.T @ gw1
        return np.concatenate([gb1.ravel(), ga1.ravel(), gb2.ravel(), ga2.ravel()])

    return matvec


def _run_federated_arm(
    splits: OptdigitsSplits,
    seed: int,
    use_dualscale: bool,
    use_shapley_ratchet: bool,
    inject_byzantine: bool,
    rank: int = 8,
    outer_rounds: int = 20,
    local_steps: int = 20,
) -> dict[str, object]:
    w1_base, w2_base, global_params = _init_base_and_lora(seed, rank=rank)
    dim = global_params.pack().size
    rng = np.random.default_rng(seed + 1000)

    # Partition 3,000 training samples into 3 honest shards of 1,000 digits (+ 4th clean or Byzantine peer)
    perm = rng.permutation(splits.x_train.shape[0])
    shards_x = [
        splits.x_train[perm[0:1000]],
        splits.x_train[perm[1000:2000]],
        splits.x_train[perm[2000:3000]],
        splits.x_train[perm[0:1000]],
    ]
    shards_y = [
        splits.y_train[perm[0:1000]],
        splits.y_train[perm[1000:2000]],
        splits.y_train[perm[2000:3000]],
        splits.y_train[perm[0:1000]],
    ]

    compressors = [
        EF21E8Compressor(
            shape=(dim,),
            scale=0.22,
            rotation_seed=seed + 77 * m_idx,
            dynamic_rms_scale=True,
        )
        for m_idx in range(4)
    ]
    cum_raw = [np.zeros(dim, dtype=np.float64) for _ in range(4)]
    cum_quant = [np.zeros(dim, dtype=np.float64) for _ in range(4)]

    byzantine_excluded_rounds = 0
    peer_joules_proxy = [1.0, 1.0, 1.0, 1.0]  # Normalized equal-step compute units for Shapley weighting

    for r_idx in range(outer_rounds):
        g_vec = global_params.pack()
        tx_deltas: list[np.ndarray] = []
        honest_raw_deltas: list[np.ndarray] = []

        n_honest = 3 if inject_byzantine else 4
        for m_idx in range(n_honest):
            p_rng = np.random.default_rng(seed + 10_000 * r_idx + 137 * m_idx)
            loc_p = _local_sgd_steps(
                w1_base,
                w2_base,
                global_params,
                shards_x[m_idx],
                shards_y[m_idx],
                p_rng,
                local_steps=local_steps,
            )
            raw_d = loc_p.pack() - g_vec
            honest_raw_deltas.append(raw_d)
            cum_raw[m_idx] = cum_raw[m_idx] + raw_d
            new_q = compressors[m_idx].step(cum_raw[m_idx])
            tx_deltas.append(new_q - cum_quant[m_idx])
            cum_quant[m_idx] = new_q

        if inject_byzantine:
            # Peer 3 transmits an adversarial sign-flipped, amplified update
            byz_raw = -3.0 * np.mean(honest_raw_deltas, axis=0)
            cum_raw[3] = cum_raw[3] + byz_raw
            new_q = compressors[3].step(cum_raw[3])
            tx_deltas.append(new_q - cum_quant[3])
            cum_quant[3] = new_q

        if use_shapley_ratchet:
            def val_loss_for_delta(d_vec: np.ndarray) -> float:
                cand = LoRAMLPParams.unpack(g_vec + d_vec, rank=rank)
                loss_v, _ = forward_loss_and_acc(w1_base, w2_base, cand, splits.x_val, splits.y_val)
                return loss_v

            alloc = allocate_shapley_energy(
                peer_deltas=tx_deltas,
                peer_joules=peer_joules_proxy,
                val_loss_fn=val_loss_for_delta,
                seed=seed + r_idx,
            )
            if 3 in alloc.excluded_peers or alloc.weights[3] == 0.0:
                byzantine_excluded_rounds += 1
            agg_delta = np.zeros(dim, dtype=np.float64)
            for w_m, d_m in zip(alloc.weights, tx_deltas):
                agg_delta += w_m * d_m
        else:
            agg_delta = np.mean(tx_deltas, axis=0)

        updated = LoRAMLPParams.unpack(g_vec + agg_delta, rank=rank)
        if use_dualscale:
            sigma_t = dualscale_sigma_schedule(
                r_idx,
                outer_rounds,
                sigma_max=1.6,
                sigma_min=0.25,
            )
            b1_f, a1_f, _ = dualscale_filter_lora(updated.b1, updated.a1, sigma=sigma_t)
            b2_f, a2_f, _ = dualscale_filter_lora(updated.b2, updated.a2, sigma=sigma_t)
            global_params = LoRAMLPParams(b1=b1_f, a1=a1_f, b2=b2_f, a2=a2_f)
        else:
            global_params = updated

    val_loss, val_acc = forward_loss_and_acc(w1_base, w2_base, global_params, splits.x_val, splits.y_val)
    test_loss, test_acc = forward_loss_and_acc(w1_base, w2_base, global_params, splits.x_test, splits.y_test)

    ggn_mv = make_mlp_lora_ggn_matvec(w1_base, w2_base, global_params, splits.x_val, rank=rank)
    ggn_rep: GGNSLQReport = estimate_ggn_occam_slq(
        ggn_matvec=ggn_mv,
        dim=dim,
        epsilon=1.0e-3,
        num_probes=4,
        lanczos_steps=10,
        seed=seed + 555,
    )

    return {
        "seed": seed,
        "val_loss": val_loss,
        "val_acc": val_acc,
        "test_loss": test_loss,
        "test_acc": test_acc,
        "ggn_lambda_max": ggn_rep.lambda_max,
        "ggn_half_log_det": ggn_rep.half_log_det,
        "ggn_trace_est": ggn_rep.trace_est,
        "byzantine_exclusion_rate": (
            float(byzantine_excluded_rounds) / float(outer_rounds) if inject_byzantine else None
        ),
    }


def run_uc1_optdigits_benchmark(
    n_seeds: int = 5,
    base_seed: int = 20261228,
    cache_dir: Path | None = None,
) -> dict[str, object]:
    """Execute Use Case 1 (`H1-UC1-HF-Optdigits-Federated` & `NC2-UC1`) across `n_seeds` paired seeds."""
    splits = load_optdigits_splits(cache_dir=cache_dir)
    meter = EnergyMeter()

    clean_dualscale: list[dict[str, object]] = []
    clean_monoscale: list[dict[str, object]] = []
    byz_ratcheted: list[dict[str, object]] = []
    byz_unratcheted: list[dict[str, object]] = []

    def _workload() -> None:
        for s_idx in range(n_seeds):
            sd = base_seed + s_idx
            clean_dualscale.append(
                _run_federated_arm(
                    splits,
                    seed=sd,
                    use_dualscale=True,
                    use_shapley_ratchet=True,
                    inject_byzantine=False,
                )
            )
            clean_monoscale.append(
                _run_federated_arm(
                    splits,
                    seed=sd,
                    use_dualscale=False,
                    use_shapley_ratchet=True,
                    inject_byzantine=False,
                )
            )
            byz_ratcheted.append(
                _run_federated_arm(
                    splits,
                    seed=sd,
                    use_dualscale=True,
                    use_shapley_ratchet=True,
                    inject_byzantine=True,
                )
            )
            byz_unratcheted.append(
                _run_federated_arm(
                    splits,
                    seed=sd,
                    use_dualscale=False,
                    use_shapley_ratchet=False,
                    inject_byzantine=True,
                )
            )

    energy_rec = meter.measure(_workload)

    mean_acc_clean_ds = float(np.mean([float(r["test_acc"]) for r in clean_dualscale]))
    mean_acc_clean_ms = float(np.mean([float(r["test_acc"]) for r in clean_monoscale]))
    mean_lmax_ds = float(np.mean([float(r["ggn_lambda_max"]) for r in clean_dualscale]))
    mean_lmax_ms = float(np.mean([float(r["ggn_lambda_max"]) for r in clean_monoscale]))
    mean_occam_ds = float(np.mean([float(r["ggn_half_log_det"]) for r in clean_dualscale]))
    mean_occam_ms = float(np.mean([float(r["ggn_half_log_det"]) for r in clean_monoscale]))

    mean_acc_byz_ratchet = float(np.mean([float(r["test_acc"]) for r in byz_ratcheted]))
    mean_acc_byz_unratchet = float(np.mean([float(r["test_acc"]) for r in byz_unratcheted]))
    mean_byz_excl = float(np.mean([float(r["byzantine_exclusion_rate"]) for r in byz_ratcheted]))
    byz_acc_gain = mean_acc_byz_ratchet - mean_acc_byz_unratchet

    sub_acc_ok = mean_acc_clean_ds >= 0.90
    sub_ggn_ok = mean_lmax_ds < mean_lmax_ms
    sub_excl_ok = mean_byz_excl >= 0.95
    sub_gain_ok = byz_acc_gain >= 0.10
    h1_pass = bool(sub_acc_ok and sub_ggn_ok and sub_excl_ok and sub_gain_ok)

    # Diagnostic post-hoc cell (`exploratory_not_preregistered` per prereg-negative-results skill):
    # Applying Dual-Scale SVD once at consolidation (instead of compounding exp(-sigma_r^2 (k/r)^2)
    # multiplicatively 20 times on the cumulative adapter B @ A) isolates the 20x compounding cost.
    exploratory_single_envelope: list[dict[str, float]] = []
    for s_idx in range(n_seeds):
        sd = base_seed + s_idx
        w1_b, w2_b, mono_end = _init_base_and_lora(sd, rank=8)
        # Replay exact Mono-Scale seed trajectory and apply single-envelope sigma_min=0.25 at consolidation
        rng_e = np.random.default_rng(sd + 1000)
        perm_e = rng_e.permutation(splits.x_train.shape[0])
        sh_x = [splits.x_train[perm_e[0:1000]], splits.x_train[perm_e[1000:2000]], splits.x_train[perm_e[2000:3000]], splits.x_train[perm_e[0:1000]]]
        sh_y = [splits.y_train[perm_e[0:1000]], splits.y_train[perm_e[1000:2000]], splits.y_train[perm_e[2000:3000]], splits.y_train[perm_e[0:1000]]]
        dim_e = mono_end.pack().size
        comps_e = [EF21E8Compressor(shape=(dim_e,), scale=0.22, rotation_seed=sd + 77 * m_i, dynamic_rms_scale=True) for m_i in range(4)]
        c_raw = [np.zeros(dim_e, dtype=np.float64) for _ in range(4)]
        c_q = [np.zeros(dim_e, dtype=np.float64) for _ in range(4)]
        for r_i in range(20):
            gv = mono_end.pack()
            txs: list[np.ndarray] = []
            for m_i in range(4):
                lp = _local_sgd_steps(w1_b, w2_b, mono_end, sh_x[m_i], sh_y[m_i], np.random.default_rng(sd + 10_000 * r_i + 137 * m_i), local_steps=20)
                c_raw[m_i] = c_raw[m_i] + (lp.pack() - gv)
                nq = comps_e[m_i].step(c_raw[m_i])
                txs.append(nq - c_q[m_i])
                c_q[m_i] = nq
            alloc_e = allocate_shapley_energy(
                txs,
                [1.0, 1.0, 1.0, 1.0],
                lambda dv, _gv=gv, _w1=w1_b, _w2=w2_b: forward_loss_and_acc(_w1, _w2, LoRAMLPParams.unpack(_gv + dv, rank=8), splits.x_val, splits.y_val)[0],
                seed=sd + r_i,
            )
            agg_e = sum((w_m * d_m for w_m, d_m in zip(alloc_e.weights, txs)), np.zeros(dim_e, dtype=np.float64))
            mono_end = LoRAMLPParams.unpack(gv + agg_e, rank=8)
        b1_s, a1_s, _ = dualscale_filter_lora(mono_end.b1, mono_end.a1, sigma=0.25)
        b2_s, a2_s, _ = dualscale_filter_lora(mono_end.b2, mono_end.a2, sigma=0.25)
        single_p = LoRAMLPParams(b1=b1_s, a1=a1_s, b2=b2_s, a2=a2_s)
        _, acc_s = forward_loss_and_acc(w1_b, w2_b, single_p, splits.x_test, splits.y_test)
        rep_s = estimate_ggn_occam_slq(
            make_mlp_lora_ggn_matvec(w1_b, w2_b, single_p, splits.x_val, rank=8),
            dim=dim_e,
            epsilon=1.0e-3,
            num_probes=4,
            lanczos_steps=10,
            seed=sd + 555,
        )
        exploratory_single_envelope.append(
            {
                "test_acc": acc_s,
                "ggn_lambda_max": rep_s.lambda_max,
                "ggn_half_log_det": rep_s.half_log_det,
            }
        )

    return {
        "use_case": "UC1_HF_Optdigits_Federated_LoRA_E8",
        "dataset": {
            "provider": "huggingface",
            "repo": "mstz/optdigits",
            "sha256": splits.dataset_sha256,
            "auth_env_present": splits.auth_env_present,
            "n_train": int(splits.x_train.shape[0]),
            "n_val": int(splits.x_val.shape[0]),
            "n_test": int(splits.x_test.shape[0]),
        },
        "summary": {
            "n_seeds": n_seeds,
            "trainable_lora_params": 1616,
            "mean_test_acc_clean_dualscale": mean_acc_clean_ds,
            "mean_test_acc_clean_monoscale": mean_acc_clean_ms,
            "mean_ggn_lambda_max_dualscale": mean_lmax_ds,
            "mean_ggn_lambda_max_monoscale": mean_lmax_ms,
            "ggn_lambda_max_ratio_ds_over_ms": mean_lmax_ds / max(mean_lmax_ms, 1e-12),
            "mean_ggn_half_log_det_dualscale": mean_occam_ds,
            "mean_ggn_half_log_det_monoscale": mean_occam_ms,
            "mean_test_acc_byzantine_ratcheted": mean_acc_byz_ratchet,
            "mean_test_acc_byzantine_unratcheted": mean_acc_byz_unratchet,
            "byzantine_accuracy_gain": byz_acc_gain,
            "byzantine_exclusion_rate": mean_byz_excl,
            "subcriteria": {
                "clean_test_acc_ge_0_90": sub_acc_ok,
                "clean_ggn_lambda_max_lower_than_monoscale": sub_ggn_ok,
                "byzantine_exclusion_rate_ge_0_95": sub_excl_ok,
                "byzantine_accuracy_gain_ge_0_10": sub_gain_ok,
            },
            "h1_uc1_pass": h1_pass,
        },
        "exploratory_not_preregistered": {
            "note": "Post-hoc root-cause diagnostic isolating 20-round multiplicative cumulative SVD damping vs single consolidation envelope (sigma=0.25); does NOT alter pre-registered h1_uc1_pass=False verdict.",
            "single_envelope_mean_test_acc": float(np.mean([r["test_acc"] for r in exploratory_single_envelope])),
            "single_envelope_mean_ggn_lambda_max": float(np.mean([r["ggn_lambda_max"] for r in exploratory_single_envelope])),
            "single_envelope_mean_ggn_half_log_det": float(np.mean([r["ggn_half_log_det"] for r in exploratory_single_envelope])),
        },
        "energy_telemetry": {
            "status": energy_rec.status,
            "joules": energy_rec.joules,
            "wall_seconds": energy_rec.wall_seconds,
            "note": energy_rec.note,
        },
        "per_seed": {
            "clean_dualscale": clean_dualscale,
            "clean_monoscale": clean_monoscale,
            "byzantine_ratcheted": byz_ratcheted,
            "byzantine_unratcheted": byz_unratcheted,
        },
    }
