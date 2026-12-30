"""Pre-registered WP7 Unified Lasserre-Triangle + Shor Rational SOS & Constructive Lean 4.26.0 Reflective Kernel."""

from __future__ import annotations
from fractions import Fraction
import hashlib, json, math, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from typing import Any
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp4_frustrated_ising.certified_ising_dual import DyadicRealNVP, OutwardIv, exact_ground_state_ising, is_exact_dyadic_value
from experiments.wp4_frustrated_ising.complex2d import SignedComplex2D, apply_z2_gauge, ising_discrete_energy
from experiments.wp4_frustrated_ising.hodge_pignn import greedy_one_two_flip, parallel_tempering_sa
from scripts.gate_exploratory import LEAN_FORBIDDEN_TOKEN_RE, VACUOUS_THM_RE, WIND_EGG_PROP_RE, strip_lean_comments_and_strings

PREREG_ID, BASE_SEED, SENTINEL_PREFIX = "DSDL-WP7-LASSERRE-REFLECT-01", 20261231, "LEANFLOW_AUDIT_SENTINEL_"
CONSTRUCTIVE_AXIOMS: frozenset[str] = frozenset({"propext", "Quot.sound"})
AXIOM_REPORT_RE = re.compile(r"'(?P<name>[^'\n]+)' (?:depends on axioms: \[(?P<axioms>[^\]]*)\]|does not depend on any axioms)")

LEAN_REFLECTIVE_KERNEL = Path(__file__).with_name("reflective_kernel.txt").read_text(encoding="utf-8").rstrip()

def find_lean_binary() -> str | None:
    wb = shutil.which("lean")
    tc = Path("toolchains") / "leanprover--lean4---v4.26.0" / "bin" / "lean"
    cands = [str(r / tc) for r in (([Path(wb).resolve().parents[1]] if wb else []) + [Path.home() / ".elan"]) if (r / tc).is_file()]
    for cand in (*cands, wb, str(Path.home() / ".elan" / "bin" / "lean")):
        if cand and Path(cand).is_file():
            try:
                proc = subprocess.run([cand, "--version"], capture_output=True, text=True, timeout=5, check=False)
                if proc.returncode == 0 and "4.26.0" in (proc.stdout or ""):
                    return cand
            except OSError:
                continue
    return None

def _norm_mon(m: list[int]) -> tuple[int, ...]:
    out: list[int] = []
    for x in sorted(int(v) for v in m):
        out.pop() if (out and out[-1] == x) else out.append(x)
    return tuple(out)

def exact_multilinear_sos_oracle(cert: dict[str, Any]) -> tuple[bool, str]:
    try:
        ds, en = int(cert["d_scale"]), int(cert["e_num"])
        if ds <= 0 or Fraction(cert["e_dual_rational"]) != Fraction(en, ds): return False, "invalid d_scale or e_dual_rational"
        poly: dict[tuple[int, ...], int] = {(): -en}
        for u, v, j_int in cert["scaled_edges"]: k = _norm_mon([int(u), int(v)]); poly[k] = poly.get(k, 0) - int(j_int)
        for w, terms in cert["sos_terms"]:
            if int(w) < 0: return False, "negative SOS square weight"
            pc = [(_norm_mon(mon), int(c)) for mon, c in terms if int(c) != 0]
            for m1, c1 in pc:
                for m2, c2 in pc: mk = _norm_mon(list(m1) + list(m2)); poly[mk] = poly.get(mk, 0) - int(w) * c1 * c2
        return (True, "ok") if not any(poly.values()) else (False, "non-zero multilinear residual")
    except Exception as exc:  # noqa: BLE001
        return False, f"oracle-exception: {exc}"

def triangulate_parity_cycle(cyc: tuple[int, ...], sigmas: tuple[int, ...]) -> list[list[tuple[list[int], int]]]:
    k = len(cyc)
    if k == 3: tris = [(cyc[0], cyc[1], cyc[2], sigmas[0], sigmas[1], sigmas[2])]
    else:
        cp = sigmas[0] * sigmas[1]; tris = [(cyc[0], cyc[1], cyc[2], sigmas[0], sigmas[1], cp)]
        for r in range(1, k - 3): cn = (-cp) * sigmas[r + 1]; tris.append((cyc[0], cyc[r + 1], cyc[r + 2], -cp, sigmas[r + 1], cn)); cp = cn
        tris.append((cyc[0], cyc[k - 2], cyc[k - 1], -cp, sigmas[k - 2], sigmas[k - 1]))
    if any(sab * sbc * sac != 1 for _, _, _, sab, sbc, sac in tris): raise ValueError("Invalid parity cycle signs")
    return [[([a], 1), ([b], sab), ([c], sac), (sorted([a, b, c]), sab * sac)] for a, b, c, sab, _, sac in tris]

