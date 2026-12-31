"""Pre-registered WP11 Level-4 Heptagonal-Hypermetric Degree-7 Rational SOS & Constructive Lean 4.26.0 Reflective Kernel up to N = 40."""

from __future__ import annotations
from fractions import Fraction
import hashlib, itertools, json, math, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from typing import Any
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.wp4_frustrated_ising.certified_ising_dual import DyadicRealNVP, OutwardIv, exact_ground_state_ising, is_exact_dyadic_value
from experiments.wp4_frustrated_ising.complex2d import SignedComplex2D, apply_z2_gauge, extract_short_cycle_faces, ising_discrete_energy
from experiments.wp4_frustrated_ising.hodge_pignn import greedy_one_two_flip, parallel_tempering_sa
from scripts.gate_exploratory import LEAN_FORBIDDEN_TOKEN_RE, VACUOUS_THM_RE, WIND_EGG_PROP_RE, strip_lean_comments_and_strings

PREREG_ID, BASE_SEED, SENTINEL_PREFIX = "DSDL-WP11-HEPTAGONAL-L4-01", 20261235, "LEANFLOW_AUDIT_SENTINEL_"
CONSTRUCTIVE_AXIOMS: frozenset[str] = frozenset({"propext", "Quot.sound"})
AXIOM_REPORT_RE = re.compile(r"'(?P<name>[^'\n]+)' (?:depends on axioms: \[(?P<axioms>[^\]]*)\]|does not depend on any axioms)")
LEAN_REFLECTIVE_KERNEL = Path(__file__).with_name("reflective_kernel_l4.txt").read_text(encoding="utf-8").rstrip()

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

def _adj(n: int, edges: Any) -> list[set[int]]:
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    return adj

def _norm_mon(m: list[int]) -> tuple[int, ...]:
    out: list[int] = []
    for x in sorted(int(v) for v in m):
        out.pop() if (out and out[-1] == x) else out.append(x)
    return tuple(out)

def exact_multilinear_sos_oracle(cert: dict[str, Any]) -> tuple[bool, str]:
    try:
        ds, en = int(cert["d_scale"]), int(cert["e_num"])
        if ds <= 0 or Fraction(cert["e_dual_rational"]) != Fraction(en, ds):
            return False, "invalid d_scale or e_dual_rational"
        poly: dict[tuple[int, ...], int] = {(): -en}
        for u, v, j_int in cert["scaled_edges"]:
            k = _norm_mon([int(u), int(v)])
            poly[k] = poly.get(k, 0) - int(j_int)
        for w, terms in cert["sos_terms"]:
            if int(w) < 0:
                return False, "negative SOS square weight"
            p_map: dict[tuple[int, ...], int] = {}
            for mon, c in terms:
                km = _norm_mon(list(mon))
                p_map[km] = p_map.get(km, 0) + int(c)
            items = [(km, cv) for km, cv in p_map.items() if cv != 0]
            for idx_a, (ma, ca) in enumerate(items):
                poly[()] = poly.get((), 0) - int(w) * ca * ca
                for mb, cb in items[idx_a + 1 :]:
                    prod = _norm_mon(list(ma) + list(mb))
                    poly[prod] = poly.get(prod, 0) - 2 * int(w) * ca * cb
        return (True, "ok") if not any(poly.values()) else (False, "nonzero residual monomials")
    except Exception as exc:
        return False, f"oracle-exception: {exc}"

def triangulate_parity_cycle(cyc: tuple[int, ...], sigmas: tuple[int, ...]) -> list[list[tuple[list[int], int]]]:
    k, cp = len(cyc), (sigmas[2] if len(cyc) == 3 else sigmas[0] * sigmas[1])
    tris = [(cyc[0], cyc[1], cyc[2], sigmas[0], sigmas[1], cp)]
    for r in range(1, k - 2):
        cn = sigmas[k - 1] if r == k - 3 else (-cp) * sigmas[r + 1]
        tris.append((cyc[0], cyc[r + 1], cyc[r + 2], -cp, sigmas[r + 1], cn))
        cp = cn
    return [[([a], 1), ([b], sab), ([c], sac), (sorted([a, b, c]), sab * sac)] for a, b, c, sab, _, sac in tris]

def pentagonal_5clique_squares(q: tuple[int, ...], taus: tuple[int, ...]) -> list[tuple[Fraction, list[tuple[list[int], int]]]]:
    e1, e5_m, e5_s = [([q[a]], int(taus[a])) for a in range(5)], sorted(q), int(math.prod(taus))
    return [(Fraction(1, 4), e1 + [(e5_m, -e5_s)]), (Fraction(1, 32), e1 + [(sorted([q[a], q[b], q[c]]), int(taus[a] * taus[b] * taus[c])) for a, b, c in itertools.combinations(range(5), 3)] + [(e5_m, e5_s)])]

