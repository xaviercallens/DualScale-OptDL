"""PR 64 : nouveaux mutants WP4 et WP4b. usage: <arbre>"""
import sys,copy,json,hashlib; sys.path.insert(0,sys.argv[1])
from experiments.wp4_frustrated_ising.certified_ising_dual import _rehash,build_certified_ising_bracket as B,build_frustrated_triangular_ladder as L,verify_dual_certificate as V
from experiments.wp4b_leanflow_bridge.leanflow_sdp_sos_bridge import build_and_verify_wp4b_bracket as B4,verify_wp4b_bracket as V4
c=B(L(12),seed=20261228); print("temoin",V(c)["status"],"E0",c["e_gs_exact"],"dual",c["e_dual_rational"],"haut",c["f_var_upper"],[k for k in c])
def t(n,f):
    q=copy.deepcopy(c)
    try: f(q); r=V(_rehash(q)); print(f"{n:46s}",r["status"],r.get("reason"))
    except Exception as e: print(f"{n:46s} EXCEPTION {type(e).__name__} {e}")
t("e_gs_exact faux (-5 au lieu du vrai)",lambda q:q.update(e_gs_exact=-5.0)); t("e_gs_exact sous la borne duale",lambda q:q.update(e_gs_exact=-99.0))
t("haut abaisse de 1e-9",lambda q:q.update(f_var_upper=min(s["energy_iv"][1] for s in q["sample_enclosures"])-1e-9,f_var_interval=[q["f_var_interval"][0],min(s["energy_iv"][1] for s in q["sample_enclosures"])-1e-9]))
t("poids modifie, bornes inchangees",lambda q:q["realnvp_weights"]["b_t2"].__setitem__(0,q["realnvp_weights"]["b_t2"][0]+4.0))
t("couplage non representable (1/3)",lambda q:q["couplings"].__setitem__(0,"1/3") if "couplings" in q else None)
t("z enorme",lambda q:q["sample_enclosures"][0].update(z=[1e308]*q["n_vertices"])); t("snippet = theorem x : True := trivial",lambda q:q["lean_proof_obligation"].update(snippet="theorem x : True := trivial"))
t("dyadic_bits = 2000",lambda q:q.update(dyadic_bits=2000))
b=B4(L(12),seed=20261228); print("temoin 4b",V4(b,target_cpx=L(12)),[k for k in b])
def u(n,f):
    q=copy.deepcopy(b); f(q); q["sha256"]=hashlib.sha256(json.dumps({k:v for k,v in q.items() if k!="sha256"},sort_keys=True,separators=(",",":")).encode()).hexdigest(); print(f"{n:46s}",V4(q,target_cpx=L(12)),"| sans cible",V4(q)["verified"])
u("4b energie spin fausse (dans l'intervalle)",lambda q:q.update({k:float(q["sos"]["e_sdp_sos_float"]) for k in q if "hodge" in k or "hod" in k})); u("4b haut -0.5",lambda q:(q["f_iv"].__setitem__(1,q["f_iv"][1]-.5),q.update(f_realnvp_hi=q["f_iv"][1])))
