"""PR 70 : mutants neufs du relecteur. usage: mutants_neufs.py <arbre>"""
import sys,copy,json,hashlib,math; sys.path.insert(0,sys.argv[1])
import numpy as np
from experiments.wp4_frustrated_ising.certified_ising_dual import _rehash,build_certified_ising_bracket as B,build_frustrated_triangular_ladder as L,verify_dual_certificate as V
from experiments.wp4b_leanflow_bridge.leanflow_sdp_sos_bridge import build_and_verify_wp4b_bracket as B4,verify_wp4b_bracket as V4
print("== WP4")
for n in (12,24):
    c=B(L(n),seed=20261228); print("temoin N",n,V(c)["status"],"E0",c["e_gs_exact"],"dual",c["e_dual_rational"],"best",c["e_best_spin"],"haut",round(c["f_var_upper"],3))
    def t(nom,f):
        q=copy.deepcopy(c); f(q); r=V(_rehash(q)); print(f"  N={n} {nom:42s}",r["status"],r.get("reason"))
    m=(float(c["e_gs_exact"])+c["f_var_upper"])/2
    t("e_gs_exact faux, dans l'encadrement",lambda q:q.update(e_gs_exact=m,e_best_spin=m))
    t("e_best_spin seul faux, dans l'encadrement",lambda q:q.update(e_best_spin=m))
    t("e_best_spin non atteignable (impair/2)",lambda q:q.update(e_best_spin=float(c["e_gs_exact"])+.25))
print("== WP4b")
b=B4(L(12),seed=20261228)
def u(nom,f):
    q=copy.deepcopy(b); f(q); q["sha256"]=hashlib.sha256(json.dumps({k:v for k,v in q.items() if k!="sha256"},sort_keys=True,separators=(",",":")).encode()).hexdigest(); print(f"  {nom:46s}",V4(q,target_cpx=L(12)))
print("  E0",b["e_gs_exact"],"hodge",b["e_hodge"],"sdp",b["sos"]["e_sdp_sos_float"])
u("e_hodge faux, spins vrais",lambda q:q.update(e_hodge=float(q["sos"]["e_sdp_sos_float"])))
u("e_gs_exact faux (+0.5)",lambda q:q.update(e_gs_exact=q["e_gs_exact"]+.5))
u("e_gs_exact = borne duale",lambda q:q.update(e_gs_exact=float(q["sos"]["e_sdp_sos_float"])))
print("== WP13 verify_wp13_receipt")
import experiments.wp13_parrinello_rahman_swarm.parrinello_rahman_swarm as M
e1,e2=np.array([1.,0]),np.array([.5,.5*math.sqrt(3)]); bm=np.vstack([6*e1,6*e2])
R=dict(b_mat=bm,target_area=36*M.A2_ATOM_AREA,u_ds=8/math.sqrt(3),evals_used=100,gauge_q=np.eye(8),joules=[1.0])
def w(nom,**k):
    try: print(f"  {nom:46s}",M.verify_wp13_receipt({**R,**k}))
    except Exception as e: print(f"  {nom:46s} EXCEPTION",type(e).__name__,e)
w("temoin"); w("u_ds annonce 6.0, vrai 4.62",u_ds=6.0); w("u_ds NaN",u_ds=float("nan")); w("b_mat NaN",b_mat=np.full((2,2),np.nan)); w("target_area NaN",target_area=float("nan")); w("joules NaN",joules=[float("nan")]); w("evals 650.9",evals_used=650.9); w("gauge NaN",gauge_q=np.full((8,8),np.nan))
print("== WP13 auto-interaction : gradient de cellule contre differences finies")
rng=np.random.default_rng(3)
for (p,q,n) in ((1,1,3),(2,2,5)):
    b0=np.vstack([1.5*p*e1+[0,.0],1.4*q*e2]); s=rng.uniform(size=(n,2)); f=lambda B:M.yukawa_cell_energy_grad(s,B,2.0,shifts=M._SHIFTS2,include_self_images=True)
    _,g,vir=f(b0); h=1e-6; num=np.zeros((2,2))
    for i in range(2):
        for j in range(2):
            E=np.zeros((2,2)); E[i,j]=h; num[i,j]=(f(b0@(np.eye(2)+E))[0]-f(b0@(np.eye(2)-E))[0])/(2*h)
    print("  ecart max",float(np.max(np.abs(num-vir))),"| echelle",float(np.max(np.abs(num))))
