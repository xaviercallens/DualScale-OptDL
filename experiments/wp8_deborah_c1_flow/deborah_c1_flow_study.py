"""Pre-registered WP8 W2 Jump-Geodesic Deborah Study & c1_checker-Hardened OutwardIv Probability-Flow ODE Enclosure."""

from __future__ import annotations
import hashlib, json, math, sys
from pathlib import Path
from typing import Any
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp4_frustrated_ising.certified_ising_dual import OutwardIv, _down, _up

PREREG_ID, BASE_SEED = "DSDL-WP8-DEBORAH-C1FLOW-01", 20261232

def iv_sq(x: OutwardIv) -> OutwardIv:
    a, b = x.lo * x.lo, x.hi * x.hi
    return OutwardIv(0.0 if (x.lo <= 0.0 <= x.hi) else max(0.0, _down(min(a, b))), _up(max(a, b)))

def iv_sqrt(iv: OutwardIv) -> OutwardIv:
    if iv.hi < 0.0:
        raise ValueError(f"negative interval sqrt [{iv.lo}, {iv.hi}]")
    return OutwardIv(0.0 if iv.lo <= 0.0 else _down(math.sqrt(iv.lo)), _up(math.sqrt(max(0.0, iv.hi))))

def _sym2x2_lmax_iv(s11: OutwardIv, s22: OutwardIv, s12: OutwardIv) -> OutwardIv:
    """Exact range of lambda_max([[a, c], [c, b]]) via Weyl monotonicity in (a, b, |c|)."""
    ac = s12.abs_iv()
    lo_m, lo_d = _down(0.5 * _down(s11.lo + s22.lo)), 0.5 * (s11.lo - s22.lo)
    lo_r = _down(math.sqrt(max(0.0, _down(_down(lo_d * lo_d) + _down(ac.lo * ac.lo)))))
    hi_m, hi_d = _up(0.5 * _up(s11.hi + s22.hi)), _up(0.5 * _up(abs(s11.hi - s22.hi)))
    hi_r = _up(math.sqrt(_up(_up(hi_d * hi_d) + _up(ac.hi * ac.hi))))
    return OutwardIv(_down(lo_m + lo_r), _up(hi_m + hi_r))

def _gronwall_g_up(nu_hi: float, h: float) -> float:
    if abs(nu_hi) < 1e-12:
        return _up(h * 1.0000001)
    nh = _up(nu_hi * h) if nu_hi >= 0.0 else _down(nu_hi * h)
    return _up(_up(math.expm1(nh)) / (_down(nu_hi) if nu_hi > 0.0 else _up(nu_hi)))

def build_protocol_sequence(schedule: str, k0: float, k1: float, t_tot: float, m_steps: int = 80) -> np.ndarray:
    if abs(k1 - k0) < 1e-15:
        return np.full(m_steps + 1, k0, dtype=np.float64)
    s = (np.arange(m_steps, dtype=np.float64) + 0.5) / float(m_steps)
    if schedule == "linear":
        ks = k0 + (k1 - k0) * s
    elif schedule == "fisher_rao":
        ks = k0 * ((k1 / k0) ** s)
    elif schedule == "sivak_crooks":
        ks = ((1.0 - s) * (k0 ** -0.5) + s * (k1 ** -0.5)) ** -2
    elif schedule == "schmiedl_seifert":
        w0, aq = 1.0 / math.sqrt(k0), k1 + 2.0 / t_tot
        bq = -2.0 * w0 / t_tot
        w1 = (-bq + math.sqrt(bq * bq + 4.0 * aq)) / (2.0 * aq)
        sl = (w1 - w0) / t_tot
        wt = w0 + sl * (s * t_tot)
        ks = 1.0 / (wt * wt) - sl / wt
    else:
        raise ValueError(f"unknown schedule {schedule}")
    return np.concatenate([ks, np.array([k1], dtype=np.float64)])

def exact_moment_ode_work(ks: np.ndarray, k0: float, t_tot: float, t_bath: float = 1.0) -> float:
    m_steps = len(ks) - 1
    dt, sig, work = t_tot / float(m_steps), t_bath / k0, 0.5 * float(ks[0] - k0) * (t_bath / k0)
    for m in range(m_steps):
        km = float(ks[m]); e2 = math.exp(-2.0 * km * dt)
        sig = e2 * sig + (t_bath / km) * (1.0 - e2)
        work += 0.5 * float(ks[m + 1] - km) * sig
    return work