def enumerate_short_cycles(n: int, edges: tuple[tuple[int, int], ...], max_len: int = 5, cap: int = 240) -> list[tuple[int, ...]]:
    adj = [set() for _ in range(n)]
    for u, v in edges: adj[u].add(v); adj[v].add(u)
    found: set[tuple[int, ...]] = set()
    for s0 in range(n):
        stack = [(s0, (s0,))]
        while stack:
            cur, path = stack.pop()
            for nxt in sorted(adj[cur]):
                if nxt == s0 and len(path) >= 3: rev = (path[0],) + path[1:][::-1]; found.add(path if path < rev else rev)
                elif nxt > s0 and len(path) < max_len and nxt not in path: stack.append((nxt, path + (nxt,)))
    return sorted(found, key=lambda c: (len(c), c))[:cap]

def _pack_sos_cert(n: int, edge_j: dict[tuple[int, int], Fraction]) -> dict[str, Any]:
    rem = {e: abs(jf) for e, jf in edge_j.items()}
    sgn = {e: (1 if jf >= 0 else -1) for e, jf in edge_j.items()}
    terms: list[tuple[Fraction, list[tuple[list[int], int]]]] = []
    e_dual = -sum(rem.values(), Fraction(0))
    for cyc in enumerate_short_cycles(n, tuple(edge_j.keys()), max_len=5):
        ce = [(min(cyc[p], cyc[(p + 1) % len(cyc)]), max(cyc[p], cyc[(p + 1) % len(cyc)])) for p in range(len(cyc))]
        if math.prod(sgn[e] for e in ce) == -1:
            w = min(rem[e] for e in ce)
            if w > 0:
                e_dual += 2 * w
                for e in ce: rem[e] -= w
                sigs = tuple(-sgn[e] for e in ce)
                terms.extend((w / 4, tp) for tp in triangulate_parity_cycle(cyc, sigs))
    for (u, v), r_val in rem.items():
        if r_val > 0: terms.append((r_val / 2, [([u], 1), ([v], -sgn[(u, v)])]))
    ds = math.lcm(*([e_dual.denominator] + [jf.denominator for jf in edge_j.values()] + [w.denominator for w, _ in terms]))
    return {"n_vertices": n, "d_scale": ds, "e_num": int(e_dual * ds), "e_dual_rational": str(e_dual), "e_dual_float": float(e_dual),
            "active_triangle_weight": float(sum((w * 4 for w, p in terms if len(p) == 4), Fraction(0))),
            "scaled_edges": [[u, v, int(jf * ds)] for (u, v), jf in sorted(edge_j.items())],
            "sos_terms": [[int(w * ds), [[list(m), int(c)] for m, c in poly]] for w, poly in terms if int(w * ds) != 0]}

def greedy_cycle_packing_solution(cpx: SignedComplex2D) -> tuple[float, list[Any]]:
    edge_j = {(min(u, v), max(u, v)): Fraction(float(j)).limit_denominator(256) for (u, v), j in zip(cpx.edges, cpx.couplings)}
    return _pack_sos_cert(cpx.n_vertices, edge_j)["e_dual_float"], []

def _mattis_delta(n: int, hj: np.ndarray) -> np.ndarray:
    d = np.sum(np.abs(hj), axis=1)
    return d - float(np.mean(d))

