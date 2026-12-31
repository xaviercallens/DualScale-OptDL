"""N = 35 : cristal A2 exact ? H1 mesuré contre le plancher propre de la boîte fixe. Usage : python3 extra.py ARBRE"""
import json, sys
sys.argv = [sys.argv[0], sys.argv[1]]
sys.path.insert(0, sys.argv[1])
import numpy as np
import experiments.wp13_parrinello_rahman_swarm.parrinello_rahman_swarm as M
e1, e2 = np.array([1.0, 0.0]), np.array([0.5, 0.75 ** .5]); out = {}
for p, q in ((5, 7), (1, 35), (4, 9), (1, 37)):
    n = p * q; b = np.vstack([p * e1, q * e2])
    s = np.array([[i / p, j / q] for i in range(p) for j in range(q)])
    s, br = M.lagrange_gauss_reduce(s, b)
    e, g, _ = M.yukawa_cell_energy_grad(s, br, 2.0, shifts=M._SHIFTS2)
    out[f"A2 exact, N={n}, cellule {p}e1 x {q}e2"] = dict(U_DS=round(M.dualscale_ubowl_metric(br), 4), defauts=M.count_cell_defects(s, br), exces_par_particule=e / n - M.E_A2_REF / 36, grad=float(np.linalg.norm(g)))
# N=35 : issue de chaque essai du lot
r = []
for i in range(20):
    s0, b0 = M._sample_sheared_box(35, M.BASE_SEED + 800 + i)
    s, b, e, _ = M._run_variable_cell_protocol(s0, b0, M.BASE_SEED + 900 + i, True)
    r.append((M.count_cell_defects(s, b), round(e / 35 - M.E_A2_REF / 36, 9), round(M.dualscale_ubowl_metric(b), 4)))
out["N=35, lot : (défauts, excès par particule, U_DS)"] = r
# N=35, départs du lot : une cellule variable déformée ou un cristal exact ?
print(json.dumps(out, indent=1, ensure_ascii=False))
