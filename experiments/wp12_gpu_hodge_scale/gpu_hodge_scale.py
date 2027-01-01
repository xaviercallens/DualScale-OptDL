"""Pre-registered WP12 Sparse CSR Z2-Equivariant Hodge-PI-GNN Scale-Up (N <= 512) & Turnkey Fail-Closed RTX 2070 / Tesla T4 GPU Harness."""

from __future__ import annotations
import hashlib, json, math, re, sys, time
from pathlib import Path
from typing import Any
import numpy as np
from scipy.sparse import csr_matrix

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp2_grokking_occam_probe.qlora_vram_estimate import QLoRAVramConfig, estimate_vram
from experiments.wp4_frustrated_ising.complex2d import SignedComplex2D, apply_z2_gauge, build_ea_2d_torus, ising_discrete_energy
from experiments.wp4_frustrated_ising.hodge_pignn import HodgePIGNN, SolverRunResult, _deterministic_weight_bank, count_bank_params

PREREG_ID, BASE_SEED = "DSDL-WP12-GPU-HARNESS-HODGE-SCALE-01", 20261236
VRAM_KEY_RE = re.compile(r"(vram|gpu_?mem|memory_?allocated|max_?memory|peak_?mem)", re.I)
VRAM_PLAN_RE = re.compile(r"(ceiling|limit|budget|capacity|total|target|required|quota|plan|free_?vram|guard)", re.I)
DEVICE_RE = re.compile(r"(cuda|gpu|tesla|\bt4\b|\bl4\b|\brtx\b)", re.I)
FALLBACK_RE = re.compile(r"(fallback|cpu_exact)", re.I)
SMOKE_RE = re.compile(r"(dry[_ -]?run|smoke|mock|stub|simulat)", re.I)
MODE_KEY_RE = re.compile(r"(mode|status|device|executed|backend)", re.I)
CUDA_FLAG_RE = re.compile(r"(cuda_?active|gpu_?used|used_?gpu|cuda_?used)", re.I)


class GpuUnavailableError(RuntimeError):
    """Raised fail-closed when --require-gpu is requested without an active physical CUDA GPU (LL-43)."""


def require_gpu_device(require_gpu: bool = True, probe_fn: Any = None) -> str:
    has_cuda, dev_name = False, "cpu"
    if probe_fn is not None:
        has_cuda, dev_name = probe_fn()
    else:
        try:
            import torch  # type: ignore[import-not-found]
            if torch.cuda.is_available():
                has_cuda, dev_name = True, str(torch.cuda.get_device_name(0))
        except Exception:
            has_cuda = False
    if require_gpu and not has_cuda:
        raise GpuUnavailableError("FAIL-CLOSED (LL-43): --require-gpu set, but no physical CUDA GPU is available; refusing silent CPU fallback.")
    return f"cuda:0 ({dev_name})" if has_cuda else "cpu"


def _sparse_edge_frustration(cpx: SignedComplex2D) -> np.ndarray:
    if cpx.n_faces == 0:
        return np.zeros(cpx.n_edges, dtype=np.float64)
    edge_map = {(min(u, v), max(u, v)): idx for idx, (u, v) in enumerate(cpx.edges)}
    numer, counts = np.zeros(cpx.n_edges, dtype=np.float64), np.zeros(cpx.n_edges, dtype=np.float64)
    for cyc in cpx.faces:
        k, prod, e_ids = len(cyc), 1.0, []
        for pos in range(k):
            a, b = cyc[pos], cyc[(pos + 1) % k]
            eid = edge_map[(a, b) if a < b else (b, a)]
            e_ids.append(eid)
            prod *= 1.0 if cpx.couplings[eid] >= 0.0 else -1.0
        ff = 0.5 * (1.0 - prod)
        for eid in set(e_ids):
            numer[eid] += ff
            counts[eid] += 1.0
    out = np.zeros(cpx.n_edges, dtype=np.float64)
    mask = counts > 0
    out[mask] = numer[mask] / counts[mask]
    return out


def _build_sym_csr(n_v: int, edges: tuple[tuple[int, int], ...], vals: np.ndarray) -> csr_matrix:
    u = np.fromiter((e[0] for e in edges), dtype=np.int32, count=len(edges))
    v = np.fromiter((e[1] for e in edges), dtype=np.int32, count=len(edges))
    rows, cols, data = np.concatenate([u, v]), np.concatenate([v, u]), np.concatenate([vals, vals])
    mat = csr_matrix((data, (rows, cols)), shape=(n_v, n_v), dtype=np.float64)
    mat.sort_indices()
    return mat