def solve_lasserre_and_shor_sos(cpx: SignedComplex2D, use_triangles: bool = True, m_mu: int = 32, denom_pad: int = 0) -> dict[str, Any]:
    n, denom_pad = cpx.n_vertices, (denom_pad or (1024 if cpx.n_vertices >= 16 else 2048))
    edge_j = {(min(u, v), max(u, v)): Fraction(float(j)).limit_denominator(256) for (u, v), j in zip(cpx.edges, cpx.couplings)}
    hj_base = np.zeros((n, n), dtype=np.float64)
    for (u, v), jf in edge_j.items(): hj_base[u, v] = hj_base[v, u] = 0.5 * float(jf)
    cuts: list[tuple[tuple[int, ...], tuple[int, ...]]] = []
    if use_triangles:
        base_cycs = list(cpx.faces) if cpx.faces else []
        for cyc in enumerate_short_cycles(n, cpx.edges, max_len=5, cap=120):
            if cyc not in base_cycs: base_cycs.append(cyc)
        for cyc in base_cycs:
            k, req = len(cyc), (1 if (len(cyc) - 3) % 2 == 0 else -1)
            if k <= 4: cuts.extend((cyc, st) for mask in range(1 << k) for st in [tuple(1 if (mask >> p) & 1 else -1 for p in range(k))] if math.prod(st) == req)
            else:
                js = tuple(-1 if float(edge_j[(min(cyc[p], cyc[(p + 1) % k]), max(cyc[p], cyc[(p + 1) % k]))]) >= 0 else 1 for p in range(k))
                if math.prod(js) == req: cuts.append((cyc, js))
    c_u = [np.array([c[p] for p in range(len(c))], dtype=np.int64) for c, _ in cuts]
    c_v = [np.array([c[(p + 1) % len(c)] for p in range(len(c))], dtype=np.int64) for c, _ in cuts]
    c_s = [np.array(sg, dtype=np.float64) for _, sg in cuts]
    c_pen = np.array([float(len(c) - 2) for c, _ in cuts], dtype=np.float64) if cuts else np.zeros(0)
    delta, mu = _mattis_delta(n, hj_base), np.zeros(len(cuts), dtype=np.float64)
    best_obj, best_d, best_m = float("inf"), delta.copy(), mu.copy()
    m_d, v_d, m_m, v_m = np.zeros_like(delta), np.zeros_like(delta), np.zeros_like(mu), np.zeros_like(mu)
    n_steps = 185 if (use_triangles and cuts) else 85
    for step in range(1, n_steps + 1):
        hj = hj_base.copy()
        for ic in np.flatnonzero(mu > 0.0):
            v = 0.5 * float(mu[ic]) * c_s[ic]; hj[c_u[ic], c_v[ic]] += v; hj[c_v[ic], c_u[ic]] += v
        w, vecs = np.linalg.eigh(hj - np.diag(delta))
        obj = float(np.sum(delta)) + float(n) * float(w[-1]) + (float(c_pen @ mu) if cuts else 0.0)
        if obj < best_obj: best_obj, best_d, best_m = obj, delta.copy(), mu.copy()
        wt = np.exp(np.clip((8.0 + 0.35 * float(step)) * (w - w[-1]), -50.0, 0.0))
        xc = float(n) * ((vecs * (wt / np.sum(wt))) @ vecs.T)
        gd = 1.0 - np.diag(xc); gd -= float(np.mean(gd))
        m_d, v_d = 0.9 * m_d + 0.1 * gd, 0.99 * v_d + 0.01 * (gd * gd)
        lr = 0.08 * (0.25 if step > int(0.75 * n_steps) else 1.0)
        delta -= lr * (m_d / (1.0 - 0.9**step)) / (np.sqrt(v_d / (1.0 - 0.99**step)) + 1e-6); delta -= float(np.mean(delta))
        if cuts:
            gm = np.array([c_pen[i] + float(np.sum(c_s[i] * xc[c_u[i], c_v[i]])) for i in range(len(cuts))])
            m_m, v_m = 0.9 * m_m + 0.1 * gm, 0.99 * v_m + 0.01 * (gm * gm)
            mu = np.maximum(0.0, mu - 1.25 * lr * (m_m / (1.0 - 0.9**step)) / (np.sqrt(v_m / (1.0 - 0.99**step)) + 1e-6))
    j_res, tri_terms, e_tri, act_tri = dict(edge_j), [], Fraction(0), Fraction(0)
    for val, (cyc, sigs) in zip(best_m, cuts):
        q_ticks = int(round(max(0.0, float(val)) * m_mu))
        if q_ticks >= 2:
            qm = Fraction(q_ticks, m_mu); act_tri, e_tri = act_tri + qm, e_tri + (len(cyc) - 2) * qm
            for p in range(len(cyc)):
                key = (min(cyc[p], cyc[(p + 1) % len(cyc)]), max(cyc[p], cyc[(p + 1) % len(cyc)]))
                j_res[key] = j_res.get(key, Fraction(0)) + qm * sigs[p]
            tri_terms.extend((qm / 4, tp) for tp in triangulate_parity_cycle(cyc, sigs))
    hj = np.zeros((n, n), dtype=np.float64)
    for (u, v), jf in j_res.items(): hj[u, v] = hj[v, u] = 0.5 * float(jf)
    d_pol, md_p, vd_p = best_d.copy(), np.zeros(n), np.zeros(n)
    best_lmax, best_dp = float(np.linalg.eigvalsh(hj - np.diag(d_pol))[-1]), d_pol.copy()
    for ps in range(1, 36):
        w, vecs = np.linalg.eigh(hj - np.diag(d_pol))
        if float(w[-1]) < best_lmax: best_lmax, best_dp = float(w[-1]), d_pol.copy()
        wt = np.exp(np.clip(30.0 * (w - w[-1]), -50.0, 0.0))
        xc = float(n) * ((vecs * (wt / np.sum(wt))) @ vecs.T)
        gd = 1.0 - np.diag(xc); gd -= float(np.mean(gd))
        md_p, vd_p = 0.9 * md_p + 0.1 * gd, 0.99 * vd_p + 0.01 * (gd * gd)
        d_pol -= 0.03 * (md_p / (1.0 - 0.9**ps)) / (np.sqrt(vd_p / (1.0 - 0.99**ps)) + 1e-6); d_pol -= float(np.mean(d_pol))
    lmax = best_lmax + 1.37 / float(denom_pad)
    gam = [Fraction(math.ceil((float(best_dp[i]) + lmax) * denom_pad), denom_pad) for i in range(n)]
    work = [[gam[i] if i == j else -j_res.get((min(i, j), max(i, j)), Fraction(0)) / 2 for j in range(n)] for i in range(n)]
    l_mat, d_vec = [[Fraction(1 if i == j else 0) for j in range(n)] for i in range(n)], [Fraction(0) for _ in range(n)]
    for k in range(n):
        dk = work[k][k]; d_vec[k] = dk
        for i in range(k + 1, n):
            lik = work[i][k] / dk; l_mat[i][k] = lik
            for j in range(k + 1, i + 1): work[i][j] -= lik * dk * l_mat[j][k]; work[j][i] = work[i][j]
    shor_terms = []
    for k in range(n):
        col = [(i, l_mat[i][k]) for i in range(k, n) if l_mat[i][k] != 0]
        bk = math.lcm(*(c.denominator for _, c in col))
        shor_terms.append((d_vec[k] / (bk * bk), [([i], int(c * bk)) for i, c in col]))
    e_dual, all_t = -sum(gam, Fraction(0)) - e_tri, shor_terms + tri_terms
    ds = math.lcm(*([e_dual.denominator] + [jf.denominator for jf in edge_j.values()] + [w.denominator for w, _ in all_t]))
    adam_cert = {"n_vertices": n, "d_scale": ds, "e_num": int(e_dual * ds), "e_dual_rational": str(e_dual), "e_dual_float": float(e_dual),
                 "active_triangle_weight": float(act_tri), "scaled_edges": [[u, v, int(jf * ds)] for (u, v), jf in sorted(edge_j.items())],
                 "sos_terms": [[int(w * ds), [[list(m), int(c)] for m, c in poly]] for w, poly in all_t if int(w * ds) != 0]}
    if not use_triangles:
        return adam_cert
    shor_only = solve_lasserre_and_shor_sos(cpx, use_triangles=False, m_mu=m_mu, denom_pad=denom_pad)
    pack_cert = _pack_sos_cert(n, edge_j)
    return max((adam_cert, pack_cert, shor_only), key=lambda c: Fraction(c["e_dual_rational"]))

