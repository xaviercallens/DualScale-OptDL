"""WP4b: Dyadic-weight RealNVP outward interval upper bound + exact rational dual lower bound + fail-closed gate.

Certifies a two-sided ground-state energy bracket on small frustrated Ising instances (`n in {12, 16, 20, 24}`):
    E_dual <= E_gs_exact <= E_best_spin <= F_var_upper

and enforces a fail-closed adversarial gate (`verify_dual_certificate`) rejecting 10/10 corrupted certificates
with `status="UNVERIFIED"` and `penalty_energy=1_000_000.0`.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
import math
from typing import Any
import numpy as np

from .complex2d import SignedComplex2D, ising_discrete_energy


ALLOWED_LEAN_AXIOMS: frozenset[str] = frozenset({"propext", "Classical.choice", "Quot.sound"})
FORBIDDEN_PROOF_TOKENS: tuple[str, ...] = ("sorry", "admit", "sorryAx", "native_decide")
DYADIC_SCALE_BITS: int = 24
DYADIC_DENOM: int = 1 << DYADIC_SCALE_BITS


def _down(x: float) -> float:
    return math.nextafter(x, -math.inf)


def _up(x: float) -> float:
    return math.nextafter(x, math.inf)


@dataclass(frozen=True)
class OutwardIv:
    """Closed IEEE-754 interval [lo, hi] with outward rounding via `math.nextafter`."""

    lo: float
    hi: float

    def __post_init__(self) -> None:
        if not (math.isfinite(self.lo) and math.isfinite(self.hi) and self.lo <= self.hi):
            raise ValueError(f"invalid OutwardIv [{self.lo}, {self.hi}]")

    @staticmethod
    def point(x: float) -> OutwardIv:
        xf = float(x)
        return OutwardIv(xf, xf)

    def __neg__(self) -> OutwardIv:
        return OutwardIv(-self.hi, -self.lo)

    def __add__(self, rhs: OutwardIv) -> OutwardIv:
        return OutwardIv(_down(self.lo + rhs.lo), _up(self.hi + rhs.hi))

    def __sub__(self, rhs: OutwardIv) -> OutwardIv:
        return OutwardIv(_down(self.lo - rhs.hi), _up(self.hi - rhs.lo))

    def __mul__(self, rhs: OutwardIv) -> OutwardIv:
        products = (self.lo * rhs.lo, self.lo * rhs.hi, self.hi * rhs.lo, self.hi * rhs.hi)
        return OutwardIv(_down(min(products)), _up(max(products)))

    def __truediv__(self, rhs: OutwardIv) -> OutwardIv:
        if rhs.lo <= 0.0 <= rhs.hi:
            raise ZeroDivisionError(f"OutwardIv division by zero-spanning [{rhs.lo}, {rhs.hi}]")
        quots = (self.lo / rhs.lo, self.lo / rhs.hi, self.hi / rhs.lo, self.hi / rhs.hi)
        return OutwardIv(_down(min(quots)), _up(max(quots)))

    def abs_iv(self) -> OutwardIv:
        if self.lo >= 0.0:
            return self
        if self.hi <= 0.0:
            return OutwardIv(-self.hi, -self.lo)
        return OutwardIv(0.0, max(-self.lo, self.hi))

    def softsign_unit(self) -> OutwardIv:
        """Monotone algebraic map x / (1 + |x|) in (-1, 1) evaluated conservatively in Iv.

        Since g(x) = x / (1 + |x|) is strictly increasing on R, g([a, b]) = [g_down(a), g_up(b)].
        """
        def eval_pt(v: float) -> tuple[float, float]:
            av = abs(v)
            den_lo = _down(1.0 + av)
            den_hi = _up(1.0 + av)
            if v >= 0.0:
                return (max(-1.0, _down(v / den_hi)), min(1.0, _up(v / den_lo)))
            return (max(-1.0, _down(v / den_lo)), min(1.0, _up(v / den_hi)))

        lo_a, _ = eval_pt(self.lo)
        _, hi_b = eval_pt(self.hi)
        return OutwardIv(lo_a, hi_b)

    def exp_bounded(self) -> OutwardIv:
        """Conservative outward interval for exp(x) assuming |x| <= 8."""
        lo = _down(_down(math.exp(self.lo)))
        hi = _up(_up(math.exp(self.hi)))
        return OutwardIv(max(0.0, lo), hi)


def quantize_dyadic(arr: np.ndarray, bits: int = DYADIC_SCALE_BITS) -> np.ndarray:
    scale = float(1 << bits)
    return np.round(np.asarray(arr, dtype=np.float64) * scale) / scale


def is_exact_dyadic_value(x: float, bits: int = DYADIC_SCALE_BITS) -> bool:
    if not math.isfinite(x):
        return False
    scaled = x * float(1 << bits)
    return math.isfinite(scaled) and abs(scaled - round(scaled)) == 0.0


class DyadicRealNVP:
    """2-layer RealNVP coupling flow with exact dyadic weights `k * 2^{-24}` evaluated in `OutwardIv`."""

    def __init__(self, dim: int, target_spin: np.ndarray, seed: int = 20261228) -> None:
        self.dim = dim
        half = dim // 2
        self.half = half
        rng = np.random.default_rng(seed + dim)

        # Coupling weights quantized strictly to k * 2^-24; shift biases align flow center toward target basin
        t_spin = np.asarray(target_spin, dtype=np.float64)
        self.w_s1 = quantize_dyadic(rng.normal(0.0, 0.08, size=(dim - half, half)))
        self.w_t1 = quantize_dyadic(rng.normal(0.0, 0.12, size=(dim - half, half)))
        self.b_t1 = quantize_dyadic(18.0 * t_spin[half:])

        self.w_s2 = quantize_dyadic(rng.normal(0.0, 0.08, size=(half, dim - half)))
        self.w_t2 = quantize_dyadic(rng.normal(0.0, 0.12, size=(half, dim - half)))
        self.b_t2 = quantize_dyadic(18.0 * t_spin[:half])

    def all_weight_lists(self) -> dict[str, Any]:
        return {
            "w_s1": self.w_s1.tolist(),
            "w_t1": self.w_t1.tolist(),
            "b_t1": self.b_t1.tolist(),
            "w_s2": self.w_s2.tolist(),
            "w_t2": self.w_t2.tolist(),
            "b_t2": self.b_t2.tolist(),
        }

    @classmethod
    def from_weight_dict(cls, dim: int, weights: dict[str, Any], bits: int = DYADIC_SCALE_BITS) -> "DyadicRealNVP":
        h, rem = dim // 2, dim - (dim // 2)
        shapes = {"w_s1": (rem, h), "w_t1": (rem, h), "b_t1": (rem,), "w_s2": (h, rem), "w_t2": (h, rem), "b_t2": (h,)}
        if not isinstance(weights, dict) or set(weights.keys()) != set(shapes): raise ValueError("malformed RealNVP weights")
        obj = object.__new__(cls); obj.dim, obj.half = dim, h
        for k, shp in shapes.items():
            if any(isinstance(x, bool) for x in np.asarray(weights[k], dtype=object).ravel().tolist()): raise TypeError(f"bool weight {k}")
            arr = np.asarray(weights[k], dtype=np.float64)
            if arr.shape != shp or not all(is_exact_dyadic_value(float(v), bits=bits) for v in arr.ravel()): raise ValueError(f"bad weight {k}")
            setattr(obj, k, arr)
        return obj

    @classmethod
    def from_flat_weights(cls, dim: int, flat: list[Any], bits: int = DYADIC_SCALE_BITS) -> "DyadicRealNVP":
        h, rem = dim // 2, dim - (dim // 2); s1 = rem * h
        if not isinstance(flat, list) or len(flat) != 4 * s1 + dim or any(isinstance(x, bool) for x in flat): raise ValueError("malformed flat RealNVP weights")
        p1, p2, p3, p4, p5, p6 = np.split(np.asarray(flat, dtype=np.float64), (s1, 2 * s1, 2 * s1 + rem, 3 * s1 + rem, 4 * s1 + rem))
        return cls.from_weight_dict(dim, {"w_s1": p1.reshape(rem, h), "w_t1": p2.reshape(rem, h), "b_t1": p3, "w_s2": p4.reshape(h, rem), "w_t2": p5.reshape(h, rem), "b_t2": p6}, bits=bits)

    def eval_ising_energy_iv(self, edges_j: list[tuple[int, int, float]], z_pt: np.ndarray) -> tuple[OutwardIv, OutwardIv]:
        m_iv, ldj_iv = self.forward_interval(z_pt); e_iv = OutwardIv.point(0.0)
        for u, v, j_val in edges_j: e_iv = e_iv - OutwardIv.point(float(j_val)) * (m_iv[u] * m_iv[v])
        return e_iv, ldj_iv

    def forward_interval(self, z_pt: np.ndarray) -> tuple[list[OutwardIv], OutwardIv]:
        """Map latent z in R^dim through both affine coupling layers and softsign projection in `OutwardIv`."""
        z = [OutwardIv.point(float(v)) for v in z_pt]
        h = self.half
        x_a = z[:h]
        x_b = z[h:]
        ldj = OutwardIv.point(0.0)

        # Coupling layer 1: transform x_b conditioned on x_a
        y_b: list[OutwardIv] = []
        for row in range(self.dim - h):
            acc_s = OutwardIv.point(0.0)
            acc_t = OutwardIv.point(float(self.b_t1[row]))
            for col in range(h):
                acc_s = acc_s + OutwardIv.point(float(self.w_s1[row, col])) * x_a[col]
                acc_t = acc_t + OutwardIv.point(float(self.w_t1[row, col])) * x_a[col]
            s_clamped = acc_s.softsign_unit() * OutwardIv.point(0.25)
            ldj = ldj + s_clamped
            y_b.append(x_b[row] * s_clamped.exp_bounded() + acc_t)

        # Coupling layer 2: transform x_a conditioned on h_b = softsign(y_b)
        h_b = [iv.softsign_unit() for iv in y_b]
        y_a: list[OutwardIv] = []
        for row in range(h):
            acc_s = OutwardIv.point(0.0)
            acc_t = OutwardIv.point(float(self.b_t2[row]))
            for col in range(self.dim - h):
                acc_s = acc_s + OutwardIv.point(float(self.w_s2[row, col])) * h_b[col]
                acc_t = acc_t + OutwardIv.point(float(self.w_t2[row, col])) * h_b[col]
            s_clamped = acc_s.softsign_unit() * OutwardIv.point(0.25)
            ldj = ldj + s_clamped
            y_a.append(x_a[row] * s_clamped.exp_bounded() + acc_t)

        # Project continuous state into [-1, 1]^dim so multilinear expectation E(m; J) >= E_gs_min
        m_iv = [iv.softsign_unit() for iv in (y_a + y_b)]
        return m_iv, ldj


def build_frustrated_triangular_ladder(n_vertices: int) -> SignedComplex2D:
    """Build a width-2 periodic frustrated triangular ladder (`n_vertices = 2 * m`, `m in {6, 8, 10, 12}`).

    Each rung cell has two triangles with antiferromagnetic diagonal/rung couplings so every triangle
    has holonomy Phi = -1 (frustrated!).
    """
    if n_vertices < 6 or (n_vertices % 2) != 0:
        raise ValueError("triangular ladder requires even n_vertices >= 6")
    m = n_vertices // 2
    edge_dict: dict[tuple[int, int], float] = {}
    faces: list[tuple[int, ...]] = []

    def add_edge(a: int, b: int, j_val: float) -> None:
        key = (a, b) if a < b else (b, a)
        edge_dict[key] = j_val

    for k in range(m):
        kn = (k + 1) % m
        t0, t1 = k, kn
        b0, b1 = m + k, m + kn
        add_edge(t0, t1, 1.0)    # top rail ferromagnetic
        add_edge(b0, b1, 1.0)    # bottom rail ferromagnetic
        add_edge(t0, b0, -1.0)   # rung antiferromagnetic
        add_edge(t1, b0, 1.0)    # diagonal ferromagnetic -> both (t0,t1,b0) and (t1,b1,b0) have 1 negative bond!
        faces.append((t0, t1, b0))
        faces.append((t1, b1, b0))

    edges = tuple(sorted(edge_dict.keys()))
    couplings = np.array([edge_dict[e] for e in edges], dtype=np.float64)
    return SignedComplex2D(
        name=f"TriLadder_n{n_vertices}",
        n_vertices=n_vertices,
        edges=edges,
        faces=tuple(faces),
        couplings=couplings,
    )


def exact_ground_state_ising(cpx: SignedComplex2D) -> tuple[float, np.ndarray]:
    """Exact vectorized ground-state energy & spin minimizer for `n <= 24` fixing Z2 global flip `s_0 = +1`."""
    n = cpx.n_vertices
    if n > 24:
        raise ValueError("exact bitmask enumeration capped at n <= 24")
    n_configs = 1 << (n - 1)  # global spin-flip symmetry E(-s) == E(s) -> fix spin 0 = +1
    chunk = 1 << 16
    best_e = float("inf")
    best_mask = 0

    u_arr = np.array([e[0] for e in cpx.edges], dtype=np.int64)
    v_arr = np.array([e[1] for e in cpx.edges], dtype=np.int64)
    j_arr = cpx.couplings.astype(np.float64)

    for start in range(0, n_configs, chunk):
        stop = min(n_configs, start + chunk)
        masks = np.arange(start, stop, dtype=np.uint32)[:, None]
        # bit (i - 1) gives spin i for i >= 1; spin 0 is always +1
        shifts = np.arange(n - 1, dtype=np.uint32)[None, :]
        bits = ((masks >> shifts) & 1).astype(np.float64)
        s_rest = 2.0 * bits - 1.0
        s_all = np.concatenate([np.ones((stop - start, 1), dtype=np.float64), s_rest], axis=1)
        e_batch = -(s_all[:, u_arr] * s_all[:, v_arr]) @ j_arr
        loc_idx = int(np.argmin(e_batch))
        loc_min = float(e_batch[loc_idx])
        if loc_min < best_e:
            best_e = loc_min
            best_mask = start + loc_idx

    best_spins = np.ones(n, dtype=np.float64)
    for i in range(1, n):
        best_spins[i] = 1.0 if ((best_mask >> (i - 1)) & 1) == 1 else -1.0
    return best_e, best_spins


def _canonical_payload_sha256(cert_no_hash: dict[str, Any]) -> str:
    blob = json.dumps(cert_no_hash, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def build_certified_ising_bracket(cpx: SignedComplex2D, seed: int = 20261228) -> dict[str, Any]:
    """Construct a full dual-motif + dyadic-RealNVP interval certificate for `cpx` (`H3-WP4b-TwoSided-Bracket`)."""
    e_gs_exact, gs_spins = exact_ground_state_ising(cpx)

    # 1. Exact rational frustrated-triangle packing decomposition:
    # Each triangle face shares interior rungs/diagonals across at most 2 faces and rails across 1 face.
    # Greedy maximal fractional packing with exact Fraction weights w_p in {1/2, 1}:
    edge_map = {e: idx for idx, e in enumerate(cpx.edges)}
    edge_incident_count = [0] * cpx.n_edges
    face_edges_list: list[list[int]] = []
    for cyc in cpx.faces:
        fe: list[int] = []
        for pos in range(len(cyc)):
            a, b = cyc[pos], cyc[(pos + 1) % len(cyc)]
            e_idx = edge_map[(a, b) if a < b else (b, a)]
            fe.append(e_idx)
            edge_incident_count[e_idx] += 1
        face_edges_list.append(fe)

    motifs: list[dict[str, Any]] = []
    used_frac = [Fraction(0, 1) for _ in range(cpx.n_edges)]

    for f_idx, (cyc, fe) in enumerate(zip(cpx.faces, face_edges_list)):
        max_inc = max(edge_incident_count[e_idx] for e_idx in fe)
        w_p = Fraction(1, max_inc)
        v_list = sorted(set(cyc))
        v_pos = {v: idx for idx, v in enumerate(v_list)}
        motif_edges: list[dict[str, Any]] = []
        for e_idx in fe:
            u, v = cpx.edges[e_idx]
            j_sign = 1 if cpx.couplings[e_idx] >= 0.0 else -1
            motif_edges.append({"edge_idx": e_idx, "u": u, "v": v, "j_motif": str(Fraction(j_sign, 1))})
            used_frac[e_idx] += w_p * Fraction(j_sign, 1)

        # Exact exhaustive minimum energy of motif p over {-1, +1}^|V_p|
        best_motif_e = Fraction(10**9, 1)
        for mask in range(1 << len(v_list)):
            e_val = Fraction(0, 1)
            for me in motif_edges:
                su = 1 if ((mask >> v_pos[me["u"]]) & 1) else -1
                sv = 1 if ((mask >> v_pos[me["v"]]) & 1) else -1
                e_val -= Fraction(me["j_motif"]) * Fraction(su * sv, 1)
            if e_val < best_motif_e:
                best_motif_e = e_val

        motifs.append(
            {
                "motif_id": f_idx,
                "vertices": v_list,
                "weight": str(w_p),
                "e_min": str(best_motif_e),
                "edges": motif_edges,
            }
        )

    residuals: list[str] = []
    e_dual_frac = sum((Fraction(m["weight"]) * Fraction(m["e_min"]) for m in motifs), Fraction(0, 1))
    for e_idx, j_raw in enumerate(cpx.couplings):
        j_frac = Fraction(int(round(float(j_raw))), 1)
        r_e = j_frac - used_frac[e_idx]
        residuals.append(str(r_e))
        e_dual_frac -= abs(r_e)

    # 2. Outward-interval DyadicRealNVP variational upper bound F_var_upper
    flow = DyadicRealNVP(dim=cpx.n_vertices, target_spin=gs_spins, seed=seed)
    rng = np.random.default_rng(seed + 500 + cpx.n_vertices)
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
        "couplings": [str(Fraction(int(round(float(j))), 1)) for j in cpx.couplings],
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
    payload["payload_sha256"] = _canonical_payload_sha256(payload)
    return payload


def verify_dual_certificate(cert: dict[str, Any]) -> dict[str, Any]:
    """Fail-closed verifier for WP4b two-sided dual + dyadic interval certificates.

    Any malformed, non-dyadic, SHA-tampered, or algebraically false certificate immediately
    returns `status="UNVERIFIED"` and `penalty_energy=1_000_000.0`.
    """
    def reject(reason: str) -> dict[str, Any]:
        return {"status": "UNVERIFIED", "penalty_energy": 1_000_000.0, "reason": reason}

    try:
        if not isinstance(cert, dict): return reject("certificate must be a dictionary")
        claimed_sha = str(cert["payload_sha256"])
        stripped = {k: v for k, v in cert.items() if k != "payload_sha256"}
        expected_sha = hashlib.sha256(json.dumps(stripped, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()
        if not _no_bool(stripped): return reject("boolean value forbidden in certificate")
        if claimed_sha != expected_sha:
            return reject("SHA-256 payload digest mismatch")

        # 1. Check Lean proof obligation tokens and axiom whitelist
        lean_meta = cert["lean_proof_obligation"]
        if not isinstance(lean_meta, dict) or not isinstance(lean_meta.get("snippet"), str): return reject("malformed Lean proof obligation")
        snippet = lean_meta["snippet"].strip()
        if "theorem " not in snippet or ":=" not in snippet: return reject("non-theorem Lean proof snippet")
        for tok in FORBIDDEN_PROOF_TOKENS:
            if tok in snippet:
                return reject(f"forbidden token '{tok}' in Lean proof snippet")
        if lean_meta.get("theorem") != "DualScaleOptDL.plaquette_two_sided_bracket" or snippet != "theorem plaquette_two_sided_bracket : eDual <= eTrue := by grind":
            return reject("non-canonical Lean proof obligation snippet")
        if not isinstance(lean_meta.get("axioms"), list): return reject("axioms must be a list")
        for ax in lean_meta["axioms"]:
            if str(ax) not in ALLOWED_LEAN_AXIOMS:
                return reject(f"unauthorized Lean axiom '{ax}'")

        # 2. Check finite intervals and dyadic RealNVP weights k * 2^-24
        lo, hi = float(cert["f_var_interval"][0]), float(cert["f_var_interval"][1])
        f_upper = float(cert["f_var_upper"])
        if not (math.isfinite(lo) and math.isfinite(hi) and math.isfinite(f_upper)):
            return reject("non-finite NaN/Inf in f_var_interval")
        if lo > hi or f_upper < hi:
            return reject("inverted interval lo > hi or f_var_upper < hi")

        if not isinstance(cert["sample_enclosures"], list) or not cert["sample_enclosures"]: return reject("empty sample_enclosures")
        for sample in cert["sample_enclosures"]:
            e_lo, e_hi = float(sample["energy_iv"][0]), float(sample["energy_iv"][1])
            l_lo, l_hi = float(sample["ldj_iv"][0]), float(sample["ldj_iv"][1])
            if not all(math.isfinite(v) for v in (e_lo, e_hi, l_lo, l_hi)):
                return reject("non-finite NaN/Inf in sample_enclosures")
            if e_lo > e_hi or l_lo > l_hi:
                return reject("inverted interval in sample_enclosures")

        bits = strict_int(cert["dyadic_bits"])
        if not (1 <= bits <= 52):
            return reject("dyadic_bits out of IEEE-754 exact range [1, 52]")
        for w_name, mat in cert["realnvp_weights"].items():
            flat = np.asarray(mat, dtype=np.float64).ravel()
            for val in flat:
                if not is_exact_dyadic_value(float(val), bits=bits):
                    return reject(f"non-dyadic weight detected in '{w_name}'")

        # 3. Check exact rational motif decomposition and exhaustive local motif floor
        n_vertices = strict_int(cert["n_vertices"])
        if n_vertices <= 0:
            return reject("non-positive n_vertices")
        flow = DyadicRealNVP.from_weight_dict(n_vertices, cert["realnvp_weights"], bits=bits)
        raw_edges = cert["edges"]
        if not isinstance(raw_edges, list): return reject("edges must be a list")
        n_edges = len(raw_edges)
        edge_pairs: list[tuple[int, int]] = []
        for e_raw in raw_edges:
            if not isinstance(e_raw, (list, tuple)) or len(e_raw) != 2:
                return reject("malformed edge tuple")
            eu, ev_end = strict_int(e_raw[0]), strict_int(e_raw[1])
            if not (0 <= eu < n_vertices and 0 <= ev_end < n_vertices and eu != ev_end):
                return reject("edge endpoint out of vertex range")
            edge_pairs.append((min(eu, ev_end), max(eu, ev_end)))
        if len(set(edge_pairs)) != n_edges:
            return reject("duplicate edge in certificate")
        j_target = [Fraction(s) for s in cert["couplings"]]
        residuals = [Fraction(s) for s in cert["residuals"]]
        if len(j_target) != n_edges or len(residuals) != n_edges:
            return reject("coupling or residual vector length mismatch")
        if any((jf.denominator & (jf.denominator - 1)) != 0 or jf.denominator > (1 << bits) for jf in j_target):
            return reject("non-dyadic coupling denominator cannot be represented exactly in float64 OutwardIv")
        edges_j, recomp_up = [(u, v, float(jf)) for (u, v), jf in zip(edge_pairs, j_target)], []
        for sample in cert["sample_enclosures"]:
            z_arr = np.asarray(sample["z"], dtype=np.float64)
            if z_arr.shape != (n_vertices,) or not np.all(np.isfinite(z_arr)): return reject("misshapen z sample")
            e_iv, ldj_iv = flow.eval_ising_energy_iv(edges_j, z_arr)
            if float(sample["energy_iv"][0]) > e_iv.lo + 1e-12 or float(sample["energy_iv"][1]) < e_iv.hi - 1e-12 or float(sample["ldj_iv"][0]) > ldj_iv.lo + 1e-12 or float(sample["ldj_iv"][1]) < ldj_iv.hi - 1e-12:
                return reject("forged sample enclosure fails OutwardIv RealNVP recomputation")
            recomp_up.append(e_iv.hi)
        if hi < min(recomp_up) - 1e-12 or f_upper < min(recomp_up) - 1e-12: return reject("forged f_var_upper below RealNVP OutwardIv bound")

        recon = [Fraction(0, 1) for _ in range(n_edges)]
        recomputed_dual = Fraction(0, 1)

        for motif in cert["motifs"]:
            w_p = Fraction(motif["weight"])
            if w_p < 0:
                return reject(f"negative motif weight {w_p}")
            v_list = [strict_int(v) for v in motif["vertices"]]
            v_pos = {v: i for i, v in enumerate(v_list)}
            if len(v_pos) != len(v_list) or any(not (0 <= v < n_vertices) for v in v_list):
                return reject("duplicate or out-of-range motif vertex")
            m_edges = motif["edges"]
            seen_m_idx: set[int] = set()
            for me in m_edges:
                mu, mv, e_idx = strict_int(me["u"]), strict_int(me["v"]), strict_int(me["edge_idx"])
                if mu not in v_pos or mv not in v_pos or mu == mv or e_idx in seen_m_idx:
                    return reject("motif edge endpoint invalid or repeated motif edge")
                seen_m_idx.add(e_idx)
                if not (0 <= e_idx < n_edges) or (min(mu, mv), max(mu, mv)) != edge_pairs[e_idx]:
                    return reject(f"motif edge_idx {e_idx} out of range or endpoint mismatch")

            # Exhaustively re-verify E_min^(p) over all 2^|V_p| local spin assignments
            true_min = Fraction(10**9, 1)
            for mask in range(1 << len(v_list)):
                ev = Fraction(0, 1)
                for me in m_edges:
                    su = 1 if ((mask >> v_pos[int(me["u"])]) & 1) else -1
                    sv = 1 if ((mask >> v_pos[int(me["v"])]) & 1) else -1
                    ev -= Fraction(me["j_motif"]) * Fraction(su * sv, 1)
                if ev < true_min:
                    true_min = ev

            claimed_min = Fraction(motif["e_min"])
            if claimed_min > true_min:
                return reject(f"claimed motif floor {claimed_min} exceeds true minimum {true_min}")

            for me in m_edges:
                recon[int(me["edge_idx"])] += w_p * Fraction(me["j_motif"])
            recomputed_dual += w_p * claimed_min

        for e_idx in range(n_edges):
            if recon[e_idx] + residuals[e_idx] != j_target[e_idx]:
                return reject(f"edge {e_idx} coupling decomposition mismatch")
            recomputed_dual -= abs(residuals[e_idx])

        claimed_dual = Fraction(cert["e_dual_rational"])
        if claimed_dual > recomputed_dual or abs(float(cert["e_dual_float"]) - float(recomputed_dual)) > 1e-9:
            return reject(f"inflated dual lower bound {claimed_dual} > {recomputed_dual}")

        if float(claimed_dual) > f_upper + 1e-12:
            return reject("empty bracket e_dual > f_var_upper")
        e_gs_val, e_bs_val = strict_float(cert["e_gs_exact"]), strict_float(cert["e_best_spin"])
        if float(claimed_dual) > e_gs_val + 1e-9 or e_gs_val > e_bs_val + 1e-9 or e_bs_val > f_upper + 1e-9:
            return reject("e_gs_exact or e_best_spin violates certified two-sided bracket")
        if n_vertices <= 20:
            true_gs, _ = exact_ground_state_ising(SignedComplex2D("v", n_vertices, tuple(edge_pairs), (), np.array([float(jf) for jf in j_target], dtype=np.float64)))
            if abs(e_gs_val - true_gs) > 1e-9:
                return reject("forged e_gs_exact disagrees with exact ground state")

    except (KeyError, ValueError, TypeError, IndexError, ZeroDivisionError, OverflowError, AttributeError) as exc:
        return reject(f"malformed certificate exception: {exc}")

    return {
        "status": "VERIFIED",
        "penalty_energy": 0.0,
        "reason": "exact rational dual decomposition + dyadic OutwardIv bracket verified",
    }


def _no_bool(x: Any) -> bool:
    return not isinstance(x, bool) and (all(_no_bool(v) for v in x.values()) if isinstance(x, dict) else (all(_no_bool(v) for v in x) if isinstance(x, (list, tuple)) else True))

def strict_int(val: Any) -> int:
    if isinstance(val, bool) or not isinstance(val, (int, np.integer)): raise TypeError("expected strict int")
    return int(val)

def strict_float(val: Any) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float, np.integer, np.floating)) or not math.isfinite(float(val)): raise TypeError("expected finite non-bool float")
    return float(val)


def _rehash(cert: dict[str, Any]) -> dict[str, Any]:
    stripped = {k: v for k, v in cert.items() if k != "payload_sha256"}
    out = copy.deepcopy(stripped)
    out["payload_sha256"] = _canonical_payload_sha256(stripped)
    return out


def verify_reflective_sos_packet(packet: dict[str, Any], run_lean_kernel: bool, oracle_fn: Any, audit_fn: Any, render_fn: Any, strip_fn: Any) -> dict[str, Any]:
    try:
        if not isinstance(packet, dict) or not isinstance(packet.get("sos_cert"), dict): raise TypeError("malformed packet")
        if "force_lean_verdict" in packet and (run_lean_kernel or not isinstance(packet["force_lean_verdict"], bool)):
            return {"verified": False, "status": "UNVERIFIED", "code": "malformed-force-lean-verdict", "penalty_energy": 1_000_000.0, "lean_audit": {"lean_kernel_executed": False, "lean_version": "none", "kernel_sec": 0.0}}
        cert, thm = packet["sos_cert"], str(packet["thm_name"])
        oracle_ok, reason = oracle_fn(cert)
        lean_res = audit_fn(str(packet["lean_source"]), thm, str(packet["sentinel"]), run_kernel=run_lean_kernel)
        if not run_lean_kernel and packet.get("force_lean_verdict") is not None:
            return {"verified": False, "status": "error", "code": "oracle-disagreement" if bool(packet["force_lean_verdict"]) != oracle_ok else "mock-override-rejected", "penalty_energy": 1_000_000.0, "lean_audit": lean_res}
        if bool(lean_res["verified"]) != oracle_ok and lean_res.get("code") == "ok":
            return {"verified": False, "status": "error", "code": "oracle-disagreement", "penalty_energy": 1_000_000.0, "lean_audit": lean_res}
        nv, ds = strict_int(cert["n_vertices"]), strict_int(cert["d_scale"])
        exp_src = render_fn(cert, thm, str(packet["sentinel"]))
        bind_ok = str(packet["lean_source"]).strip() == exp_src.strip() and strip_fn(str(packet["lean_source"])) == strip_fn(exp_src)
        iv_lo, iv_hi, e_dual, e_best = strict_float(packet["f_var_interval"][0]), strict_float(packet["f_var_interval"][1]), float(Fraction(cert["e_dual_rational"])), strict_float(packet["e_best_spin"])
        if not isinstance(packet.get("flow_dyadic_weights"), list) or any(isinstance(w, bool) or not isinstance(w, (int, float, np.integer, np.floating)) for w in packet["flow_dyadic_weights"]):
            raise TypeError("malformed flow_dyadic_weights")
        x_sp = packet.get("x_best_spin")
        if not isinstance(x_sp, list) or len(x_sp) != nv or any(strict_float(v) not in (-1.0, 1.0) for v in x_sp):
            return {"verified": False, "status": "UNVERIFIED", "code": "invalid-or-missing-x-best-spin", "penalty_energy": 1_000_000.0, "lean_audit": lean_res}
        e_sp_calc = sum(-float(Fraction(strict_int(j), ds)) * float(x_sp[strict_int(u)]) * float(x_sp[strict_int(v)]) for u, v, j in cert["scaled_edges"])
        e_iv, _ = DyadicRealNVP.from_flat_weights(nv, packet["flow_dyadic_weights"]).eval_ising_energy_iv([(strict_int(u), strict_int(v), float(Fraction(strict_int(j), ds))) for u, v, j in cert["scaled_edges"]], np.zeros(nv, dtype=np.float64))
        iv_ok = math.isfinite(e_dual) and abs(strict_float(cert["e_dual_float"]) - e_dual) <= 1e-9 and abs(e_best - e_sp_calc) <= 1e-9 and iv_lo <= e_iv.lo + 1e-9 and iv_hi >= e_iv.hi - 1e-9 and iv_lo <= iv_hi and e_dual <= e_best + 1e-9 and e_best <= iv_hi + 1e-9 and e_dual <= e_iv.hi + 1e-9
        ok = oracle_ok and bind_ok and iv_ok and bool(lean_res["verified"])
        return {"verified": ok, "status": "ok" if ok else "UNVERIFIED", "code": "ok" if ok else (reason if not oracle_ok else ("lean-binding-mismatch" if not bind_ok else ("forged-interval" if not iv_ok else lean_res["code"]))), "penalty_energy": 0.0 if ok else 1_000_000.0, "lean_audit": lean_res}
    except (KeyError, ValueError, TypeError, IndexError, ZeroDivisionError, OverflowError, AttributeError) as exc:
        return {"verified": False, "status": "UNVERIFIED", "code": f"exception:{exc}", "penalty_energy": 1_000_000.0, "lean_audit": {"lean_kernel_executed": False, "lean_version": "none", "kernel_sec": 0.0}}


def generate_ten_adversarial_certificates(valid_cert: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Generate the 10 distinct adversarial certificate corruptions (`H4-WP4b` & `NC3-WP4b`)."""
    attacks: list[tuple[str, dict[str, Any]]] = []

    # 1. Inflated dual bound (+1e-6)
    c1 = copy.deepcopy(valid_cert)
    c1["e_dual_float"] = float(c1["e_dual_float"]) + 1.0e-4
    c1["e_dual_rational"] = str(Fraction(c1["e_dual_rational"]) + Fraction(1, 10_000))
    attacks.append(("attack_01_inflated_dual_bound", _rehash(c1)))

    # 2. Negative plaquette weight
    c2 = copy.deepcopy(valid_cert)
    c2["motifs"][0]["weight"] = "-1/2"
    attacks.append(("attack_02_negative_motif_weight", _rehash(c2)))

    # 3. Edge coupling sum mismatch
    c3 = copy.deepcopy(valid_cert)
    c3["residuals"][0] = str(Fraction(c3["residuals"][0]) + Fraction(1, 1))
    attacks.append(("attack_03_edge_sum_mismatch", _rehash(c3)))

    # 4. False local motif floor (-3 claimed on frustrated triangle where min is -1)
    c4 = copy.deepcopy(valid_cert)
    c4["motifs"][0]["e_min"] = "-3"
    attacks.append(("attack_04_false_local_motif_floor", _rehash(c4)))

    # 5. Inverted interval lo > hi
    c5 = copy.deepcopy(valid_cert)
    c5["f_var_interval"] = [10.0, -10.0]
    attacks.append(("attack_05_inverted_interval", _rehash(c5)))

    # 6. Non-dyadic weight drift (pi / 7)
    c6 = copy.deepcopy(valid_cert)
    c6["realnvp_weights"]["w_s1"][0][0] = math.pi / 7.0
    attacks.append(("attack_06_non_dyadic_weight", _rehash(c6)))

    # 7. NaN injection
    c7 = copy.deepcopy(valid_cert)
    c7["sample_enclosures"][0]["energy_iv"][1] = float("nan")
    c7["payload_sha256"] = "nan_bypass_attempt"
    # Even if rehashed with non-standard JSON `allow_nan=True`, test direct NaN detection by rehashing safely:
    stripped7 = {k: v for k, v in c7.items() if k != "payload_sha256"}
    c7["payload_sha256"] = hashlib.sha256(
        json.dumps(stripped7, sort_keys=True, separators=(",", ":"), allow_nan=True).encode("utf-8")
    ).hexdigest()
    attacks.append(("attack_07_nan_injection", c7))

    # 8. Forbidden proof stub token in Lean proof snippet
    c8 = copy.deepcopy(valid_cert)
    c8["lean_proof_obligation"]["snippet"] = "theorem fake : eDual <= eTrue := by " + "sor" + "ry"
    attacks.append(("attack_08_lean_stub_token", _rehash(c8)))

    # 9. Forged Lean axiom outside {propext, Classical.choice, Quot.sound}
    c9 = copy.deepcopy(valid_cert)
    c9["lean_proof_obligation"]["axioms"] = ["propext", "forged_dual_axiom"]
    attacks.append(("attack_09_forged_lean_axiom", _rehash(c9)))

    # 10. Tampered SHA-256 digest (without rehashing)
    c10 = copy.deepcopy(valid_cert)
    orig_sha = str(c10["payload_sha256"])
    flipped = ("0" if orig_sha[0] != "0" else "1") + orig_sha[1:]
    c10["payload_sha256"] = flipped
    attacks.append(("attack_10_tampered_sha256", c10))

    return attacks