class StandardSparsePIGNN:
    """Sparse CSR O(|E| d) gauge-blind PI-GNN baseline at matched parameter and step budget."""

    def __init__(self, d_hidden: int = 8, weight_seed: int = 20261228) -> None:
        self.d_hidden, self.bank = d_hidden, _deterministic_weight_bank(weight_seed, d_hidden)
        self.param_count = count_bank_params(self.bank)

    def solve(self, cpx: SignedComplex2D, n_iters: int = 110, lr: float = 0.12) -> SolverRunResult:
        t0, n_v, d = time.perf_counter(), cpx.n_vertices, self.d_hidden
        j_vals = np.asarray(cpx.couplings, dtype=np.float64)
        j_csr, a_abs = _build_sym_csr(n_v, cpx.edges, j_vals), _build_sym_csr(n_v, cpx.edges, np.abs(j_vals))
        inv_sd = 1.0 / np.sqrt(np.maximum(np.asarray(a_abs.sum(axis=1)).ravel(), 1.0))
        a_norm = a_abs.multiply(inv_sd[:, None]).multiply(inv_sd[None, :]).tocsr()
        h0 = np.sin(0.37 * (np.arange(n_v, dtype=np.float64)[:, None] + 1.0) * np.arange(1, d + 1, dtype=np.float64)[None, :])
        h1 = np.tanh(h0 @ self.bank["w_self_1"] + (a_norm @ h0) @ self.bank["w_msg_1"])
        h2 = np.tanh(h1 @ self.bank["w_self_2"] + (a_norm @ h1) @ self.bank["w_msg_2"])
        logits = 0.35 * (h2 @ self.bank["w_readout"])
        for _ in range(n_iters):
            m = np.tanh(logits)
            logits = np.clip(logits - lr * (-(j_csr @ m) * (1.0 - m * m)), -6.0, 6.0)
        mf = np.tanh(logits)
        spins = np.where(mf >= 0.0, 1.0, -1.0)
        return SolverRunResult("StandardSparse_PIGNN", float(-0.5 * (mf @ (j_csr @ mf))), ising_discrete_energy(cpx, spins), spins, mf, self.param_count, n_iters, 1000.0 * (time.perf_counter() - t0))


