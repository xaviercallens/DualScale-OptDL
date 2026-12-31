"""H3 : ablation ancre/poids, autres attaques, autre travailleur ; NC2. Usage : python3 h3_nc.py ARBRE"""
import inspect, json, sys
sys.path.insert(0, sys.argv[1])
import numpy as np
import experiments.wp13_parrinello_rahman_swarm.parrinello_rahman_swarm as M

src = inspect.getsource(M._run_k8_trial)
def sub(s, a, b):
    assert s.count(a) >= 1, a
    return s.replace(a, b)
src = sub(src, "def _run_k8_trial(idx: int)", "def trial(idx, attack, W, jbad)")
src = sub(src, "(-1.6 * (xk @ w_star.T) + rng.normal(0.0, 2.8, size=(28, 16))) if (attacked and k == 0)", "attack(xk, w_star, rng) if (attacked and k in W)")
src = sub(src, "3.2 if (attacked and k == 0) else 1.0", "jbad if (attacked and k in W) else 1.0")
src = sub(src, "(range(1, 8) if attacked else range(8))", "([q for q in range(8) if q not in W] if attacked else range(8))")
i = src.index("    bu, au, _ = merge_k8_swarm"); src = src[:i] + "    return variants(bs, as_, joules, b_srv, a_srv, val_mse, w_star, attacked, hm, W)\n"
ns = dict(vars(M))

def variants(bs, as_, J, bs0, as0, val, w_star, attacked, hm, W):
    # jeu de notation neuf : les poids de Shapley du lot voient le jeu qui sert à la note
    xt = np.random.default_rng(int(1e6 * abs(w_star[0, 0]))).standard_normal((2000, 16))
    test = lambda b, a: float(np.mean((xt @ (b @ a - w_star).T) ** 2))
    med = M.spectral_medoid_canonical_anchor; r = {"attacked": attacked, "hm": hm}
    for name, ref in (("medoid", med), ("anchor0", lambda b, a: (b[0], a[0]))):
        M.spectral_medoid_canonical_anchor = ref
        for e8 in (True, False):
            b, a, w = M.merge_k8_swarm(bs, as_, J, bs0, as0, val, "consensus", use_e8=e8)
            r[f"{name}+shapley{'+e8' if e8 else ''}"] = (val(b, a), test(b, a), max(w[k] for k in W))
        rb, ra = ref(bs, as_); al = [M.align_lora_rebasin(rb, ra, p, q) for p, q in zip(bs, as_)]
        b, a = sum(x[0] for x in al) / 8, sum(x[1] for x in al) / 8
        r[f"{name}+uniform"] = (val(b, a), test(b, a), 1 / 8)
    M.spectral_medoid_canonical_anchor = med
    b, a, _ = M.merge_k8_swarm(bs, as_, J, bs0, as0, val, "unaligned"); r["unaligned+uniform"] = (val(b, a), test(b, a), 1 / 8)
    return r
ns["variants"] = variants; exec(src, ns); trial = ns["trial"]

flip = lambda x, w, g: -1.6 * (x @ w.T) + g.normal(0, 2.8, (28, 16))
ATT = {"signe, travailleur 0 (lot)": (flip, (0,), 3.2), "signe, travailleur 5": (flip, (5,), 3.2),
       "signe, travailleur 5, énergie normale": (flip, (5,), 1.0),
       "bruit pur, travailleur 5": (lambda x, w, g: g.normal(0, 2.8, (28, 16)), (5,), 1.0),
       "échelle x3, travailleur 5": (lambda x, w, g: 3 * (x @ w.T), (5,), 1.0),
       "autre cible, travailleur 5": (lambda x, w, g: x @ np.roll(w, 3, 0).T, (5,), 1.0),
       "discret (cible x0.6), travailleur 5": (lambda x, w, g: 0.6 * (x @ w.T), (5,), 1.0),
       "trois complices, signe": (flip, (2, 5, 6), 1.0), "cinq complices, même fausse cible": (lambda x, w, g: x @ np.roll(w, 3, 0).T, (1, 2, 4, 5, 6), 1.0)}
out = {}
for name, (f, W, j) in ATT.items():
    rs = [trial(i, f, W, j) for i in range(20, 40)]
    out[name] = {k: dict(echec=sum(r[k][0] > .25 for r in rs), mse=round(float(np.mean([r[k][0] for r in rs])), 4), mse_test=round(float(np.mean([r[k][1] for r in rs])), 4),
                 poids_ok=sum(r[k][2] <= .02 for r in rs)) for k in rs[0] if k not in ("attacked", "hm")}
rs = [trial(i, flip, (0,), 3.2) for i in range(20)]
out["sans attaque"] = {k: dict(echec=sum(r[k][0] > .25 for r in rs), mse=round(float(np.mean([r[k][0] for r in rs])), 4), mse_test=round(float(np.mean([r[k][1] for r in rs])), 4)) for k in rs[0] if k not in ("attacked", "hm")}
out["barriere_unaligned_sans_attaque"] = float(np.mean([r["unaligned+uniform"][0] / r["hm"] for r in rs]))
# NC2 : U_DS avant toute descente, puis après
nc = []
for j in range(12):
    s, b = M._sample_sheared_box(24, M.BASE_SEED + 9500 + j)
    c = np.array([[b[0, 0], b[0, 1]], [b[1, 0] + 1.45 * b[0, 0], b[1, 1]]])
    nc.append([M.dualscale_ubowl_metric(x) for x in (b, c, M._relax_cell(s, c, 1.2, 35, .015, 0.0, None, True, False, 0.0)[1], M._relax_cell(s, b, 1.2, 35, .015, 0.0, None, True, False, 0.0)[1])])
out["NC2 moyenne U: tirage, +1.45 ajouté, après descente, descente sans l'ajout"] = [round(float(x), 4) for x in np.mean(nc, 0)]
print(json.dumps(out, indent=1, ensure_ascii=False))