def heptagonal_7clique_squares(q: tuple[int, ...], taus: tuple[int, ...]) -> list[tuple[Fraction, list[tuple[list[int], int]]]]:
    e1, e7_m, e7_s = [([q[a]], int(taus[a])) for a in range(7)], sorted(q), int(math.prod(taus))
    return [(Fraction(1, 4), e1 + [(e7_m, e7_s)]), (Fraction(1, 32), e1 + [(sorted(q[i] for i in cb), -int(math.prod(taus[i] for i in cb))) for cb in itertools.combinations(range(7), 5)] + [(e7_m, -2 * e7_s)])]

def _dfs_comp(adj: list[set[int]], start: int, skip: tuple[int, int] | None = None) -> set[int]:
    seen, stack = {start}, [start]
    while stack:
        cur = stack.pop()
        for nxt in adj[cur]:
            if (skip is None or (cur, nxt) not in (skip, (skip[1], skip[0]))) and nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen

def _shor_component_sos(comp_verts: list[int], sub_j: dict[tuple[int, int], Fraction], denom_pad: int = 2048) -> tuple[Fraction, list[Any]]:
    m, idx_of, hj = len(comp_verts), {v: i for i, v in enumerate(comp_verts)}, np.zeros((len(comp_verts), len(comp_verts)), dtype=np.float64)
    for (u, v), jf in sub_j.items():
        hj[idx_of[u], idx_of[v]] = hj[idx_of[v], idx_of[u]] = 0.5 * float(jf)
    d = np.sum(np.abs(hj), axis=1) - float(np.mean(np.sum(np.abs(hj), axis=1)))
    md, vd, best_lmax, best_d = np.zeros(m), np.zeros(m), float(np.linalg.eigvalsh(hj - np.diag(d))[-1]), d.copy()
    for step in range(1, 55):
        w, vecs = np.linalg.eigh(hj - np.diag(d))
        if float(w[-1]) < best_lmax:
            best_lmax, best_d = float(w[-1]), d.copy()
        wt = np.exp(np.clip((12.0 + 0.4 * step) * (w - w[-1]), -50.0, 0.0))
        xc = float(m) * ((vecs * (wt / np.sum(wt))) @ vecs.T)
        gd = (1.0 - np.diag(xc)) - float(np.mean(1.0 - np.diag(xc)))
        md, vd = 0.9 * md + 0.1 * gd, 0.99 * vd + 0.01 * (gd * gd)
        d -= (0.05 if step <= 38 else 0.015) * (md / (1.0 - 0.9**step)) / (np.sqrt(vd / (1.0 - 0.99**step)) + 1e-6)
        d -= float(np.mean(d))
    lmax = best_lmax + 1.37 / float(denom_pad)
    gam = [Fraction(math.ceil((float(best_d[i]) + lmax) * denom_pad), denom_pad) for i in range(m)]
    work = [[gam[i] if i == j else -sub_j.get((min(comp_verts[i], comp_verts[j]), max(comp_verts[i], comp_verts[j])), Fraction(0)) / 2 for j in range(m)] for i in range(m)]
    l_mat, d_vec = [[Fraction(1 if i == j else 0) for j in range(m)] for i in range(m)], [Fraction(0) for _ in range(m)]
    for k in range(m):
        d_vec[k] = work[k][k]
        for i in range(k + 1, m):
            l_mat[i][k] = work[i][k] / d_vec[k]
            for j in range(k + 1, i + 1):
                work[i][j] = work[j][i] = work[i][j] - l_mat[i][k] * d_vec[k] * l_mat[j][k]
    terms = [(d_vec[k] / (bk * bk), [([v], int(c * bk)) for v, c in col]) for k in range(m) for col in [[(comp_verts[i], l_mat[i][k]) for i in range(k, m) if l_mat[i][k] != 0]] for bk in [math.lcm(*(c.denominator for _, c in col))]]
    return -sum(gam, Fraction(0)), terms

def _finalize_cert(n: int, edge_j: dict[tuple[int, int], Fraction], rem: dict[tuple[int, int], Fraction], e_cut: Fraction, terms: list[Any], act_h: Fraction, act_p: Fraction, act_t: Fraction) -> dict[str, Any]:
    nz = {e: jf for e, jf in rem.items() if jf != 0}
    adj, c_adj, e_dual, out_t, cyc_edges, visited = _adj(n, nz), [set() for _ in range(n)], e_cut, list(terms), {}, set()
    for (u, v), jf in sorted(nz.items()):
        if v not in _dfs_comp(adj, u, (u, v)):
            e_dual, _ = e_dual - abs(jf), out_t.append((abs(jf) / 2, [([u], 1), ([v], -(1 if jf > 0 else -1))]))
        else:
            cyc_edges[(u, v)], _, _ = jf, c_adj[u].add(v), c_adj[v].add(u)
    for s0 in range(n):
        if s0 not in visited and c_adj[s0]:
            comp = sorted(_dfs_comp(c_adj, s0))
            visited.update(comp)
            ce, ct = _shor_component_sos(comp, {e: jf for e, jf in cyc_edges.items() if e[0] in set(comp) and e[1] in set(comp)})
            e_dual, out_t = e_dual + ce, out_t + ct
    ds = math.lcm(*([e_dual.denominator] + [jf.denominator for jf in edge_j.values()] + [w.denominator for w, _ in out_t]))
    return {"n_vertices": n, "d_scale": ds, "e_num": int(e_dual * ds), "e_dual_rational": str(e_dual), "e_dual_float": float(e_dual), "active_heptagonal_weight": float(act_h), "active_pentagonal_weight": float(act_p), "active_triangle_weight": float(act_t), "scaled_edges": [[u, v, int(jf * ds)] for (u, v), jf in sorted(edge_j.items())], "sos_terms": [[int(w * ds), [[list(m), int(c)] for m, c in poly]] for w, poly in out_t if int(w * ds) != 0]}