def _antithetic_normal(rng: np.random.Generator, shape: tuple[int, ...]) -> np.ndarray:
    flat_n = int(np.prod(shape))
    q = max(1, (flat_n + 3) // 4)
    u = np.clip(rng.random(q), 1e-12, 1.0 - 1e-12)
    ra, rb = np.sqrt(-2.0 * np.log(u)), np.sqrt(-2.0 * np.log(1.0 - u))
    ta, tb = 2.0 * math.pi * rng.random(q), 2.0 * math.pi * rng.random(q)
    out = np.concatenate([ra * np.cos(ta), ra * np.sin(ta), rb * np.cos(tb), rb * np.sin(tb)])[:flat_n]
    return out.reshape(shape)

def simulate_paired_langevin_batch(schedules: dict[str, np.ndarray], k0: float, t_tot: float, n_paths: int, seed: int, t_bath: float = 1.0) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    m_steps = len(next(iter(schedules.values()))) - 1
    dt, z0, xi = t_tot / float(m_steps), _antithetic_normal(rng, (n_paths,)), _antithetic_normal(rng, (m_steps, n_paths))
    out: dict[str, np.ndarray] = {}
    for name, ks in schedules.items():
        x = math.sqrt(t_bath / k0) * z0
        w = 0.5 * float(ks[0] - k0) * (x * x)
        for m in range(m_steps):
            km = float(ks[m]); em = math.exp(-km * dt)
            x = em * x + math.sqrt(max(0.0, (t_bath / km) * (1.0 - em * em))) * xi[m]
            w = w + 0.5 * float(ks[m + 1] - km) * (x * x)
        out[name] = w
    return out

def jarzynski_free_energy(works: np.ndarray, t_bath: float = 1.0) -> float:
    sc = -works / t_bath; mx = float(np.max(sc))
    return -t_bath * (mx + math.log(float(np.mean(np.exp(sc - mx)))))

class PolynomialFlow2D:
    def __init__(self, kind: str = "double_well", t_end: float = 0.60, gamma: float = 0.35, a1: float = 0.6, a2: float = 1.1) -> None:
        self.kind, self.t_end, self.gamma, self.a1, self.a2 = kind, t_end, gamma, a1, a2

    def f_float(self, x: np.ndarray, t: float) -> np.ndarray:
        if self.kind == "ou":
            return np.array([-self.a1 * x[0], -self.a2 * x[1]], dtype=np.float64)
        s = t / self.t_end
        return np.array([(1.0 - 2.0 * s) * x[0] - s * (x[0] ** 3 + self.gamma * x[1]), (1.0 - 2.0 * s) * x[1] - s * (x[1] ** 3 + self.gamma * x[0])], dtype=np.float64)

    def jac_and_dt_float(self, x: np.ndarray, t: float) -> tuple[np.ndarray, np.ndarray]:
        if self.kind == "ou":
            return np.array([[-self.a1, 0.0], [0.0, -self.a2]]), np.zeros(2)
        s, it = t / self.t_end, 1.0 / self.t_end
        j = np.array([[1.0 - 2.0 * s - 3.0 * s * x[0] ** 2, -s * self.gamma], [-s * self.gamma, 1.0 - 2.0 * s - 3.0 * s * x[1] ** 2]], dtype=np.float64)
        dt = np.array([it * (-2.0 * x[0] - x[0] ** 3 - self.gamma * x[1]), it * (-2.0 * x[1] - x[1] ** 3 - self.gamma * x[0])], dtype=np.float64)
        return j, dt

    def f_iv(self, x1: OutwardIv, x2: OutwardIv, t_iv: OutwardIv) -> tuple[OutwardIv, OutwardIv]:
        if self.kind == "ou":
            return -OutwardIv.point(self.a1) * x1, -OutwardIv.point(self.a2) * x2
        s = t_iv / OutwardIv.point(self.t_end)
        c, g = OutwardIv.point(1.0) - OutwardIv.point(2.0) * s, OutwardIv.point(self.gamma)
        return c * x1 - s * (iv_sq(x1) * x1 + g * x2), c * x2 - s * (iv_sq(x2) * x2 + g * x1)

    def sym_jac_iv(self, x1: OutwardIv, x2: OutwardIv, t_iv: OutwardIv) -> tuple[OutwardIv, OutwardIv, OutwardIv]:
        if self.kind == "ou":
            return OutwardIv.point(-self.a1), OutwardIv.point(-self.a2), OutwardIv.point(0.0)
        s = t_iv / OutwardIv.point(self.t_end)
        b, ts = OutwardIv.point(1.0) - OutwardIv.point(2.0) * s, OutwardIv.point(3.0) * s
        return b - ts * iv_sq(x1), b - ts * iv_sq(x2), -s * OutwardIv.point(self.gamma)

def _pmul(a: list[OutwardIv], b: list[OutwardIv]) -> list[OutwardIv]:
    out = [OutwardIv.point(0.0) for _ in range(len(a) + len(b) - 1)]
    for i, ai in enumerate(a):
        for j, bj in enumerate(b):
            out[i + j] = out[i + j] + ai * bj
    return out

def _padd(a: list[OutwardIv], b: list[OutwardIv], sub: bool = False) -> list[OutwardIv]:
    n = max(len(a), len(b))
    z = OutwardIv.point(0.0)
    return [(a[i] if i < len(a) else z) - (b[i] if i < len(b) else z) if sub else (a[i] if i < len(a) else z) + (b[i] if i < len(b) else z) for i in range(n)]

def defect_poly_bound_iv(flow: PolynomialFlow2D, c0: np.ndarray, c1: np.ndarray, c2: np.ndarray, tk: float, h: float) -> tuple[OutwardIv, OutwardIv]:
    q1 = [OutwardIv.point(c0[0]), OutwardIv.point(c1[0]), OutwardIv.point(c2[0])]
    q2 = [OutwardIv.point(c0[1]), OutwardIv.point(c1[1]), OutwardIv.point(c2[1])]
    dq1, dq2 = [OutwardIv.point(c1[0]), OutwardIv.point(2.0 * c2[0])], [OutwardIv.point(c1[1]), OutwardIv.point(2.0 * c2[1])]
    if flow.kind == "ou":
        f1, f2 = [-OutwardIv.point(flow.a1) * c for c in q1], [-OutwardIv.point(flow.a2) * c for c in q2]
    else:
        it = OutwardIv.point(1.0 / flow.t_end)
        sp = [OutwardIv.point(tk) * it, it]
        lc = _padd([OutwardIv.point(1.0)], [OutwardIv.point(2.0) * c for c in sp], sub=True)
        g = OutwardIv.point(flow.gamma)
        f1 = _padd(_pmul(lc, q1), _pmul(sp, _padd(_pmul(_pmul(q1, q1), q1), [g * c for c in q2])), sub=True)
        f2 = _padd(_pmul(lc, q2), _pmul(sp, _padd(_pmul(_pmul(q2, q2), q2), [g * c for c in q1])), sub=True)
    r1, r2 = _padd(dq1, f1, sub=True), _padd(dq2, f2, sub=True)
    z, hv, hp, dc2 = OutwardIv.point(0.0), OutwardIv.point(h), OutwardIv.point(1.0), OutwardIv.point(0.0)
    for p in range(max(len(r1), len(r2))):
        rp1, rp2 = (r1[p] if p < len(r1) else z), (r2[p] if p < len(r2) else z)
        dc2 = dc2 + iv_sqrt(iv_sq(rp1) + iv_sq(rp2)) * hp
        hp = hp * hv
    mx = 0.0
    for sub_i in range(8):
        si = OutwardIv(_down(h * sub_i / 8.0), _up(h * (sub_i + 1) / 8.0))
        qx1, qx2 = q1[0] + si * (q1[1] + si * q1[2]), q2[0] + si * (q2[1] + si * q2[2])
        vx1, vx2 = dq1[0] + si * dq1[1], dq2[0] + si * dq2[1]
        fx1, fx2 = flow.f_iv(qx1, qx2, OutwardIv.point(tk) + si)
        mx = max(mx, iv_sqrt(iv_sq(vx1 - fx1) + iv_sq(vx2 - fx2)).hi)
    return dc2, OutwardIv(0.0, mx)

def produce_c1_liouville_steps(flow: PolynomialFlow2D, z0: np.ndarray, n_steps: int = 24) -> dict[str, Any]:
    h, c0, eps0 = flow.t_end / float(n_steps), np.asarray(z0, dtype=np.float64).copy(), 0.0
    ell_iv = OutwardIv.point(-math.log(2.0 * math.pi) - 0.5 * float(c0 @ c0))
    steps, half = [], OutwardIv.point(0.5)
    for k in range(n_steps):
        tk = k * h
        c1 = flow.f_float(c0, tk)
        jf, df_dt = flow.jac_and_dt_float(c0, tk)
        c2 = 0.5 * (jf @ c1 + df_dt)
        dc2, dc2c = defect_poly_bound_iv(flow, c0, c1, c2, tk, h)
        d_hi, si = _up(max(dc2.hi, dc2c.hi)), OutwardIv(0.0, h)
        q1b = OutwardIv.point(c0[0]) + si * (OutwardIv.point(c1[0]) + si * OutwardIv.point(c2[0]))
        q2b = OutwardIv.point(c0[1]) + si * (OutwardIv.point(c1[1]) + si * OutwardIv.point(c2[1]))
        rho, t_box = _up(4.0 * (eps0 + d_hi * h) + 1e-4), OutwardIv(_down(tk), _up(tk + h))
        for _ in range(2):
            u1, u2 = OutwardIv(_down(q1b.lo - rho), _up(q1b.hi + rho)), OutwardIv(_down(q2b.lo - rho), _up(q2b.hi + rho))
            s11, s22, s12 = flow.sym_jac_iv(u1, u2, t_box)
            nu_hi = _up(_sym2x2_lmax_iv(s11, s22, s12).hi)
            eps_end = _up(_up(eps0 * _up(math.exp(nu_hi * h))) + _up(d_hi * _gronwall_g_up(nu_hi, h)))
            need = max(eps0, eps_end)
            if need <= rho:
                break
            rho = _up(2.0 * need + 1e-4)
        d_ell = -(OutwardIv.point(h) * (s11 + s22))
        ell_iv = ell_iv + d_ell
        q_end = c0 + c1 * h + c2 * (h * h)
        steps.append({"tk": tk, "h": h, "c0": c0.tolist(), "c1": c1.tolist(), "c2": c2.tolist(), "eps0": eps0, "eps_end": eps_end,
                      "d_hi": d_hi, "nu_hi": nu_hi, "rho": rho, "u1": [u1.lo, u1.hi], "u2": [u2.lo, u2.hi], "delta_ell": [d_ell.lo, d_ell.hi]})
        c0, eps0 = q_end, eps_end
    return {"z0": np.asarray(z0, dtype=np.float64).tolist(), "steps": steps, "x_end_center": c0.tolist(), "eps_final": eps0, "ell_final": [ell_iv.lo, ell_iv.hi]}

def verify_c1_liouville_flow(flow: PolynomialFlow2D, cert: dict[str, Any]) -> dict[str, Any]:
    try:
        z0, half = np.asarray(cert["z0"], dtype=np.float64), OutwardIv.point(0.5)
        ell_acc = OutwardIv.point(-math.log(2.0 * math.pi) - 0.5 * float(z0 @ z0))
        prev_end: np.ndarray | None = None
        prev_eps = 0.0
        for st in cert["steps"]:
            tk, h = float(st["tk"]), float(st["h"])
            c0, c1, c2 = np.asarray(st["c0"]), np.asarray(st["c1"]), np.asarray(st["c2"])
            eps0, eps_end, d_hi, nu_hi, rho = float(st["eps0"]), float(st["eps_end"]), float(st["d_hi"]), float(st["nu_hi"]), float(st["rho"])
            u1, u2 = OutwardIv(float(st["u1"][0]), float(st["u1"][1])), OutwardIv(float(st["u2"][0]), float(st["u2"][1]))
            d_ell_cl = OutwardIv(float(st["delta_ell"][0]), float(st["delta_ell"][1]))
            if h <= 0.0 or eps0 < 0.0 or d_hi < 0.0 or rho <= 0.0:
                return {"certified": False, "code": "C0-nonpositive", "penalty_energy": 1_000_000.0}
            if (prev_end is None and float(np.linalg.norm(c0 - z0)) > eps0 + 1e-15) or (prev_end is not None and _up(float(np.linalg.norm(c0 - prev_end)) + prev_eps) > eps0 + 1e-15):
                return {"certified": False, "code": "C6-chaining-gap", "penalty_energy": 1_000_000.0}
            dc2, _ = defect_poly_bound_iv(flow, c0, c1, c2, tk, h)
            if d_hi < dc2.lo:
                return {"certified": False, "code": "C2c-defect-underestimated", "penalty_energy": 1_000_000.0}
            for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
                sv = OutwardIv.point(frac * h)
                qx1 = OutwardIv.point(c0[0]) + sv * (OutwardIv.point(c1[0]) + sv * OutwardIv.point(c2[0]))
                qx2 = OutwardIv.point(c0[1]) + sv * (OutwardIv.point(c1[1]) + sv * OutwardIv.point(c2[1]))
                vx1, vx2 = OutwardIv.point(c1[0]) + sv * OutwardIv.point(2.0 * c2[0]), OutwardIv.point(c1[1]) + sv * OutwardIv.point(2.0 * c2[1])
                fx1, fx2 = flow.f_iv(qx1, qx2, OutwardIv.point(tk) + sv)
                if iv_sqrt(iv_sq(vx1 - fx1) + iv_sq(vx2 - fx2)).lo > d_hi:
                    return {"certified": False, "code": "C2b-residual-exceeds-defect", "penalty_energy": 1_000_000.0}
            for px1, px2, pt in [(0.5 * (u1.lo + u1.hi), 0.5 * (u2.lo + u2.hi), tk + 0.5 * h), (c0[0], c0[1], tk),
                                 (c0[0] + 0.5 * h * c1[0] + 0.25 * h * h * c2[0], c0[1] + 0.5 * h * c1[1] + 0.25 * h * h * c2[1], tk + 0.5 * h),
                                 (c0[0] + h * c1[0] + h * h * c2[0], c0[1] + h * c1[1] + h * h * c2[1], tk + h)]:
                ps11, ps22, ps12 = flow.sym_jac_iv(OutwardIv.point(px1), OutwardIv.point(px2), OutwardIv.point(pt))
                if nu_hi < max(ps11.lo, ps22.lo, (half * (ps11 + ps22) + ps12.abs_iv()).lo):
                    return {"certified": False, "code": "C3b-optimistic-nu", "penalty_energy": 1_000_000.0}
            s11, s22, s12 = flow.sym_jac_iv(u1, u2, OutwardIv(_down(tk), _up(tk + h)))
            if nu_hi < _sym2x2_lmax_iv(s11, s22, s12).lo:
                return {"certified": False, "code": "C3-box-nu-underestimated", "penalty_energy": 1_000_000.0}
            si = OutwardIv(0.0, h)
            q1b = OutwardIv.point(c0[0]) + si * (OutwardIv.point(c1[0]) + si * OutwardIv.point(c2[0]))
            q2b = OutwardIv.point(c0[1]) + si * (OutwardIv.point(c1[1]) + si * OutwardIv.point(c2[1]))
            eps_own = _up(_up(eps0 * _up(math.exp(nu_hi * h))) + _up(d_hi * _gronwall_g_up(nu_hi, h)))
            if max(eps0, eps_own) > rho or _down(q1b.lo - rho) < u1.lo - 1e-15 or _up(q1b.hi + rho) > u1.hi + 1e-15 or _down(q2b.lo - rho) < u2.lo - 1e-15 or _up(q2b.hi + rho) > u2.hi + 1e-15:
                return {"certified": False, "code": "C4-tube-overflow", "penalty_energy": 1_000_000.0}
            if eps_end + 1e-16 < eps_own:
                return {"certified": False, "code": "C5-gronwall-underestimated", "penalty_energy": 1_000_000.0}
            d_ell_own = -(OutwardIv.point(h) * (s11 + s22))
            if d_ell_cl.lo > d_ell_own.lo + 1e-15 or d_ell_cl.hi < d_ell_own.hi - 1e-15:
                return {"certified": False, "code": "M6-liouville-trace-mismatch", "penalty_energy": 1_000_000.0}
            ell_acc, prev_end, prev_eps = ell_acc + d_ell_cl, c0 + c1 * h + c2 * (h * h), eps_end
        return {"certified": True, "code": "ok", "penalty_energy": 0.0, "ell_verified": [ell_acc.lo, ell_acc.hi]}
    except Exception as exc:  # noqa: BLE001
        return {"certified": False, "code": f"exception:{exc}", "penalty_energy": 1_000_000.0}

def rk4_flow_reference(flow: PolynomialFlow2D, z0: np.ndarray, n_steps: int = 400) -> tuple[np.ndarray, float]:
    h, x = flow.t_end / float(n_steps), np.asarray(z0, dtype=np.float64).copy()
    ell = -math.log(2.0 * math.pi) - 0.5 * float(x @ x)
    def rhs(xv: np.ndarray, tv: float) -> tuple[np.ndarray, float]:
        jf, _ = flow.jac_and_dt_float(xv, tv)
        return flow.f_float(xv, tv), -float(jf[0, 0] + jf[1, 1])
    for k in range(n_steps):
        tk = k * h
        k1x, k1l = rhs(x, tk); k2x, k2l = rhs(x + 0.5 * h * k1x, tk + 0.5 * h)
        k3x, k3l = rhs(x + 0.5 * h * k2x, tk + 0.5 * h); k4x, k4l = rhs(x + h * k3x, tk + h)
        x = x + (h / 6.0) * (k1x + 2.0 * k2x + 2.0 * k3x + k4x); ell += (h / 6.0) * (k1l + 2.0 * k2l + 2.0 * k3l + k4l)
    return x, ell

def run_wp8_campaign() -> dict[str, Any]:
    k0, k1, t_bath, names = 0.20, 12.80, 1.0, ("linear", "fisher_rao", "sivak_crooks", "schmiedl_seifert")
    df_exact = 0.5 * t_bath * math.log(k1 / k0)
    horizons = {"slow_de031": 8.0, "de2_ll08": 1.20, "fast_de10": 0.25, "ballistic_de62": 0.04}
    regime_stats, p_fail_fr_de2, p_fail_ss_de2, max_jarz_bias_de2, max_moment_diff = {}, 0.0, 0.0, 0.0, 0.0
    for h_idx, (h_key, t_tot) in enumerate(horizons.items()):
        seqs = {nm: build_protocol_sequence(nm, k0, k1, t_tot, m_steps=80) for nm in names}
        all_w: dict[str, list[np.ndarray]] = {nm: [] for nm in names}
        for b_idx in range(100):
            bw = simulate_paired_langevin_batch(seqs, k0, t_tot, 64, BASE_SEED + 1000 * h_idx + b_idx, t_bath)
            for nm in names: all_w[nm].append(bw[nm])
        flat_w = {nm: np.concatenate(all_w[nm]) for nm in names}
        wd = {nm: float(np.mean(flat_w[nm]) - df_exact) for nm in names}
        regime_stats[h_key] = {"t_tot": t_tot, "de_0": round(1.0 / (2.0 * k0 * t_tot), 4), "w_diss": {nm: round(v, 6) for nm, v in wd.items()},
                               "ratio_fr_over_lin": round(wd["fisher_rao"] / wd["linear"], 6), "ratio_sc_over_lin": round(wd["sivak_crooks"] / wd["linear"], 6),
                               "ratio_sc_over_fr": round(wd["sivak_crooks"] / wd["fisher_rao"], 6), "ratio_ss_over_lin": round(wd["schmiedl_seifert"] / wd["linear"], 6),
                               "ratio_ss_over_fr": round(wd["schmiedl_seifert"] / wd["fisher_rao"], 6)}
        if h_key == "de2_ll08":
            p_fail_fr_de2 = round(sum(float(np.mean(b) - df_exact) > 3.55 for b in all_w["fisher_rao"]) / 100.0, 4)
            p_fail_ss_de2 = round(sum(float(np.mean(b) - df_exact) > 3.55 for b in all_w["schmiedl_seifert"]) / 100.0, 4)
            for nm in names:
                max_jarz_bias_de2 = max(max_jarz_bias_de2, abs(jarzynski_free_energy(flat_w[nm], t_bath) - df_exact))
                max_moment_diff = max(max_moment_diff, abs(float(np.mean(flat_w[nm])) - exact_moment_ode_work(seqs[nm], k0, t_tot, t_bath)))
    dw_flow = PolynomialFlow2D("double_well", t_end=0.60, gamma=0.35)
    gh_x, gh_w = np.polynomial.hermite.hermgauss(6)
    nodes_1d, weights_1d = np.sqrt(2.0) * gh_x, gh_w / math.sqrt(math.pi)
    h3_cert_cnt, h3_viol, f_var_iv = 0, 0, OutwardIv.point(0.0)
    for i, z1 in enumerate(nodes_1d):
        for j, z2 in enumerate(nodes_1d):
            z0 = np.array([float(z1), float(z2)])
            cert = produce_c1_liouville_steps(dw_flow, z0, n_steps=24)
            h3_cert_cnt += int(verify_c1_liouville_flow(dw_flow, cert)["certified"])
            x_ref, ell_ref = rk4_flow_reference(dw_flow, z0, n_steps=400)
            xc, eps_f = np.asarray(cert["x_end_center"]), float(cert["eps_final"])
            h3_viol += int(float(np.linalg.norm(x_ref - xc)) > eps_f or not (cert["ell_final"][0] <= ell_ref <= cert["ell_final"][1]))
            x1_iv, x2_iv = OutwardIv(_down(xc[0] - eps_f), _up(xc[0] + eps_f)), OutwardIv(_down(xc[1] - eps_f), _up(xc[1] + eps_f))
            d1, d2 = iv_sq(x1_iv) - OutwardIv.point(1.0), iv_sq(x2_iv) - OutwardIv.point(1.0)
            u_iv = OutwardIv.point(0.25) * (iv_sq(d1) + iv_sq(d2)) + OutwardIv.point(0.35) * (x1_iv * x2_iv)
            f_var_iv = f_var_iv + OutwardIv.point(float(weights_1d[i] * weights_1d[j])) * (u_iv + OutwardIv(cert["ell_final"][0], cert["ell_final"][1]))
    grid = np.linspace(-6.0, 6.0, 500); dg = float(grid[1] - grid[0]); gx1, gx2 = np.meshgrid(grid, grid)
    f_exact_quad = -math.log(float(np.sum(np.exp(-(0.25 * (gx1**2 - 1.0) ** 2 + 0.25 * (gx2**2 - 1.0) ** 2 + 0.35 * gx1 * gx2)))) * dg * dg)
    ou_flow, nc1_cert, nc1_viol, nc1_max_w = PolynomialFlow2D("ou", t_end=0.80, a1=0.6, a2=1.1), 0, 0, 0.0
    for z1 in np.linspace(-2.0, 2.0, 5):
        for z2 in np.linspace(-2.0, 2.0, 5):
            z0 = np.array([float(z1), float(z2)]); cert = produce_c1_liouville_steps(ou_flow, z0, n_steps=24)
            nc1_cert += int(verify_c1_liouville_flow(ou_flow, cert)["certified"])
            x_ex, ell_ex = np.array([z0[0] * math.exp(-0.48), z0[1] * math.exp(-0.88)]), -math.log(2.0 * math.pi) - 0.5 * float(z0 @ z0) + 1.36
            xc, eps_f = np.asarray(cert["x_end_center"]), float(cert["eps_final"])
            nc1_viol += int(float(np.linalg.norm(x_ex - xc)) > eps_f or not (cert["ell_final"][0] <= ell_ex <= cert["ell_final"][1]))
            nc1_max_w = max(nc1_max_w, float(cert["ell_final"][1] - cert["ell_final"][0]))
    stat_w = simulate_paired_langevin_batch({nm: build_protocol_sequence(nm, 0.80, 0.80, 1.20, 80) for nm in names}, 0.80, 1.20, 640, BASE_SEED + 9999, t_bath)
    summary: dict[str, Any] = {
        "prereg_id": PREREG_ID, "regimes": regime_stats, "p_fail_fr_de2": p_fail_fr_de2, "p_fail_ss_de2": p_fail_ss_de2,
        "max_jarzynski_bias_de2": round(max_jarz_bias_de2, 6), "nc4_max_moment_ode_diff": round(max_moment_diff, 6),
        "h3_certified_trajectories": h3_cert_cnt, "h3_reference_violations": h3_viol, "h3_f_var_interval": [round(f_var_iv.lo, 6), round(f_var_iv.hi, 6)],
        "h3_f_exact_quadrature": round(f_exact_quad, 6), "nc1_certified": nc1_cert, "nc1_violations": nc1_viol, "nc1_max_ell_width": round(nc1_max_w, 12),
        "nc3_max_abs_work": round(max(float(np.max(np.abs(w))) for w in stat_w.values()), 12),
        "nc3_max_abs_jarzynski_df": round(max(abs(jarzynski_free_energy(w, t_bath)) for w in stat_w.values()), 12),
    }
    summary["deterministic_sha256"] = hashlib.sha256(json.dumps(summary, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return summary