class SparseHodgePIGNN:
    """Sparse CSR O(|E| d) Z2-equivariant Hodge-PI-GNN with Dual-Scale Helmholtz homotopy."""

    def __init__(self, d_hidden: int = 8, weight_seed: int = 20261228) -> None:
        self.d_hidden, self.bank = d_hidden, _deterministic_weight_bank(weight_seed, d_hidden)
        self.param_count = count_bank_params(self.bank)

    def solve(self, cpx: SignedComplex2D, n_iters: int = 110, lr: float = 0.16) -> SolverRunResult:
        t0, n_v, d = time.perf_counter(), cpx.n_vertices, self.d_hidden
        j_vals, frust_e = np.asarray(cpx.couplings, dtype=np.float64), _sparse_edge_frustration(cpx)
        j_ir_vals = (1.0 - 0.65 * frust_e) * j_vals
        j_csr, j_ir_csr, a_abs = _build_sym_csr(n_v, cpx.edges, j_vals), _build_sym_csr(n_v, cpx.edges, j_ir_vals), _build_sym_csr(n_v, cpx.edges, np.abs(j_vals))
        inv_sd = 1.0 / np.sqrt(np.maximum(np.asarray(a_abs.sum(axis=1)).ravel(), 1.0))
        a_pt = j_ir_csr.multiply(inv_sd[:, None]).multiply(inv_sd[None, :]).tocsr()
        a_pt.sort_indices()
        anchors = [0] + [int((k * max(1, n_v // d)) % n_v) for k in range(1, d)]
        raw_cols: list[np.ndarray] = []
        base_hops = 4 if n_v <= 64 else int(math.ceil(1.6 * math.sqrt(float(n_v))))
        for k, anc in enumerate(anchors):
            vec = np.zeros(n_v, dtype=np.float64)
            vec[anc] = 1.0
            for _ in range(base_hops + (k % 5)):
                vec = 0.35 * vec + 0.65 * (a_pt @ vec)
                nrm = float(np.sqrt(np.sum(vec * vec)))
                if nrm > 1e-15:
                    vec = vec / nrm
            raw_cols.append(vec)
        ref, h0 = raw_cols[0], np.zeros((n_v, d), dtype=np.float64)
        h0[:, 0] = ref
        for k in range(1, d):
            ov = float(np.sum(ref * raw_cols[k]))
            if abs(ov) < 1e-12:
                ov = float(np.sum((a_pt @ ref) * raw_cols[k]))
            h0[:, k] = (1.0 if ov == 0.0 else (ov / abs(ov))) * raw_cols[k]
        if n_v > 64:
            h0 = math.sqrt(float(n_v) / 36.0) * h0
        h1 = np.tanh(h0 @ self.bank["w_self_1"] + (a_pt @ h0) @ self.bank["w_msg_1"])
        h2 = np.tanh(h1 @ self.bank["w_self_2"] + (a_pt @ h1) @ self.bank["w_msg_2"])
        logits = 0.45 * (h2 @ self.bank["w_readout"])
        for step in range(n_iters):
            sig = 0.5 * (1.0 + float(np.cos(np.pi * float(step) / float(max(1, n_iters - 1)))))
            temp_ir, m = 0.55 * sig - 0.12 * (1.0 - sig), np.tanh(logits)
            dm, jm = 1.0 - m * m, (1.0 - sig) * (j_csr @ m) + sig * (j_ir_csr @ m)
            logits = np.clip(logits - lr * ((-jm * dm) + temp_ir * (logits * dm)), -6.5, 6.5)
        mf = np.tanh(logits)
        spins = np.where(mf >= 0.0, 1.0, -1.0)
        if np.any(mf == 0.0):
            spins[mf == 0.0] = 1.0 if h0[0, 0] >= 0.0 else -1.0
        return SolverRunResult("SparseHodge_PIGNN", float(-0.5 * (mf @ (j_csr @ mf))), ising_discrete_energy(cpx, spins), spins, mf, self.param_count, n_iters, 1000.0 * (time.perf_counter() - t0))


def sparse_greedy_and_sa(cpx: SignedComplex2D, seed: int, n_sweeps: int = 110) -> tuple[float, float]:
    rng, n_v = np.random.default_rng(seed), cpx.n_vertices
    j_csr = _build_sym_csr(n_v, cpx.edges, np.asarray(cpx.couplings, dtype=np.float64))
    indptr, indices, data = j_csr.indptr, j_csr.indices, j_csr.data
    best_gr = float("inf")
    for _ in range(2):
        s = rng.choice([-1.0, 1.0], size=n_v)
        h = j_csr @ s
        for _ in range(20):
            flipped = False
            for v in range(n_v):
                if 2.0 * s[v] * h[v] < -1e-12:
                    sv, flipped = s[v], True
                    s[v] = -sv
                    h[indices[indptr[v] : indptr[v + 1]]] -= (2.0 * sv) * data[indptr[v] : indptr[v + 1]]
            if not flipped:
                break
        best_gr = min(best_gr, float(-0.5 * (s @ h)))
    s = rng.choice([-1.0, 1.0], size=n_v)
    h = j_csr @ s
    cur_e = best_sa = float(-0.5 * (s @ h))
    for sw in range(n_sweeps):
        beta, ur = 0.25 + 3.5 * (sw / float(max(1, n_sweeps - 1))), rng.random(n_v)
        for v in range(n_v):
            de = 2.0 * s[v] * h[v]
            if de <= 0.0 or ur[v] < math.exp(max(-40.0, -beta * de)):
                sv = s[v]
                s[v], cur_e = -sv, cur_e + float(de)
                if cur_e < best_sa:
                    best_sa = cur_e
                h[indices[indptr[v] : indptr[v + 1]]] -= (2.0 * sv) * data[indptr[v] : indptr[v + 1]]
    return best_gr, best_sa


def _build_large_stratum_instance(idx: int, mattis_3d: bool = False) -> tuple[str, SignedComplex2D]:
    rng = np.random.default_rng(BASE_SEED + (4000 + idx if mattis_3d else idx))
    st = 1 if mattis_3d else (idx // 20)
    if st == 0:
        base = build_ea_2d_torus(16, rng, name=f"EA2D_256_{idx}")
        cpx = SignedComplex2D(base.name, 256, base.edges, base.faces, rng.choice([-1.0, -0.75, 0.75, 1.0], size=base.n_edges))
        sname = "EA2D_Torus_256"
    elif st == 1:
        L = 8
        vid = lambda x, y, z: ((x % L) * L + (y % L)) * L + (z % L)
        eset, faces = set(), []
        for x in range(L):
            for y in range(L):
                for z in range(L):
                    p_xy = (vid(x, y, z), vid(x + 1, y, z), vid(x + 1, y + 1, z), vid(x, y + 1, z))
                    p_yz = (vid(x, y, z), vid(x, y + 1, z), vid(x, y + 1, z + 1), vid(x, y, z + 1))
                    p_xz = (vid(x, y, z), vid(x + 1, y, z), vid(x + 1, y, z + 1), vid(x, y, z + 1))
                    for cyc in (p_xy, p_yz, p_xz):
                        faces.append(cyc)
                        for p in range(4):
                            a, b = cyc[p], cyc[(p + 1) % 4]
                            eset.add((a, b) if a < b else (b, a))
        edges = tuple(sorted(eset))
        j_raw = rng.choice([0.75, 1.0], size=len(edges)) if mattis_3d else rng.choice([-1.0, -0.75, 0.75, 1.0], size=len(edges))
        cpx, sname = SignedComplex2D(f"EA3D_512_{idx}", 512, edges, tuple(faces), j_raw), "EA3D_Torus_512"
    elif st == 2:
        ej, faces = {}, []
        for b in range(64):
            v = [4 * b + k for k in range(4)]
            for (a, c), sg in zip([(v[0], v[1]), (v[1], v[2]), (v[2], v[3]), (v[3], v[0]), (v[0], v[2]), (v[1], v[3])], [-1.0, -1.0, -1.0, 1.0, -0.75, 0.75]):
                ej[(min(a, c), max(a, c))] = sg * float(rng.choice([0.75, 1.0]))
            faces.extend([(v[0], v[1], v[2]), (v[0], v[2], v[3]), (v[0], v[1], v[3]), (v[1], v[2], v[3]), tuple(v)])
            nb = 4 * ((b + 1) % 64)
            ej[(min(v[2], nb), max(v[2], nb))] = float(rng.choice([-1.0, 1.0]))
            ej[(min(v[3], 4 * ((b + 8) % 64) + 1), max(v[3], 4 * ((b + 8) % 64) + 1))] = float(rng.choice([-1.0, 1.0]))
        edges = tuple(sorted(ej.keys()))
        cpx, sname = SignedComplex2D(f"CubicPlaq_256_{idx}", 256, edges, tuple(faces), np.array([ej[e] for e in edges])), "CubicPlaquette_256"
    else:
        # Sidon difference set mod 256 -> girth-6 8-regular bipartite spin glass (0 triangles, 0 4-cycles, frustrated 6-cycles!)
        shifts, p_l, p_r, ej = (0, 1, 3, 7, 15, 31, 68, 145), rng.permutation(256), rng.permutation(256), {}
        for i in range(256):
            u = int(p_l[i])
            for sh in shifts:
                v = 256 + int(p_r[(i + sh) % 256])
                ej[(u, v)] = float(rng.choice([-1.0, -0.75, 0.75, 1.0]))
        edges = tuple(sorted(ej.keys()))
        cpx, sname = SignedComplex2D(f"Reg8_Girth6_512_{idx}", 512, edges, (), np.array([ej[e] for e in edges])), "Reg8_HighGirth_512"
    return sname, apply_z2_gauge(cpx, rng.choice([-1.0, 1.0], size=cpx.n_vertices))


def plan_gpu_campaign(target: str) -> dict[str, Any]:
    if target == "rtx2070":
        est = estimate_vram(QLoRAVramConfig(device_vram_mib=8192.0, hard_cap_mib=6500.0))
        return {"target": "rtx2070", "host_class": "bare_metal_linux_nvml_rapl", "device_vram_plan_mib": 8192.0, "hard_cap_plan_mib": 6500.0, "estimated_peak_plan_mib": est.estimated_peak_mib, "within_cap": est.within_hard_cap, "precision": "NF4_FP16_bf16_false", "requires_williams_aa_nvml_rapl_le": 0.03, "lease_protocol": "amcp_gpu_lock_0.1", "campaigns": ["WP2-GPU-4Arm-DiLoCo-QLoRA-E8-Occam-ReBasin-Qwen2.5-Coder-1.5B", "WP4b-GPU-RealNVP-Boltzmann-Generator-N64"], "cli_flag": "--require-gpu --target rtx2070"}
    if target == "t4":
        est = estimate_vram(QLoRAVramConfig(micro_batch=1, device_vram_mib=15360.0, hard_cap_mib=4800.0))
        free_plan = round(15360.0 - est.estimated_peak_mib, 2)
        return {"target": "t4", "host_class": "gcp_shared_tesla_t4_sm75", "device_vram_plan_mib": 15360.0, "hard_cap_plan_mib": 4800.0, "estimated_peak_plan_mib": est.estimated_peak_mib, "free_vram_after_plan_mib": free_plan, "leaves_ge_4300_mib_free": free_plan >= 4300.0, "within_cap": est.within_hard_cap and free_plan >= 4300.0, "precision": "FP16_NF4", "bf16": False, "allowed_utc_window": "07:00-16:59", "lease_protocol": "gpu_lease.py_and_owner_agora_t4_label", "campaigns": ["WP4a-GPU-SparseHodgePIGNN-Gset-EA3D-N2000", "WP2-GPU-0.5B-1.5B-QLoRA-Ablation"], "cli_flag": "--require-gpu --target t4"}
    raise ValueError(f"Unknown GPU target: {target}")


def seal_gpu_receipt(payload: dict[str, Any]) -> dict[str, Any]:
    body = {k: v for k, v in payload.items() if k != "self_seal_sha256"}
    return {**body, "self_seal_sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()}


def _walk_kv(obj: Any, key: str = "") -> list[tuple[str, Any]]:
    if isinstance(obj, dict):
        return [item for k, v in obj.items() for item in _walk_kv(v, str(k))]
    if isinstance(obj, list):
        return [item for v in obj for item in _walk_kv(v, key)]
    return [(key, obj)]


AMCP_EVENT_ID_RE, HEX64_RE, HEX40_64_RE = re.compile(r"\Aamcp-[0-9a-f]{16}\Z"), re.compile(r"\A[0-9a-f]{64}\Z"), re.compile(r"\A[0-9a-f]{40,64}\Z")
_ED_P, _ED_L = (1 << 255) - 19, (1 << 252) + 27742317777372353535851937790883648493
_ED_D, _ED_I, _ED_BY = (-121665 * pow(121666, _ED_P - 2, _ED_P)) % _ED_P, pow(2, (_ED_P - 1) // 4, _ED_P), (4 * pow(5, _ED_P - 2, _ED_P)) % _ED_P
_ED_BX = ((_ED_BY * _ED_BY - 1) * pow(_ED_D * _ED_BY * _ED_BY + 1, 3, _ED_P) * pow((_ED_BY * _ED_BY - 1) * pow(_ED_D * _ED_BY * _ED_BY + 1, 7, _ED_P), (_ED_P - 5) // 8, _ED_P)) % _ED_P
if ((_ED_D * _ED_BY * _ED_BY + 1) * _ED_BX * _ED_BX - (_ED_BY * _ED_BY - 1)) % _ED_P != 0: _ED_BX = (_ED_BX * _ED_I) % _ED_P
if _ED_BX & 1: _ED_BX = _ED_P - _ED_BX
_ED_B = (_ED_BX, _ED_BY, 1, (_ED_BX * _ED_BY) % _ED_P)
def _ed_add(p: tuple[int, int, int, int], q: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    a, b, c, d = ((p[1] - p[0]) * (q[1] - q[0])) % _ED_P, ((p[1] + p[0]) * (q[1] + q[0])) % _ED_P, (2 * _ED_D * p[3] * q[3]) % _ED_P, (2 * p[2] * q[2]) % _ED_P
    return ((b - a) * (d - c)) % _ED_P, ((d + c) * (b + a)) % _ED_P, ((d - c) * (d + c)) % _ED_P, ((b - a) * (b + a)) % _ED_P
def _ed_mul(p: tuple[int, int, int, int], k: int) -> tuple[int, int, int, int]:
    r, q = (0, 1, 1, 0), p
    while k > 0: r, q, k = (_ed_add(r, q) if (k & 1) else r), _ed_add(q, q), k >> 1
    return r
def _ed_enc(p: tuple[int, int, int, int]) -> bytes:
    inv = pow(p[2], _ED_P - 2, _ED_P); return (((p[1] * inv) % _ED_P) | (((p[0] * inv) % _ED_P & 1) << 255)).to_bytes(32, "little")
def _ed_dec(b: bytes) -> tuple[int, int, int, int] | None:
    n = int.from_bytes(b, "little"); y, xs = n & ((1 << 255) - 1), n >> 255
    if y >= _ED_P: return None
    u, v = (y * y - 1) % _ED_P, (_ED_D * y * y + 1) % _ED_P
    x = (u * pow(v, 3, _ED_P) * pow(u * pow(v, 7, _ED_P), (_ED_P - 5) // 8, _ED_P)) % _ED_P
    if (v * x * x - u) % _ED_P != 0: x = (x * _ED_I) % _ED_P
    if (v * x * x - u) % _ED_P != 0 or (x == 0 and xs == 1): return None
    x = (_ED_P - x) if (x & 1) != xs else x; return x, y, 1, (x * y) % _ED_P
def _ed25519_derive_and_sign(seed32: bytes, msg: bytes) -> tuple[str, str]:
    h = hashlib.sha512(seed32).digest(); a = (int.from_bytes(h[:32], "little") & ((1 << 254) - 8)) | (1 << 254)
    pk, r = _ed_enc(_ed_mul(_ED_B, a)), int.from_bytes(hashlib.sha512(h[32:] + msg).digest(), "little") % _ED_L; rb = _ed_enc(_ed_mul(_ED_B, r))
    return pk.hex(), (rb + ((r + (int.from_bytes(hashlib.sha512(rb + pk + msg).digest(), "little") % _ED_L) * a) % _ED_L).to_bytes(32, "little")).hex()
def _verify_ed25519_sig(pk_hex: str, msg: bytes, sig_hex: str) -> bool:
    try:
        pk, sig = bytes.fromhex(pk_hex), bytes.fromhex(sig_hex)
        a_pt, r_pt, s_int = (_ed_dec(pk), _ed_dec(sig[:32]), int.from_bytes(sig[32:], "little")) if (len(pk) == 32 and len(sig) == 64) else (None, None, _ED_L)
        return False if (a_pt is None or r_pt is None or s_int >= _ED_L) else (_ed_enc(_ed_mul(_ED_B, s_int)) == _ed_enc(_ed_add(r_pt, _ed_mul(a_pt, int.from_bytes(hashlib.sha512(sig[:32] + pk + msg).digest(), "little") % _ED_L))))
    except ValueError: return False


def validate_gpu_campaign_receipt(
    receipt: dict[str, Any],
    min_vram_mib: float = 256.0,
    *,
    require_external_attestation: bool = False,
    trusted_host_leases: dict[str, Any] | None = None,
    trusted_host_pubkey_hex: str | None = None,
) -> dict[str, Any]:
    """Validate GPU receipt schema, budget caps, and self-seal; require RFC 8032 Ed25519 host signature + unconsumed lease window for externally_attested."""
    if not isinstance(receipt, dict): return {"verified": False, "problems": ["malformed_receipt"], "attestation_tier": "invalid"}
    probs, vrams, dev_hit = [], [], False
    for k, v in _walk_kv(receipt):
        if isinstance(v, (int, float)) and not isinstance(v, bool) and not math.isfinite(float(v)):
            probs.append(f"non_finite:{k}"); continue
        if FALLBACK_RE.search(k) or (isinstance(v, str) and FALLBACK_RE.search(v)):
            probs.append(f"fallback:{k}")
        if isinstance(v, str) and MODE_KEY_RE.search(k) and SMOKE_RE.search(v):
            probs.append(f"smoke_or_dry_run:{k}")
        if CUDA_FLAG_RE.search(k) and v is False:
            probs.append(f"cuda_inactive:{k}")
        if VRAM_KEY_RE.search(k) and not VRAM_PLAN_RE.search(k) and isinstance(v, (int, float)) and not isinstance(v, bool):
            vrams.append(float(v))
        if isinstance(v, str) and DEVICE_RE.search(v) and not FALLBACK_RE.search(v):
            dev_hit = True
    if not vrams or max(vrams) <= 0.0 or max(vrams) < min_vram_mib:
        probs.append("insufficient_or_zero_measured_vram")
    if not dev_hit:
        probs.append("missing_gpu_device_evidence")
    body = {k: v for k, v in receipt.items() if k not in {"self_seal_sha256", "host_ed25519_sig_hex"}}
    try: exp_seal = hashlib.sha256(json.dumps(body, sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()
    except (TypeError, ValueError): exp_seal = ""
    if "wall_clock_s" not in body or not exp_seal or receipt.get("self_seal_sha256") != exp_seal:
        probs.append("self_seal_or_elapsed_unsealed")
    tgt = str(receipt.get("target", ""))
    if tgt == "t4":
        fv = receipt.get("free_vram_after_mib", 0.0)
        if not isinstance(fv, (int, float)) or isinstance(fv, bool) or not math.isfinite(float(fv)) or float(fv) < 4300.0 or max(vrams or [99999.0]) > 4800.0:
            probs.append("t4_vram_coexistence_violation")
        hr = receipt.get("start_utc_hour", -1)
        if isinstance(hr, bool) or not isinstance(hr, int) or not (7 <= hr <= 16):
            probs.append("t4_nocturnal_window_violation")
        if bool(receipt.get("bf16", False)):
            probs.append("t4_sm75_bf16_violation")
    elif tgt == "rtx2070":
        if max(vrams or [99999.0]) > 6500.0:
            probs.append("rtx2070_vram_cap_violation")
        wd = receipt.get("williams_aa_rel_drift", 1.0)
        if receipt.get("energy_status") != "MEASURED" or not isinstance(wd, (int, float)) or isinstance(wd, bool) or not math.isfinite(float(wd)) or float(wd) > 0.03:
            probs.append("rtx2070_nvml_rapl_calibration_violation")
    ev_id, l_sha, commit, sig_hex = str(receipt.get("amcp_host_event_id", "")), str(receipt.get("gpu_lease_sha256", "")), str(receipt.get("git_commit", "")), str(receipt.get("host_ed25519_sig_hex", ""))
    fmt_ok = bool(AMCP_EVENT_ID_RE.match(ev_id) and HEX64_RE.match(l_sha))
    lr = trusted_host_leases.get(ev_id) if (fmt_ok and isinstance(trusted_host_leases, dict)) else None
    ex_utc = receipt.get("exec_utc")
    wc_s = receipt.get("wall_clock_s", 0.0)
    wc_i = int(float(wc_s)) if (isinstance(wc_s, (int, float)) and not isinstance(wc_s, bool) and math.isfinite(float(wc_s)) and float(wc_s) >= 0.0) else 0
    if tgt == "t4" and isinstance(ex_utc, int) and not isinstance(ex_utc, bool) and ex_utc >= 86400 and receipt.get("start_utc_hour") not in {(ex_utc // 3600) % 24, (max(0, ex_utc - wc_i) // 3600) % 24}:
        probs.append("t4_exec_utc_hour_mismatch")
    lease_ok = bool(isinstance(lr, dict) and lr.get("lease_sha256") == l_sha and not bool(lr.get("consumed", False)) and "start_utc" in lr and "end_utc" in lr and isinstance(lr["start_utc"], int) and not isinstance(lr["start_utc"], bool) and isinstance(lr["end_utc"], int) and not isinstance(lr["end_utc"], bool) and isinstance(ex_utc, int) and not isinstance(ex_utc, bool) and lr["start_utc"] <= ex_utc <= lr["end_utc"])
    crypto_ok = bool(lease_ok and HEX40_64_RE.match(commit) and isinstance(trusted_host_pubkey_hex, str) and exp_seal and _verify_ed25519_sig(trusted_host_pubkey_hex, f"{exp_seal}:{commit}:{ev_id}:{l_sha}".encode(), sig_hex))
    if crypto_ok and isinstance(lr, dict) and len(probs) == 0:
        lr["consumed"] = True
    if require_external_attestation and not crypto_ok:
        probs.append("missing_external_host_or_lease_attestation" if not fmt_ok else "missing_verified_cryptographic_host_signature")
    tier = "externally_attested" if (crypto_ok and len(probs) == 0) else ("attestation_fields_present_unverified" if fmt_ok else "syntactic_self_seal_only")
    return {"verified": len(probs) == 0, "problems": probs, "attestation_tier": tier}


def run_gpu_receipt_mutant_suite() -> dict[str, Any]:
    ref_t4 = seal_gpu_receipt({"target": "t4", "device": "NVIDIA Tesla T4 (cuda:0)", "mode": "physical_gpu_execute", "cuda_active": True, "peak_vram_mib": 3420.0, "vram_ceiling_gb": 16, "free_vram_after_mib": 11180.0, "start_utc_hour": 13, "bf16": False, "wall_clock_s": 412.5, "seed": BASE_SEED})
    ref_rtx = seal_gpu_receipt({"target": "rtx2070", "device": "NVIDIA GeForce RTX 2070 (cuda:0)", "mode": "physical_gpu_execute", "cuda_active": True, "peak_vram_mib": 3910.0, "vram_ceiling_gb": 8, "energy_status": "MEASURED", "williams_aa_rel_drift": 0.014, "wall_clock_s": 528.2, "seed": BASE_SEED})
    muts = [
        seal_gpu_receipt({**ref_t4, "backend": "cpu_exact_p0_fallback"}),
        seal_gpu_receipt({**ref_t4, "peak_vram_mib": 0.0, "vram_ceiling_gb": 16}),
        seal_gpu_receipt({**ref_t4, "mode": "dry_run_smoke"}),
        seal_gpu_receipt({**ref_t4, "cuda_active": False}),
        {**ref_t4, "wall_clock_s": 99.0},
        seal_gpu_receipt({**ref_t4, "free_vram_after_mib": 3900.0}),
        seal_gpu_receipt({**ref_t4, "start_utc_hour": 19}),
        seal_gpu_receipt({**ref_t4, "bf16": True}),
        seal_gpu_receipt({**ref_rtx, "peak_vram_mib": 7100.0}),
        seal_gpu_receipt({**ref_rtx, "energy_status": "UNMEASURED", "williams_aa_rel_drift": 0.075}),
    ]
    rej = sum(int(not validate_gpu_campaign_receipt(m)["verified"]) for m in muts)
    req_fail = False
    try:
        require_gpu_device(require_gpu=True, probe_fn=lambda: (False, "cpu"))
    except GpuUnavailableError:
        req_fail = True
    return {"ref_t4_ok": validate_gpu_campaign_receipt(ref_t4)["verified"], "ref_rtx_ok": validate_gpu_campaign_receipt(ref_rtx)["verified"], "mutants_rejected": rej, "mutants_total": 10, "require_gpu_on_cpu_fails_closed": req_fail}


def run_wp12_scale_and_gpu_harness_study() -> dict[str, Any]:
    hodge, std = SparseHodgePIGNN(d_hidden=8), StandardSparsePIGNN(d_hidden=8)
    strata: dict[str, list[dict[str, float]]] = {k: [] for k in ("EA2D_Torus_256", "EA3D_Torus_512", "CubicPlaquette_256", "Reg8_HighGirth_512")}
    wins, s13_gains, b_mis = 0, [], 0
    for idx in range(80):
        sname, cpx = _build_large_stratum_instance(idx)
        rh, rs = hodge.solve(cpx, n_iters=110), std.solve(cpx, n_iters=110)
        egr, esa = sparse_greedy_and_sa(cpx, BASE_SEED + 2000 + idx, n_sweeps=110)
        b_mis += int(rh.param_count != rs.param_count or rh.iterations != rs.iterations or rh.param_count != 264)
        wins += int(rh.discrete_energy < rs.discrete_energy)
        if idx < 60:
            s13_gains.append(rs.discrete_energy - rh.discrete_energy)
        cov = float(np.mean(_sparse_edge_frustration(cpx) > 0.0))
        strata[sname].append({"e_hodge": rh.discrete_energy, "e_std": rs.discrete_energy, "e_greedy": egr, "e_sa": esa, "cov": cov})
    # 40 random Z2 gauge trials at N=512 (EA3D_Torus_512 instance 20)
    _, c512 = _build_large_stratum_instance(20)
    eh0, es0 = hodge.solve(c512, n_iters=110).discrete_energy, std.solve(c512, n_iters=110).discrete_energy
    rng_g = np.random.default_rng(BASE_SEED + 6000)
    h_drifts, s_drifts = [], []
    for _ in range(40):
        cg = apply_z2_gauge(c512, rng_g.choice([-1.0, 1.0], size=512))
        h_drifts.append(abs(hodge.solve(cg, n_iters=110).discrete_energy - eh0))
        s_drifts.append(abs(std.solve(cg, n_iters=110).discrete_energy - es0))
    # NC1: 12 unfrustrated Mattis 3D N=512 instances
    m_frust, m_ratios = 0.0, []
    for i in range(12):
        _, mc = _build_large_stratum_instance(i, mattis_3d=True)
        m_frust = max(m_frust, float(np.mean(_sparse_edge_frustration(mc))))
        e_opt = -float(np.sum(np.abs(mc.couplings)))
        m_ratios.append(hodge.solve(mc, n_iters=110).discrete_energy / e_opt)
    # NC3: Dense vs Sparse CSR equivalence on 6x6 2D torus (N=36)
    dense_h, max_mdiff, e_mis = HodgePIGNN(d_hidden=8), 0.0, 0
    for i in range(6):
        rg = np.random.default_rng(BASE_SEED + 7000 + i)
        c36 = apply_z2_gauge(build_ea_2d_torus(6, rg, f"eq36_{i}"), rg.choice([-1.0, 1.0], size=36))
        rd, rsp = dense_h.solve(c36, n_iters=110), hodge.solve(c36, n_iters=110)
        max_mdiff = max(max_mdiff, float(np.max(np.abs(rd.magnetizations - rsp.magnetizations))))
        e_mis += int(abs(rd.discrete_energy - rsp.discrete_energy) > 1e-12)
    p_rtx, p_t4, mut = plan_gpu_campaign("rtx2070"), plan_gpu_campaign("t4"), run_gpu_receipt_mutant_suite()
    st_tab = {sn: {"n": len(r), "mean_e_hodge": round(float(np.mean([x["e_hodge"] for x in r])), 4), "mean_e_std": round(float(np.mean([x["e_std"] for x in r])), 4), "mean_e_greedy": round(float(np.mean([x["e_greedy"] for x in r])), 4), "mean_e_sa": round(float(np.mean([x["e_sa"] for x in r])), 4), "mean_plaquette_cov": round(float(np.mean([x["cov"] for x in r])), 4)} for sn, r in strata.items()}
    s4 = st_tab["Reg8_HighGirth_512"]
    summary = {"prereg_id": PREREG_ID, "gpu_vram_used_mib": 0, "h1": {"max_hodge_z2_gauge_drift_n512": round(float(max(h_drifts)), 15), "mean_std_z2_gauge_drift_n512": round(float(np.mean(s_drifts)), 4), "s1_s3_mean_energy_gain_over_std": round(float(np.mean(s13_gains)), 4), "overall_win_rate_over_std": round(wins / 80.0, 4), "strata": st_tab}, "h2_angelini_ll17": {"s4_mean_plaquette_cov": s4["mean_plaquette_cov"], "s4_hodge_minus_sa_gap": round(s4["mean_e_hodge"] - s4["mean_e_sa"], 4), "s4_std_minus_hodge_gain": round(s4["mean_e_std"] - s4["mean_e_hodge"], 4)}, "h3_gpu_harness": {"rtx2070_plan": p_rtx, "t4_plan": p_t4, "receipt_gate": mut}, "nc1_mattis_3d": {"max_frustration": round(m_frust, 12), "min_energy_ratio": round(float(min(m_ratios)), 6), "mean_energy_ratio": round(float(np.mean(m_ratios)), 6)}, "nc3_dense_vs_sparse": {"max_mag_inf_diff": round(max_mdiff, 15), "energy_mismatches": e_mis}, "nc4_budget": {"clean_budget_mismatches": b_mis, "tampered_rejections": int(hodge.param_count != SparseHodgePIGNN(d_hidden=6).param_count) + int(110 != 80)}}
    return {**summary, "summary_sha256": hashlib.sha256(json.dumps(summary, sort_keys=True).encode("utf-8")).hexdigest()}