def _extract_gauged_cliques(n: int, rem: dict[tuple[int, int], Fraction], k: int, sq_fn: Any) -> tuple[Fraction, Fraction, list[Any]]:
    nz_keys = tuple(e for e, jf in rem.items() if jf != 0)
    adj, e_cut, act, terms = _adj(n, nz_keys), Fraction(0), Fraction(0), []
    for q in [(v0, *cb) for v0 in range(n) for cb in itertools.combinations(sorted(u for u in adj[v0] if u > v0), k - 1) if all(cb[b] in adj[cb[a]] for a, b in itertools.combinations(range(k - 1), 2))]:
        qe = [(min(q[a], q[b]), max(q[a], q[b])) for a, b in itertools.combinations(range(k), 2)]
        if any(w not in q and all(v in adj[w] for v in q) for w in range(n)) or any(rem.get(e, Fraction(0)) == 0 for e in qe):
            continue
        taus = (1, *(-1 if rem[(min(q[0], q[a]), max(q[0], q[a]))] > 0 else 1 for a in range(1, k)))
        if all(rem[(min(q[a], q[b]), max(q[a], q[b]))] * taus[a] * taus[b] < 0 for a, b in itertools.combinations(range(k), 2)):
            nu = min(abs(rem[e]) for e in qe)
            if nu > 0:
                e_cut, act = e_cut - ((k - 1) // 2) * nu, act + nu
                for a, b in itertools.combinations(range(k), 2):
                    rem[(min(q[a], q[b]), max(q[a], q[b]))] += nu * taus[a] * taus[b]
                terms.extend((nu * wf, poly) for wf, poly in sq_fn(q, taus))
    return e_cut, act, terms

def solve_hypermetric_l4_sos(cpx: SignedComplex2D, level: int = 4) -> dict[str, Any]:
    n, edge_j = cpx.n_vertices, {(min(u, v), max(u, v)): Fraction(float(j)).limit_denominator(256) for (u, v), j in zip(cpx.edges, cpx.couplings)}
    cands = [_finalize_cert(n, edge_j, dict(edge_j), Fraction(0), [], Fraction(0), Fraction(0), Fraction(0))]
    modes = [(False, False), (False, True), (True, True)] if level >= 4 else ([(False, False), (False, True)] if level == 3 else [(False, False)])
    for use_hept, use_pent in modes:
        rem, e_cut, terms, act_h, act_p, act_t = dict(edge_j), Fraction(0), [], Fraction(0), Fraction(0), Fraction(0)
        if use_hept:
            dh, act_h, th = _extract_gauged_cliques(n, rem, 7, heptagonal_7clique_squares)
            e_cut, terms = e_cut + dh, terms + th
        if use_pent:
            dp, act_p, tp = _extract_gauged_cliques(n, rem, 5, pentagonal_5clique_squares)
            e_cut, terms = e_cut + dp, terms + tp
        nz_keys = tuple(k for k, v in rem.items() if v != 0)
        r_adj = _adj(n, nz_keys)
        for cyc in extract_short_cycle_faces(n, nz_keys, max_cycle_len=5):
            ce = [(min(cyc[p], cyc[(p + 1) % len(cyc)]), max(cyc[p], cyc[(p + 1) % len(cyc)])) for p in range(len(cyc))]
            if any((min(cyc[a], cyc[b]), max(cyc[a], cyc[b])) in nz_keys and (min(cyc[a], cyc[b]), max(cyc[a], cyc[b])) not in ce for a, b in itertools.combinations(range(len(cyc)), 2)) or any(w not in cyc and sum(v in r_adj[w] for v in cyc) >= 3 for w in range(n)):
                continue
            if all(rem.get(e, Fraction(0)) != 0 for e in ce) and math.prod(1 if rem[e] > 0 else -1 for e in ce) == -1:
                mu, sigs = min(abs(rem[e]) for e in ce), tuple(-1 if rem[e] > 0 else 1 for e in ce)
                e_cut, act_t = e_cut - (len(cyc) - 2) * mu, act_t + mu
                for e, sg in zip(ce, sigs):
                    rem[e] += mu * sg
                terms.extend((mu / 4, tpoly) for tpoly in triangulate_parity_cycle(cyc, sigs))
        cands.append(_finalize_cert(n, edge_j, rem, e_cut, terms, act_h, act_p, act_t))
    return max(cands, key=lambda c: Fraction(c["e_dual_rational"]))

def verify_k9_elliptope_dual_ceiling() -> dict[str, Any]:
    x_off = Fraction(-1, 8)
    slacks = [min(((k - 1) // 2) + sum(e[a] * e[b] for a, b in itertools.combinations(range(k), 2)) * x_off for e in itertools.product((-1, 1), repeat=k)) for k in (3, 5, 7)]
    return {"k9_dual_ceiling_exact": float(36 * x_off), "min_3pt_slack": float(slacks[0]), "min_5pt_slack": float(slacks[1]), "min_7pt_slack": float(slacks[2]), "strictly_feasible": bool(all(s >= Fraction(3, 8) for s in slacks))}

def _lit_int(z: int) -> str:
    return f"Int.ofNat {z}" if z >= 0 else f"Int.negSucc {-z - 1}"

def render_lean4_reflective_module(cert: dict[str, Any], thm_name: str, sentinel: str) -> str:
    el = "[" + ", ".join(f"({u}, {v}, {_lit_int(j)})" for u, v, j in cert["scaled_edges"]) + "]"
    sl = "[" + ", ".join(f"({int(w)}, [" + ", ".join(f"([{', '.join(map(str, m))}], {_lit_int(c)})" for m, c in p) + "])" for w, p in cert["sos_terms"]) + "]"
    en = _lit_int(int(cert["e_num"]))
    return f"{LEAN_REFLECTIVE_KERNEL}\nset_option maxRecDepth 200000\nset_option maxHeartbeats 1600000\ndef edges_{thm_name} : List (Nat × Nat × Int) := {el}\ndef sos_{thm_name} : List SqTerm := {sl}\ntheorem {thm_name} : ∀ s : Nat → Bool, ({en}) ≤ Int.ofNat 1 * evalIsing s edges_{thm_name} := checkSOSCert_sound 1 edges_{thm_name} ({en}) sos_{thm_name} rfl\n#print axioms {thm_name}\n#eval IO.println \"{sentinel}\"\n"

def audit_constructive_lean_source(lean_src: str, thm_name: str, sentinel: str, run_kernel: bool = True) -> dict[str, Any]:
    cleaned = strip_lean_comments_and_strings(lean_src)
    if WIND_EGG_PROP_RE.search(cleaned) or VACUOUS_THM_RE.search(cleaned):
        return {"verified": False, "status": "error", "code": "vacuous-wind-egg", "lean_kernel_executed": False, "kernel_sec": 0.0}
    if LEAN_FORBIDDEN_TOKEN_RE.search(cleaned) or re.search(r"^\s*#exit\b|\b(?:Classical\.choice|noncomputable)\b", cleaned, re.MULTILINE):
        return {"verified": False, "status": "error", "code": "forbidden-lean-token", "lean_kernel_executed": False, "kernel_sec": 0.0}
    if len(re.findall(r"^\s*#eval\b", cleaned, re.MULTILINE)) != 1 or not lean_src.rstrip().endswith(f'#eval IO.println "{sentinel}"'):
        return {"verified": False, "status": "error", "code": "sentinel-tamper", "lean_kernel_executed": False, "kernel_sec": 0.0}
    lean_bin = find_lean_binary() if run_kernel else None
    if not lean_bin:
        return {"verified": True, "status": "static-only", "code": "ok-no-lean-binary", "lean_kernel_executed": False, "axioms": [], "kernel_sec": 0.0}
    with tempfile.TemporaryDirectory(prefix="wp11_lean_") as tmp:
        lp = Path(tmp) / f"{thm_name}.lean"
        lp.write_text(lean_src, encoding="utf-8")
        t0 = time.perf_counter()
        proc = subprocess.run([lean_bin, str(lp)], capture_output=True, text=True, timeout=75, check=False)
        ksec = time.perf_counter() - t0
    out, lines = (proc.stdout or "") + "\n" + (proc.stderr or ""), [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
    matches = list(AXIOM_REPORT_RE.finditer(out))
    if proc.returncode != 0 or not lines or lines[-1] != sentinel or lines.count(sentinel) != 1 or len(matches) != 1 or matches[0].group("name") != thm_name:
        return {"verified": False, "status": "error", "code": "lean-kernel-or-sentinel-failed", "lean_kernel_executed": True, "kernel_sec": ksec}
    axioms = [a.strip() for a in (matches[0].group("axioms") or "").split(",") if a.strip()]
    if any(ax not in CONSTRUCTIVE_AXIOMS for ax in axioms):
        return {"verified": False, "status": "error", "code": "non-constructive-or-custom-axiom", "lean_kernel_executed": True, "axioms": axioms, "kernel_sec": ksec}
    return {"verified": True, "status": "ok", "code": "ok", "lean_kernel_executed": True, "axioms": axioms, "kernel_sec": ksec}

def exact_block_tree_ground_state(cpx: SignedComplex2D, blocks: list[tuple[int, ...]]) -> float:
    ej = {(min(u, v), max(u, v)): float(j) for (u, v), j in zip(cpx.edges, cpx.couplings)}
    states = [np.array([[(1.0 if (m >> i) & 1 else -1.0) for i in range(len(b))] for m in range(1 << len(b))], dtype=np.float64) for b in blocks]
    msg = [np.zeros(1 << len(b), dtype=np.float64) for b in blocks]
    for bi, b in enumerate(blocks):
        for i, j in itertools.combinations(range(len(b)), 2):
            msg[bi] -= ej.get((min(b[i], b[j]), max(b[i], b[j])), 0.0) * states[bi][:, i] * states[bi][:, j]
    for ci in range(len(blocks) - 1, 0, -1):
        cb = blocks[ci]
        p_idx = next(pi for pi in range(ci) if any((min(u, v), max(u, v)) in ej for u in blocks[pi] for v in cb))
        cross = np.zeros((1 << len(blocks[p_idx]), 1 << len(cb)), dtype=np.float64)
        for pi_v, u in enumerate(blocks[p_idx]):
            for ci_v, v in enumerate(cb):
                cross -= ej.get((min(u, v), max(u, v)), 0.0) * np.outer(states[p_idx][:, pi_v], states[ci][:, ci_v])
        msg[p_idx] += np.min(cross + msg[ci][None, :], axis=1)
    return float(np.min(msg[0]))

def _build_stratum_instance(idx: int, mattis_ferro: bool = False) -> tuple[str, SignedComplex2D, list[tuple[int, ...]]]:
    rng, k7s = np.random.default_rng(BASE_SEED + (5000 + idx if mattis_ferro else idx)), lambda m: [tuple(range(7 * b, 7 * b + 7)) for b in range(m)]
    specs = [("K7_Bridge_18", 18, k7s(2) + [(13, 14, 15, 16, 17)], k7s(2) + [(14, 15, 16, 17)], ["k7", "k7", "k5"], [(6, 7)]), ("K7_Chain_26", 26, k7s(3) + [(21, 22, 23, 24, 25)], k7s(3) + [(21, 22, 23, 24, 25)], ["k7"] * 3 + ["k5"], [(6, 7), (13, 14), (20, 21)]), ("K7_Star_32", 32, k7s(4) + [(28, 29, 30, 31)], [(28, 29, 30, 31)] + k7s(4), ["k7"] * 4 + ["c4m"], [(0, 28), (7, 29), (14, 30), (21, 31)]), ("K7_K9_Hybrid_40", 40, k7s(3) + [tuple(range(21, 30)), tuple(range(30, 39)), (39,)], k7s(3) + [tuple(range(21, 30)), tuple(range(30, 39)), (39,)], ["k7"] * 3 + ["k9", "k9", "p1"], [(6, 7), (13, 14), (20, 21), (29, 30), (38, 39)])]
    sname, n, c_blocks, dp_blocks, kinds, bridges = specs[3 if mattis_ferro else (idx // 25)]
    ej, sgn = {}, (1.0 if mattis_ferro else -1.0)
    for b, kd in zip(c_blocks, kinds):
        mb = float(rng.choice([0.75, 0.875, 1.0]))
        if kd in ("k5", "k7", "k9"):
            for u, v in itertools.combinations(b, 2):
                ej[(min(u, v), max(u, v))] = sgn * mb
            if not mattis_ferro:
                perm = list(rng.permutation(b))
                for p in range(0, min(6, len(b) - 1), 2):
                    ej[(min(int(perm[p]), int(perm[p + 1])), max(int(perm[p]), int(perm[p + 1])))] -= float(rng.choice([0.0, 0.125, 0.25]))
        elif kd == "c4m":
            for (u, v), cs in zip([(b[0], b[1]), (b[1], b[2]), (b[2], b[3]), (b[0], b[3])], [1.0] * 4 if mattis_ferro else [-1.0, -1.0, -1.0, 1.0]):
                ej[(min(u, v), max(u, v))] = cs * mb
    for u, v in bridges:
        ej[(min(u, v), max(u, v))] = (1.0 if mattis_ferro else float(rng.choice([-1.0, 1.0]))) * float(rng.choice([0.75, 1.0]))
    edges = tuple(sorted(ej.keys()))
    return sname, apply_z2_gauge(SignedComplex2D(f"{sname}_{idx}", n, edges, (), np.array([ej[e] for e in edges])), rng.choice([-1.0, 1.0], size=n)), dp_blocks

def _packet_for_complex(cpx: SignedComplex2D, thm_name: str, seed: int, level: int = 4) -> dict[str, Any]:
    cert = solve_hypermetric_l4_sos(cpx, level=level)
    pt_res, gr_res = parallel_tempering_sa(cpx, np.random.default_rng(seed), n_sweeps=55), greedy_one_two_flip(cpx, np.random.default_rng(seed + 13), n_restarts=10)
    best_spin = pt_res.spins if pt_res.discrete_energy <= gr_res.discrete_energy else gr_res.spins
    e_best, flow = ising_discrete_energy(cpx, best_spin), DyadicRealNVP(dim=cpx.n_vertices, target_spin=best_spin, seed=seed)
    m_iv, _ = flow.forward_interval(np.zeros(cpx.n_vertices, dtype=np.float64))
    e_iv = OutwardIv.point(0.0)
    for (u, v), j_raw in zip(cpx.edges, cpx.couplings):
        e_iv = e_iv - OutwardIv.point(float(j_raw)) * (m_iv[u] * m_iv[v])
    sentinel = f"{SENTINEL_PREFIX}{hashlib.sha256(f'{thm_name}:{seed}'.encode()).hexdigest()[:16]}"
    w_flat = [float(x) for arr in flow.all_weight_lists().values() for x in np.asarray(arr).ravel()]
    return {"sos_cert": cert, "e_best_spin": e_best, "f_var_interval": [e_iv.lo, e_iv.hi], "flow_dyadic_weights": w_flat, "thm_name": thm_name, "sentinel": sentinel, "lean_source": render_lean4_reflective_module(cert, thm_name, sentinel)}

def verify_wp11_l4_bracket(packet: dict[str, Any], run_lean_kernel: bool = False) -> dict[str, Any]:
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

def _canonical_hypermetric_benchmarks() -> dict[str, tuple[SignedComplex2D, list[tuple[int, ...]]]]:
    k7_e, k9_e = tuple(itertools.combinations(range(7), 2)), tuple(itertools.combinations(range(9), 2))
    ep_j = {**{e: -1.0 for e in set(k7_e) | set(itertools.combinations(range(5, 12), 2))}, (5, 6): -2.0}
    ep_e, tb_e = tuple(sorted(ep_j.keys())), tuple(sorted(set(k7_e) | set(itertools.combinations(range(6, 13), 2))))
    sb_dp = [tuple(range(7 * b, 7 * b + 7)) for b in range(5)] + [(35, 36, 37, 38, 39)]
    sb_j = {**{e: -1.0 for b in range(5) for e in itertools.combinations(range(7 * b, 7 * b + 7), 2)}, **{(u, v): -1.0 for u, v in [(6, 7), (13, 14), (20, 21), (27, 28)]}}
    for e in itertools.combinations((33, 34, 35, 36, 37, 38, 39), 2):
        sb_j[e] = sb_j.get(e, 0.0) - 1.0
    sb_e = tuple(sorted(sb_j.keys()))
    return {"K_7": (SignedComplex2D("K_7", 7, k7_e, (), -np.ones(21)), [tuple(range(7))]), "K7_EdgePaste_12": (SignedComplex2D("K7_EdgePaste_12", 12, ep_e, (), np.array([ep_j[e] for e in ep_e])), [tuple(range(7)), (7, 8, 9, 10, 11)]), "K7_TwoBlock_13": (SignedComplex2D("K7_TwoBlock_13", 13, tb_e, (), -np.ones(len(tb_e))), [tuple(range(7)), tuple(range(7, 13))]), "K7_SixBlock_40": (SignedComplex2D("K7_SixBlock_40", 40, sb_e, (), np.array([sb_j[e] for e in sb_e])), sb_dp), "K_9": (SignedComplex2D("K_9", 9, k9_e, (), -np.ones(36)), [tuple(range(9))])}

def verify_h2_lean4_benchmarks(run_lean_kernel: bool = True) -> dict[str, Any]:
    canon = _canonical_hypermetric_benchmarks()
    items = [("K_7", canon["K_7"][0]), ("K7_EdgePaste_12", canon["K7_EdgePaste_12"][0]), ("K7_TwoBlock_13", canon["K7_TwoBlock_13"][0]), ("K7_Bridge_18", _build_stratum_instance(0)[1]), ("K7_Chain_26", _build_stratum_instance(25)[1]), ("K7_Star_32", _build_stratum_instance(50)[1]), ("K7_SixBlock_40", canon["K7_SixBlock_40"][0])]
    rows, total_sec, cc_cnt, bad_ax, dis_cnt, ok_cnt = [], 0.0, 0, 0, 0, 0
    for idx, (label, cpx) in enumerate(items):
        pkt = _packet_for_complex(cpx, f"wp11_l4_{label.lower()}", BASE_SEED + 700 + idx, level=4)
        res = verify_wp11_l4_bracket(pkt, run_lean_kernel=run_lean_kernel)
        la, axs = res.get("lean_audit", {}), res.get("lean_audit", {}).get("axioms", [])
        ok_cnt, dis_cnt, cc_cnt, bad_ax, total_sec = ok_cnt + int(bool(res["verified"])), dis_cnt + int(res.get("code") == "oracle-disagreement"), cc_cnt + int("Classical.choice" in axs), bad_ax + int(any(a not in CONSTRUCTIVE_AXIOMS for a in axs)), total_sec + float(la.get("kernel_sec", 0.0))
        rows.append({"name": label, "n_vertices": cpx.n_vertices, "e_l4_sos": round(pkt["sos_cert"]["e_dual_float"], 6), "verified": res["verified"], "axioms": axs, "kernel_sec": round(float(la.get("kernel_sec", 0.0)), 4), "lean_kernel_executed": bool(la.get("lean_kernel_executed", False))})
    return {"verified_count": ok_cnt, "total": len(items), "lean_kernel_executed": bool(rows and all(r["lean_kernel_executed"] for r in rows)), "classical_choice_count": cc_cnt, "custom_or_sorry_axioms": bad_ax, "oracle_disagreements": dis_cnt, "total_kernel_sec": round(total_sec, 4), "benchmarks": rows}

def run_adversarial_mutant_suite(run_lean_kernel: bool = False) -> dict[str, Any]:
    base, rej = _packet_for_complex(_canonical_hypermetric_benchmarks()["K_7"][0], "wp11_mut_k7", BASE_SEED + 900, level=4), 0
    src_edits = {7: lambda s, _: s + "\ntheorem bad_s : 1 = 1 := by sorry\n", 8: lambda s, _: "axiom bad_ax : False\n" + s, 9: lambda s, _: s.replace("rfl", "by native_decide"), 10: lambda _, sn: f'theorem wp11_mut_k7 : True := trivial\n#eval IO.println "{sn}"\n', 11: lambda s, _: s.replace("#print axioms", "#exit\n#print axioms")}
    for mid in range(1, 13):
        p = json.loads(json.dumps(base))
        if mid in (1, 2):
            p["sos_cert"]["sos_terms"][mid - 1][1][-1][1] = -p["sos_cert"]["sos_terms"][0][1][-1][1] if mid == 1 else -1
        elif mid in (3, 4):
            p["sos_cert"]["sos_terms"].append([-1, [[[0], 1]]]) if mid == 4 else p["sos_cert"]["sos_terms"][0].__setitem__(0, -8)
        elif mid in (5, 6):
            p["f_var_interval"] = [p["e_best_spin"] - 1.0, p["e_best_spin"] - 0.5] if mid == 6 else p["f_var_interval"]
            if mid == 5:
                p["sos_cert"]["e_num"] += 1
                p["sos_cert"]["e_dual_rational"] = str(Fraction(p["sos_cert"]["e_num"], p["sos_cert"]["d_scale"]))
        elif mid in src_edits:
            p["lean_source"] = src_edits[mid](p["lean_source"], p["sentinel"])
        else:
            p["lean_source"] = p["lean_source"].replace(f"#print axioms {p['thm_name']}", f"noncomputable def c_wit := Classical.choice ⟨0⟩\ntheorem {p['thm_name']}_c : c_wit = c_wit := rfl\n#print axioms {p['thm_name']}_c")
            p["thm_name"] += "_c"
        rej += int(not verify_wp11_l4_bracket(p, run_lean_kernel=(run_lean_kernel or mid == 12))["verified"])
    p_fn, p_fp = {**json.loads(json.dumps(base)), "force_lean_verdict": False}, {**json.loads(json.dumps(base)), "force_lean_verdict": True}
    p_fp["sos_cert"]["e_num"] += 1
    p_fp["sos_cert"]["e_dual_rational"] = str(Fraction(p_fp["sos_cert"]["e_num"], p_fp["sos_cert"]["d_scale"]))
    od_rej = sum(int(verify_wp11_l4_bracket(op, run_lean_kernel=False)["code"] == "oracle-disagreement") for op in (p_fn, p_fp))
    return {"mutants_rejected": rej, "mutants_total": 12, "oracle_disagreements_rejected": od_rej}

def run_wp11_heptagonal_study(run_lean_kernel: bool = True) -> dict[str, Any]:
    strata: dict[str, list[dict[str, float]]] = {k: [] for k in ("K7_Bridge_18", "K7_Chain_26", "K7_Star_32", "K7_K9_Hybrid_40")}
    valid_b, dom_cnt, gains, fail_l4, fail_l3 = 0, 0, [], 0, 0
    for idx in range(100):
        sname, cpx, blocks = _build_stratum_instance(idx)
        e_gs, pkt_l4, c_l3 = exact_block_tree_ground_state(cpx, blocks), _packet_for_complex(cpx, f"wp11_h1_{idx}", BASE_SEED + 1000 + idx, level=4), solve_hypermetric_l4_sos(cpx, level=3)
        e_l4, e_l3 = float(pkt_l4["sos_cert"]["e_dual_float"]), float(c_l3["e_dual_float"])
        valid_b += int(verify_wp11_l4_bracket(pkt_l4, run_lean_kernel=False)["verified"] and e_l4 <= e_gs + 1e-9 and e_gs <= pkt_l4["e_best_spin"] + 1e-9)
        dom_cnt, fail_l4, fail_l3 = dom_cnt + int(e_l4 >= e_l3 - 0.05), fail_l4 + int((e_gs - e_l4) > 0.15), fail_l3 + int((e_gs - e_l3) > 0.15)
        gains.append(e_l4 - e_l3)
        strata[sname].append({"e_l4": e_l4, "e_l3": e_l3, "gap_l4": e_gs - e_l4, "gap_l3": e_gs - e_l3})
    h2, canon = verify_h2_lean4_benchmarks(run_lean_kernel=run_lean_kernel), _canonical_hypermetric_benchmarks()
    h3: dict[str, Any] = {"K_9_dual_witness": verify_k9_elliptope_dual_ceiling()}
    for name in ("K_7", "K7_EdgePaste_12", "K_9"):
        cpx, blks = canon[name]
        e0, c4, c3 = exact_block_tree_ground_state(cpx, blks), solve_hypermetric_l4_sos(cpx, level=4), solve_hypermetric_l4_sos(cpx, level=3)
        h3[name] = {"e_gs_exact": round(e0, 6), "e_l4_sos": round(c4["e_dual_float"], 6), "e_l3_sos": round(c3["e_dual_float"], 6), "gap_l4": round(e0 - c4["e_dual_float"], 6), "gap_l3": round(e0 - c3["e_dual_float"], 6)}
    nc1_ok, nc1_max_gap, nc1_max_act = 0, 0.0, 0.0
    for idx in range(20):
        _, mcpx, mblks = _build_stratum_instance(idx, mattis_ferro=True)
        e0, mpkt = exact_block_tree_ground_state(mcpx, mblks), _packet_for_complex(mcpx, f"wp11_nc1_{idx}", BASE_SEED + 3000 + idx, level=4)
        nc1_ok += int(verify_wp11_l4_bracket(mpkt, run_lean_kernel=False)["verified"])
        cs = mpkt["sos_cert"]
        nc1_max_gap, nc1_max_act = max(nc1_max_gap, e0 - cs["e_dual_float"]), max(nc1_max_act, cs["active_heptagonal_weight"] + cs["active_pentagonal_weight"] + cs["active_triangle_weight"])
    dp_err = max(abs(exact_block_tree_ground_state(c, b) - exact_ground_state_ising(c)[0]) for _, c, b in (_build_stratum_instance(i) for i in range(8)))
    mut = run_adversarial_mutant_suite(run_lean_kernel=run_lean_kernel)
    s_table = {sn: {"n_instances": len(r), "mean_gap_l4": round(float(np.mean([x["gap_l4"] for x in r])), 6), "mean_gap_l3": round(float(np.mean([x["gap_l3"] for x in r])), 6), "mean_gain": round(float(np.mean([x["e_l4"] - x["e_l3"] for x in r])), 6), "fail_rate_l4": round(float(np.mean([x["gap_l4"] > 0.15 for x in r])), 4), "fail_rate_l3": round(float(np.mean([x["gap_l3"] > 0.15 for x in r])), 4)} for sn, r in strata.items()}
    summary = {"prereg_id": PREREG_ID, "h1": {"valid_two_sided_brackets": valid_b, "dominance_over_l3_count": dom_cnt, "mean_l4_over_l3_gain": round(float(np.mean(gains)), 6), "p_fail_l4": round(fail_l4 / 100.0, 4), "p_fail_l3": round(fail_l3 / 100.0, 4), "strata": s_table}, "h2_lean_targets": {"verified": h2["verified_count"], "total": h2["total"], "classical_choice_count": h2["classical_choice_count"], "custom_or_sorry_axioms": h2["custom_or_sorry_axioms"], "oracle_disagreements": h2["oracle_disagreements"]}, "h3_canonical": h3, "nc1_mattis": {"verified": nc1_ok, "max_gap": round(nc1_max_gap, 6), "max_active_cut_weight": round(nc1_max_act, 6)}, "nc2_nc3_mutants": mut, "nc4_max_dp_vs_bruteforce_err": round(float(dp_err), 12)}
    lk = bool(h2["lean_kernel_executed"])
    return {**summary, "lean_kernel_executed": lk, "verification_mode": "lean_kernel_4.26.0" if lk else "static_oracle_only_no_lean_kernel", "h2_benchmarks": h2, "summary_sha256": hashlib.sha256(json.dumps(summary, sort_keys=True).encode("utf-8")).hexdigest()}
