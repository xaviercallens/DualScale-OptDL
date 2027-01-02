"""H1/H2 : ablation des départs. Usage : python3 h1h2.py CHEMIN_DE_L_ARBRE_RELU"""
import json, math, sys
sys.path.insert(0, sys.argv[1])
import numpy as np
import experiments.wp13_parrinello_rahman_swarm.parrinello_rahman_swarm as M

ORIG_PROTO = M._run_variable_cell_protocol
E_REF = M.E_A2_REF / 36.0

def box(n, seed, dist, pos="grid"):
    """dist='code' : tirage du code ; 'prereg' : alpha~U(1.18,1.48), gamma~U(0.28,0.62), sans signe aléatoire."""
    if dist == "code":
        s, b = M._sample_sheared_box(n, seed)
    else:
        rng = np.random.default_rng(seed)
        al, ga = rng.uniform(1.18, 1.48), rng.uniform(0.28, 0.62)
        b = M._rot_upper(math.sqrt(n * M.A2_ATOM_AREA) * np.array([[al, 0.0], [ga, 1.0 / al]]))
        side = math.ceil(math.sqrt(n))
        g = np.array([[(i % side + 0.5 * ((i // side) & 1)) / side, (i // side) / side] for i in range(n)])
        s = np.mod(g + rng.uniform(-0.06, 0.06, size=(n, 2)), 1.0)
    if pos == "uniform":
        s = np.random.default_rng(seed + 10**6).uniform(size=(n, 2))
    return s, b

def proto(s0, b0, seed, variable, starts):
    """Copie du protocole du lot, seul le choix des départs change (même budget de 650)."""
    rng = np.random.default_rng(seed)
    n, v0 = len(s0), float(np.linalg.det(b0))
    tr = np.column_stack([s0[:, 1], s0[:, 0]])
    red = (lambda s, b: M.lagrange_gauss_reduce(s, b)) if variable else (lambda s, b: (s, b))
    st = {"orig": None, "same": [red(s0, b0), red(tr, b0)]}[starts]
    if st is None:
        return ORIG_PROTO(s0, b0, seed, variable)
    used, c = 0, []
    for sb, bb in st:
        for kap, tmp, stp, lrb, ur in ((0.55, .026, 55, .016, .008), (1.25, .018, 65, .012, .004), (2.0, .010, 85, .009, .0015)):
            sb, bb, eb, ub = M._relax_cell(sb, bb, kap, stp, lrb, tmp, rng, variable, variable, ur, include_self_images=True)
            used += ub
        c.append((eb, sb, bb))
    _, s, b = min(c, key=lambda x: x[0] + 0.05 * M.dualscale_ubowl_metric(x[2]))
    s, b, _, uf = M._relax_cell(s, b, 2.0, max(10, 650 - used - 1), .007, 0.0, None, variable, variable, 0.0, include_self_images=True)
    e, _, _ = M.yukawa_cell_energy_grad(s, b, 2.0, shifts=M._SHIFTS2, include_self_images=True)
    return s, b, e, used + uf + 1

def arm(n, off, soff, variable, starts, dist, pos="grid", runs=20):
    trap = zero = d2 = eq = 0; es = []; us = []; ev = 0
    for i in range(runs):
        s0, b0 = box(n, M.BASE_SEED + off + i, dist, pos)
        s, b, e, u = proto(s0, b0, M.BASE_SEED + soff + i, variable, starts)
        d = M.count_cell_defects(s, b); ex = e - n * E_REF
        U = M.dualscale_ubowl_metric(b if not variable else M.lagrange_gauss_reduce(s, b)[1])
        trap += d > 0 or ex > 1.5e-3; zero += d == 0; d2 += d >= 2; eq += d == 0 and ex <= 1.5e-3
        es.append(e / n); us.append(U); ev = max(ev, u)
    return dict(n=n, variable=variable, starts=starts, dist=dist, pos=pos, trap=trap/runs, zero_defect=zero/runs,
                ge2=d2/runs, zero_defect_and_A2_energy=eq/runs, e_pp=round(float(np.mean(es)), 6), U_max=round(max(us), 4), evals=ev)

def lattice_floor(b, n):
    """Meilleure énergie parmi tous les réseaux à n points contenus dans la boîte b (formes de Hermite)."""
    best = 1e9
    for a in range(1, n + 1):
        if n % a: continue
        d = n // a
        for c in range(a):
            s = np.array([[((i + c * j / d) / a) % 1.0, j / d] for i in range(a) for j in range(d)])
            # réseau engendré par (1/a,0), (c/(a*d),1/d) ; fermé car d*(c/(a d)) = c/a
            best = min(best, M.yukawa_cell_energy_grad(s, b, 2.0, shifts=M._SHIFTS2, include_self_images=True)[0])
    return best

out = {}
for dist in ("code", "prereg"):
    U = [M.dualscale_ubowl_metric(box(36, M.BASE_SEED + i, dist)[1]) for i in range(20)]
    fl = [lattice_floor(box(36, M.BASE_SEED + i, dist)[1], 36) - M.E_A2_REF for i in range(20)]
    out["initial_U_" + dist] = [round(min(U), 3), round(max(U), 3), sum(5.4 <= u <= 9.5 for u in U)]
    out["fixed_cell_best_lattice_excess_" + dist] = [min(fl), float(np.median(fl)), sum(f > 1.5e-3 for f in fl)]
R = out["arms"] = []
for dist, pos in (("code", "grid"), ("prereg", "grid"), ("prereg", "uniform")):
    for a in ((36, 0, 300, False, "same"), (36, 0, 300, True, "orig"), (36, 0, 300, True, "same"),
              (37, 600, 700, True, "orig"), (37, 600, 700, True, "same"), (35, 800, 900, True, "orig"), (35, 800, 900, True, "same")):
        R.append(arm(*a, dist, pos)); print(json.dumps(R[-1]), file=sys.stderr, flush=True)
print(json.dumps(out, indent=1))
