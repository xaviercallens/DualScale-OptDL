"""Quel départ gagne dans le bras à cellule variable du lot ? Usage : python3 gagnant.py ARBRE"""
import json, sys
sys.path.insert(0, sys.argv[1])
import experiments.wp13_parrinello_rahman_swarm.parrinello_rahman_swarm as M
log = []; orig = M._relax_cell
def spy(s, b, k, ev, *a):
    r = orig(s, b, k, ev, *a); log.append(r); return r
M._relax_cell = spy; out = {}
for n, o, so in ((36, 0, 300), (37, 600, 700), (35, 800, 900)):
    w = 0
    for i in range(20):
        log.clear(); s0, b0 = M._sample_sheared_box(n, M.BASE_SEED + o + i); M._run_variable_cell_protocol(s0, b0, M.BASE_SEED + so + i, True)
        c = [log[j][2] + .05 * M.dualscale_ubowl_metric(log[j][1]) for j in (2, 5)]; w += c[1] < c[0]
    out[f"N={n} : essais gagnés par le départ construit"] = f"{w}/20"
print(json.dumps(out, ensure_ascii=False, indent=1))