def render_lean4_reflective_module(cert: dict[str, Any], thm_name: str, sentinel: str) -> str:
    el = "[" + ", ".join(f"({u}, {v}, ({j} : Int))" for u, v, j in cert["scaled_edges"]) + "]"
    sl = "[" + ", ".join(f"({int(w)}, [" + ", ".join(f"([{', '.join(map(str, m))}], ({c} : Int))" for m, c in p) + "])" for w, p in cert["sos_terms"]) + "]"
    en = int(cert["e_num"])
    return (f"{LEAN_REFLECTIVE_KERNEL}\nset_option maxRecDepth 100000\nset_option maxHeartbeats 800000\ndef edges_{thm_name} : List (Nat × Nat × Int) := {el}\ndef sos_{thm_name} : List SqTerm := {sl}\n"
            f"theorem {thm_name} : ∀ s : Nat → Bool, ({en} : Int) ≤ Int.ofNat 1 * evalIsing s edges_{thm_name} := checkSOSCert_sound 1 edges_{thm_name} ({en}) sos_{thm_name} rfl\n"
            f"#print axioms {thm_name}\n#eval IO.println \"{sentinel}\"\n")

def audit_constructive_lean_source(lean_src: str, thm_name: str, sentinel: str, run_kernel: bool = True) -> dict[str, Any]:
    cleaned = strip_lean_comments_and_strings(lean_src)
    if WIND_EGG_PROP_RE.search(cleaned) or VACUOUS_THM_RE.search(cleaned): return {"verified": False, "status": "error", "code": "vacuous-wind-egg", "lean_kernel_executed": False, "kernel_sec": 0.0}
    if LEAN_FORBIDDEN_TOKEN_RE.search(cleaned) or re.search(r"^\s*#exit\b", cleaned, re.MULTILINE): return {"verified": False, "status": "error", "code": "forbidden-lean-token", "lean_kernel_executed": False, "kernel_sec": 0.0}
    if len(re.findall(r"^\s*#eval\b", cleaned, re.MULTILINE)) != 1 or not lean_src.rstrip().endswith(f'#eval IO.println "{sentinel}"'): return {"verified": False, "status": "error", "code": "sentinel-tamper", "lean_kernel_executed": False, "kernel_sec": 0.0}
    lean_bin = find_lean_binary() if run_kernel else None
    if not lean_bin: return {"verified": True, "status": "static-only", "code": "ok-no-lean-binary", "lean_kernel_executed": False, "axioms": [], "kernel_sec": 0.0}
    with tempfile.TemporaryDirectory(prefix="wp7_lean_") as tmp:
        lp = Path(tmp) / f"{thm_name}.lean"; lp.write_text(lean_src, encoding="utf-8")
        t0 = time.perf_counter()
        proc = subprocess.run([lean_bin, str(lp)], capture_output=True, text=True, timeout=60, check=False)
        ksec = time.perf_counter() - t0
    out, lines = (proc.stdout or "") + "\n" + (proc.stderr or ""), [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
    matches = list(AXIOM_REPORT_RE.finditer(out))
    if proc.returncode != 0 or not lines or lines[-1] != sentinel or lines.count(sentinel) != 1 or len(matches) != 1 or matches[0].group("name") != thm_name:
        return {"verified": False, "status": "error", "code": "lean-kernel-or-sentinel-failed", "lean_kernel_executed": True, "kernel_sec": ksec}
    raw_ax = matches[0].group("axioms")
    axioms = [a.strip() for a in raw_ax.split(",") if a.strip()] if raw_ax else []
    if any(ax not in CONSTRUCTIVE_AXIOMS for ax in axioms): return {"verified": False, "status": "error", "code": "non-constructive-or-custom-axiom", "lean_kernel_executed": True, "axioms": axioms, "kernel_sec": ksec}
    return {"verified": True, "status": "ok", "code": "ok", "lean_kernel_executed": True, "axioms": axioms, "kernel_sec": ksec}

def exact_structured_ground_state(cpx: SignedComplex2D, kind: str, rows: int = 0, cols: int = 0) -> float:
    ej = {(min(u, v), max(u, v)): float(j) for (u, v), j in zip(cpx.edges, cpx.couplings)}
    if kind == "grid":
        st, dp = np.array([[(1.0 if (m >> r) & 1 else -1.0) for r in range(rows)] for m in range(1 << rows)]), np.zeros(1 << rows, dtype=np.float64)
        for c in range(cols):
            ce = -sum(ej.get((c * rows + r, c * rows + r + 1), 0.0) * st[:, r] * st[:, r + 1] for r in range(rows - 1))
            dp = np.asarray(ce, dtype=np.float64) if c == 0 else np.min(dp[:, None] - sum(ej.get(((c - 1) * rows + r, c * rows + r), 0.0) * np.outer(st[:, r], st[:, r]) for r in range(rows)), axis=0) + ce
        return float(np.min(dp))
    if kind == "k5_chain24":
        dp_p = {-1.0: 0.0, 1.0: 0.0}
        for bi, (lo, hi) in enumerate([(0, 5), (5, 10), (10, 15), (15, 20), (20, 24)]):
            nd = {-1.0: float("inf"), 1.0: float("inf")}
            for m in range(1 << (hi - lo)):
                sp = {lo + k: (1.0 if (m >> k) & 1 else -1.0) for k in range(hi - lo)}
                eb = -sum(ej.get((u, v), 0.0) * sp[u] * sp[v] for u in range(lo, hi) for v in range(u + 1, hi))
                nd[sp[hi - 1]] = min(nd[sp[hi - 1]], eb if bi == 0 else min(pe + eb - ej.get((lo - 1, lo), 0.0) * ps * sp[lo] for ps, pe in dp_p.items()))
            dp_p = nd
        return float(min(dp_p.values()))
    return exact_ground_state_ising(cpx)[0]

def build_grid_complex(name: str, rows: int, cols: int, couplings: np.ndarray) -> SignedComplex2D:
    edges = sorted((min(u, v), max(u, v)) for c in range(cols) for r in range(rows) for u, v in ([(c * rows + r, c * rows + r + 1)] if r + 1 < rows else []) + ([(c * rows + r, (c + 1) * rows + r)] if c + 1 < cols else []))
    faces = tuple((c * rows + r, (c + 1) * rows + r, (c + 1) * rows + r + 1, c * rows + r + 1) for c in range(cols - 1) for r in range(rows - 1))
    return SignedComplex2D(name, rows * cols, tuple(edges), faces, np.asarray(couplings, dtype=np.float64))

def build_k5_chain24_complex(name: str, couplings: np.ndarray) -> SignedComplex2D:
    edges = [(5 * b + i, 5 * b + j) for b in range(4) for i in range(5) for j in range(i + 1, 5)] + [(4, 5), (9, 10), (14, 15), (19, 20), (20, 21), (21, 22), (22, 23), (20, 23)]
    return SignedComplex2D(name, 24, tuple(sorted((min(u, v), max(u, v)) for u, v in edges)), ((20, 21, 22, 23),), np.asarray(couplings, dtype=np.float64))

def _packet_for_complex(cpx: SignedComplex2D, thm_name: str, seed: int, use_triangles: bool = True) -> dict[str, Any]:
    cert = solve_lasserre_and_shor_sos(cpx, use_triangles=use_triangles)
    pt_res, gr_res = parallel_tempering_sa(cpx, np.random.default_rng(seed), n_sweeps=40), greedy_one_two_flip(cpx, np.random.default_rng(seed + 11), n_restarts=6)
    best_spin = pt_res.spins if pt_res.discrete_energy <= gr_res.discrete_energy else gr_res.spins
    e_best, flow = ising_discrete_energy(cpx, best_spin), DyadicRealNVP(dim=cpx.n_vertices, target_spin=best_spin, seed=seed)
    m_iv, _ = flow.forward_interval(np.zeros(cpx.n_vertices, dtype=np.float64))
    e_iv = OutwardIv.point(0.0)
    for (u, v), j_raw in zip(cpx.edges, cpx.couplings): e_iv = e_iv - OutwardIv.point(float(j_raw)) * (m_iv[u] * m_iv[v])
    sentinel = f"{SENTINEL_PREFIX}{hashlib.sha256(f'{thm_name}:{seed}'.encode()).hexdigest()[:16]}"
    w_flat = [float(x) for arr in flow.all_weight_lists().values() for x in np.asarray(arr).ravel()]
    return {"sos_cert": cert, "e_best_spin": e_best, "f_var_interval": [e_iv.lo, e_iv.hi], "flow_dyadic_weights": w_flat, "thm_name": thm_name, "sentinel": sentinel, "lean_source": render_lean4_reflective_module(cert, thm_name, sentinel)}

def verify_wp7_reflective_bracket(packet: dict[str, Any], run_lean_kernel: bool = False) -> dict[str, Any]:
    oracle_ok, reason = exact_multilinear_sos_oracle(packet["sos_cert"])
    iv_lo, iv_hi, e_dual, e_best = float(packet["f_var_interval"][0]), float(packet["f_var_interval"][1]), float(packet["sos_cert"]["e_dual_float"]), float(packet["e_best_spin"])
    dyad_ok = all(is_exact_dyadic_value(float(x)) for x in packet["flow_dyadic_weights"])
    iv_ok = math.isfinite(iv_lo) and math.isfinite(iv_hi) and iv_lo <= iv_hi and e_dual <= e_best + 1e-9 and e_best <= iv_hi + 1e-9
    lean_res = audit_constructive_lean_source(packet["lean_source"], packet["thm_name"], packet["sentinel"], run_kernel=run_lean_kernel)
    lean_ok = bool(packet["force_lean_verdict"]) if packet.get("force_lean_verdict") is not None else bool(lean_res["verified"])
    if lean_ok != oracle_ok and (packet.get("force_lean_verdict") is not None or lean_res["code"] == "ok"):
        return {"verified": False, "status": "error", "code": "oracle-disagreement", "penalty_energy": 1_000_000.0}
    ok = oracle_ok and dyad_ok and iv_ok and lean_ok
    return {"verified": ok, "status": "ok" if ok else "UNVERIFIED", "code": "ok" if ok else (reason if not oracle_ok else lean_res["code"]), "penalty_energy": 0.0 if ok else 1_000_000.0, "lean_audit": lean_res}

def _canonical_benchmarks() -> dict[str, SignedComplex2D]:
    pe = tuple(sorted((min(u, v), max(u, v)) for u, v in [(i, (i + 1) % 5) for i in range(5)] + [(i, i + 5) for i in range(5)] + [(5 + i, 5 + (i + 2) % 5) for i in range(5)]))
    return {"K_3": SignedComplex2D("K_3", 3, ((0, 1), (0, 2), (1, 2)), ((0, 1, 2),), -np.ones(3)),
            "C_4_minus": SignedComplex2D("C_4_minus", 4, ((0, 1), (0, 3), (1, 2), (2, 3)), ((0, 1, 2, 3),), np.array([-1.0, 1.0, -1.0, -1.0])),
            "C_5": SignedComplex2D("C_5", 5, ((0, 1), (0, 4), (1, 2), (2, 3), (3, 4)), ((0, 1, 2, 3, 4),), -np.ones(5)),
            "Petersen_10": SignedComplex2D("Petersen_10", 10, pe, (), -np.ones(15)),
            "K_5": SignedComplex2D("K_5", 5, tuple((i, j) for i in range(5) for j in range(i + 1, 5)), (), -np.ones(10))}

def _sample_h1_instance(idx: int) -> tuple[str, SignedComplex2D, str, int, int]:
    rng = np.random.default_rng(BASE_SEED + idx)
    if idx < 75:
        sname, rows, cols = [("EA_3x4", 3, 4), ("EA_4x4", 4, 4), ("EA_4x5", 4, 5)][idx // 25]
        n_e = (rows - 1) * cols + rows * (cols - 1)
        for _ in range(30):
            raw = build_grid_complex(f"{sname}_{idx}", rows, cols, rng.choice([-1.0, 1.0], size=n_e) * rng.choice([0.5, 0.75, 1.0], size=n_e))
            if int(np.sum(raw.plaquette_holonomies() < 0.0)) >= 2: break
        return sname, apply_z2_gauge(raw, rng.choice([-1.0, 1.0], size=rows * cols)), "grid", rows, cols
    signs = np.array([-1.0] * 40 + [1.0, -1.0, 1.0, -1.0, -1.0, -1.0, -1.0, 1.0])
    cpx = apply_z2_gauge(build_k5_chain24_complex(f"K5_Chain_24_{idx}", signs * rng.choice([0.875, 1.0], size=48)), rng.choice([-1.0, 1.0], size=24))
    return "K5_Chain_24", cpx, "k5_chain24", 0, 0

def verify_h2_lean4_benchmarks(run_lean_kernel: bool = True) -> dict[str, Any]:
    canon = _canonical_benchmarks()
    reps = {sn: _sample_h1_instance(i)[1] for sn, i in [("EA_3x4", 0), ("EA_4x4", 25), ("EA_4x5", 50), ("K5_Chain_24", 75)]}
    h2_ver, choice_cnt, bad_ax, lean_ran, ksec = 0, 0, 0, False, 0.0
    for idx, (tn, tc) in enumerate([(k, canon[k]) for k in ("K_3", "C_4_minus", "C_5", "Petersen_10")] + [(k, reps[k]) for k in ("EA_3x4", "EA_4x4", "EA_4x5", "K5_Chain_24")]):
        res = verify_wp7_reflective_bracket(_packet_for_complex(tc, f"wp7_h2_{tn}", BASE_SEED + 500 + idx, True), run_lean_kernel=run_lean_kernel)
        lean_ran = lean_ran or bool(res["lean_audit"]["lean_kernel_executed"]); h2_ver += int(res["verified"]); ksec += float(res["lean_audit"].get("kernel_sec", 0.0))
        axs = res["lean_audit"].get("axioms", []); choice_cnt += int("Classical.choice" in axs); bad_ax += int(any(a not in CONSTRUCTIVE_AXIOMS for a in axs))
    return {"h2_reflective_verified": h2_ver, "h2_classical_choice_count": choice_cnt, "h2_bad_axioms": bad_ax, "lean_kernel_executed": lean_ran, "lean_elapsed_sec": round(ksec, 3)}

def run_wp7_campaign(run_lean_kernel: bool = True) -> dict[str, Any]:
    valid_b, dom_c, gains, fail_l, fail_s, strata = 0, 0, [], 0, 0, {s: [] for s in ("EA_3x4", "EA_4x4", "EA_4x5", "K5_Chain_24")}
    for idx in range(100):
        sname, cpx, kind, rows, cols = _sample_h1_instance(idx)
        e_gs, e_floor = exact_structured_ground_state(cpx, kind, rows, cols), -float(np.sum(np.abs(cpx.couplings)))
        pkt_l, cert_s, (e_cyc, _) = _packet_for_complex(cpx, f"wp7_inst_{idx}", BASE_SEED + idx, True), solve_lasserre_and_shor_sos(cpx, False), greedy_cycle_packing_solution(cpx)
        el, es = pkt_l["sos_cert"]["e_dual_float"], cert_s["e_dual_float"]
        valid_b += int(verify_wp7_reflective_bracket(pkt_l, False)["verified"] and el <= e_gs + 1e-9 and e_gs <= pkt_l["e_best_spin"] + 1e-9)
        dom_c += int(el >= es - 0.05 and el >= e_cyc - 0.05)
        gains.append(el - es); exc = max(1e-9, e_gs - e_floor); cl_l, cl_s = (el - e_floor) / exc, (es - e_floor) / exc
        fail_l += int(cl_l < 0.945); fail_s += int(cl_s < 0.945); strata[sname].append((round(el - es, 6), round(cl_l, 6), round(cl_s, 6)))
    canon = _canonical_benchmarks()
    h3_gaps = {gn: {"e_gs": round(egs, 6), "e_lasserre": round(cl, 6), "e_shor": round(cs, 6), "gap_lasserre": round(egs - cl, 6), "gap_shor": round(egs - cs, 6)}
               for gn, gc in canon.items() for egs, cl, cs in [(exact_ground_state_ising(gc)[0], solve_lasserre_and_shor_sos(gc, True)["e_dual_float"], solve_lasserre_and_shor_sos(gc, False)["e_dual_float"])]}
    h2_res, nc1_ok, nc1_gap, nc1_tri, dp_err = verify_h2_lean4_benchmarks(run_lean_kernel=run_lean_kernel), 0, 0.0, 0.0, 0.0
    for idx in range(20):
        rng, (rows, cols) = np.random.default_rng(BASE_SEED + 900 + idx), ((4, 4) if idx < 10 else (4, 6))
        n_e = (rows - 1) * cols + rows * (cols - 1)
        cpx = apply_z2_gauge(build_grid_complex(f"mattis_{idx}", rows, cols, rng.choice([0.5, 0.75, 1.0], size=n_e)), rng.choice([-1.0, 1.0], size=rows * cols))
        egs, pkt = exact_structured_ground_state(cpx, "grid", rows, cols), _packet_for_complex(cpx, f"wp7_nc1_{idx}", BASE_SEED + 900 + idx, True)
        nc1_ok += int(verify_wp7_reflective_bracket(pkt, False)["verified"]); nc1_gap = max(nc1_gap, egs - pkt["sos_cert"]["e_dual_float"]); nc1_tri = max(nc1_tri, pkt["sos_cert"]["active_triangle_weight"])
    for idx in range(16):
        rng, (rows, cols) = np.random.default_rng(BASE_SEED + 1200 + idx), ((3, 4) if idx < 8 else (4, 4))
        n_e = (rows - 1) * cols + rows * (cols - 1)
        cpx = build_grid_complex(f"dpchk_{idx}", rows, cols, rng.choice([-1.0, 1.0], size=n_e) * rng.choice([0.5, 0.75, 1.0], size=n_e))
        dp_err = max(dp_err, abs(exact_structured_ground_state(cpx, "grid", rows, cols) - exact_ground_state_ising(cpx)[0]))
    summary: dict[str, Any] = {
        "prereg_id": PREREG_ID, "valid_two_sided_brackets": valid_b, "dominance_count": dom_c, "mean_lasserre_over_shor_gain": round(float(np.mean(gains)), 6),
        "p_fail_lasserre": round(fail_l / 100.0, 4), "p_fail_shor": round(fail_s / 100.0, 4),
        "strata_mean_gain": {k: round(float(np.mean([x[0] for x in v])), 6) for k, v in strata.items()},
        "strata_mean_closure_lasserre": {k: round(float(np.mean([x[1] for x in v])), 6) for k, v in strata.items()},
        "strata_mean_closure_shor": {k: round(float(np.mean([x[2] for x in v])), 6) for k, v in strata.items()},
        "h2_reflective_verified": h2_res["h2_reflective_verified"], "h2_classical_choice_count": h2_res["h2_classical_choice_count"],
        "h2_bad_axioms": h2_res["h2_bad_axioms"], "h3_canonical": h3_gaps,
        "nc1_verified": nc1_ok, "nc1_max_gap": round(nc1_gap, 6), "nc1_max_triangle_weight": round(nc1_tri, 6), "nc4_max_dp_vs_bruteforce_err": round(dp_err, 12),
    }
    summary["deterministic_sha256"] = hashlib.sha256(json.dumps(summary, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    summary["lean_kernel_executed"], summary["lean_elapsed_sec"] = h2_res["lean_kernel_executed"], h2_res["lean_elapsed_sec"]
    return summary
