#!/usr/bin/env python3
"""RTX 2070 (8,192 MiB) peak VRAM estimator for Qwen2.5-Coder-1.5B NF4 QLoRA + GGN-SLQ probe.

Clean-room MIT implementation matching `docs/IMPLEMENTATION_PLAN.md` §4.1.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json


@dataclass(frozen=True)
class QLoRAVramConfig:
    total_params: int = 1_543_714_304
    num_layers: int = 28
    hidden_size: int = 1_536
    intermediate_size: int = 8_960
    num_heads: int = 12
    num_kv_heads: int = 2
    vocab_size: int = 151_936
    lora_rank: int = 16
    seq_len: int = 1_024
    micro_batch: int = 2
    krylov_steps: int = 16
    hard_cap_mib: float = 6_500.0
    device_vram_mib: float = 8_192.0


@dataclass(frozen=True)
class QLoRAVramBreakdown:
    lora_trainable_params: int
    base_nf4_mib: float
    lora_and_adamw_mib: float
    checkpointed_activations_mib: float
    ggn_slq_krylov_mib: float
    cuda_context_overhead_mib: float
    estimated_peak_mib: float
    safety_margin_vs_device_mib: float
    within_hard_cap: bool


def count_lora_params(cfg: QLoRAVramConfig) -> int:
    head_dim = cfg.hidden_size // cfg.num_heads
    kv_dim = cfg.num_kv_heads * head_dim
    r = cfg.lora_rank
    per_layer = (
        r * (cfg.hidden_size + cfg.hidden_size)  # q_proj
        + r * (cfg.hidden_size + kv_dim)         # k_proj
        + r * (cfg.hidden_size + kv_dim)         # v_proj
        + r * (cfg.hidden_size + cfg.hidden_size)  # o_proj
        + 3 * r * (cfg.hidden_size + cfg.intermediate_size)  # gate, up, down
    )
    return cfg.num_layers * per_layer


def estimate_vram(cfg: QLoRAVramConfig | None = None) -> QLoRAVramBreakdown:
    cfg = cfg or QLoRAVramConfig()
    mib = float(1024 * 1024)

    # 4-bit NF4 (0.5 byte/param) + double-quant scales (~0.065 byte/param) + fp16 norms/lm_head metadata
    nf4_bytes = cfg.total_params * 0.565 + (cfg.vocab_size * cfg.hidden_size * 0.12)
    base_nf4_mib = nf4_bytes / mib

    lora_params = count_lora_params(cfg)
    # fp32 master weights (4B) + fp32 grads (4B) + AdamW m,v states (8B) = 16 bytes/trainable param
    lora_and_adamw_mib = (lora_params * 16.0) / mib

    # Gradient checkpointing stores 1 boundary activation per layer (b * L * h * 2B)
    # plus active layer forward/backward workspace (logits chunked + MLP intermediates + flash/SDPA)
    stored_boundaries = cfg.num_layers * cfg.micro_batch * cfg.seq_len * cfg.hidden_size * 2.0
    active_layer_workspace = (
        cfg.micro_batch * cfg.seq_len * (4 * cfg.intermediate_size + 6 * cfg.hidden_size) * 2.0
        + cfg.micro_batch * cfg.seq_len * cfg.vocab_size * 2.0  # fp16 logits buffer
    )
    checkpointed_activations_mib = (stored_boundaries + active_layer_workspace) / mib

    # GGN-SLQ Krylov basis restricted strictly to LoRA trainable subspace (m * d_LoRA * 4B)
    # plus JVP/VJP forward-over-reverse tangent buffer (~45% of active layer workspace)
    krylov_basis_bytes = (cfg.krylov_steps + 2) * lora_params * 4.0
    jvp_vjp_peak_bytes = 0.45 * active_layer_workspace
    ggn_slq_krylov_mib = (krylov_basis_bytes + jvp_vjp_peak_bytes) / mib

    cuda_context_overhead_mib = 420.0
    peak_mib = (
        base_nf4_mib
        + lora_and_adamw_mib
        + checkpointed_activations_mib
        + ggn_slq_krylov_mib
        + cuda_context_overhead_mib
    )
    return QLoRAVramBreakdown(
        lora_trainable_params=lora_params,
        base_nf4_mib=round(base_nf4_mib, 2),
        lora_and_adamw_mib=round(lora_and_adamw_mib, 2),
        checkpointed_activations_mib=round(checkpointed_activations_mib, 2),
        ggn_slq_krylov_mib=round(ggn_slq_krylov_mib, 2),
        cuda_context_overhead_mib=round(cuda_context_overhead_mib, 2),
        estimated_peak_mib=round(peak_mib, 2),
        safety_margin_vs_device_mib=round(cfg.device_vram_mib - peak_mib, 2),
        within_hard_cap=peak_mib <= cfg.hard_cap_mib,
    )


if __name__ == "__main__":
    report = estimate_vram()
    print(json.dumps(asdict(report), indent=2))
    if not report.within_hard_cap:
        raise SystemExit(1)
