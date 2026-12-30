"""Consigne A / WP4 : F2 puis indices negatifs, sommets dupliques, aretes repetees. usage: wp4_forge.py <worktree>"""
import sys,copy,json; W=sys.argv[1]; sys.path.insert(0,W)
from fractions import Fraction as Fr
from experiments.wp4_frustrated_ising.certified_ising_dual import _rehash,build_certified_ising_bracket,build_frustrated_triangular_ladder,verify_dual_certificate as V
import itertools
base=build_certified_ising_bracket(build_frustrated_triangular_ladder(12),seed=20261228)
def gs(c):
    n=int(c["n_vertices"]);E=[tuple(map(int,e)) for e in c["edges"]];J=[Fr(x) for x in c["couplings"]]
    return float(min(-sum(j*(1 if (m>>u&1)==(m>>v&1) else -1) for (u,v),j in zip(E,J)) for m in range(1<<(n-1))))
def run(name,f,note=""):
    c=copy.deepcopy(base)
    try:
        f(c); c=_rehash(c)
        try: r=V(c); s=r["status"]+" : "+r["reason"]
        except Exception as e: s="EXCEPTION "+type(e).__name__+": "+str(e)
        x=""
        if s.startswith("VERIFIED"):
            try: x=f" | dual={float(Fr(c['e_dual_rational']))} E0={gs(c)} f_upper={c['f_var_upper']}"
            except Exception as e: x=" | E0 indefini "+repr(e)
        print(f"{name:52s} {s}{x}")
    except Exception as e: print(name,"ERREUR DE SCRIPT",repr(e))
print("n",base["n_vertices"],"aretes",len(base["edges"]),"motifs",len(base["motifs"]),"cles",sorted(base)); print("motif0",base["motifs"][0])
def F2(c):
    for k in("edges","couplings","residuals"): c[k]=c[k][:-1]
run("temoin valide",lambda c:None); run("F2 derniere arete retiree",F2)
def neg(c): 
    m=c["motifs"][-1]["edges"][-1]; m["edge_idx"]-=len(c["edges"])
run("edge_idx negatif (alias python)",neg)
def allneg(c):
    for m in c["motifs"]:
        for e in m["edges"]: e["edge_idx"]-=len(c["edges"])
run("tous edge_idx negatifs",allneg)
def big(c): c["motifs"][0]["edges"][0]["edge_idx"]=10**6
run("edge_idx trop grand",big)
def nv(c): c["edges"][0]=[-1,c["edges"][0][1]]
run("sommet d'arete negatif",nv)
def mvneg(c): c["motifs"][0]["vertices"][0]=-1
run("sommet de motif negatif",mvneg)
def dupv(c): c["motifs"][0]["vertices"].append(c["motifs"][0]["vertices"][0])
run("sommet de motif duplique",dupv)
def dupme(c): c["motifs"][0]["edges"].append(copy.deepcopy(c["motifs"][0]["edges"][0]))
run("arete repetee dans un motif",dupme)
def dupge(c): c["edges"].append(list(c["edges"][0]));c["couplings"].append("0");c["residuals"].append("0")
run("arete globale repetee, couplage 0",dupge)
def dupge2(c): c["edges"].append(list(c["edges"][0]));c["couplings"].append("1");c["residuals"].append("1"); c["e_dual_rational"]=str(Fr(c["e_dual_rational"])-1); c["e_dual_float"]-=1
run("arete globale repetee, couplage 1, dual ajuste",dupge2)
def opp(c):
    e=c["edges"][0]
    c["edges"].append([e[1],e[0]]);c["couplings"].append("0");c["residuals"].append("0")
run("arete repetee en sens inverse",opp)
def fl(c): c["motifs"][0]["edges"][0]["edge_idx"]+=0.9
run("edge_idx non entier (+0.9)",fl)
def fv(c): c["edges"][0][1]+=0.7
run("sommet d'arete non entier (+0.7)",fv)
def st(c): c["motifs"][0]["edges"][0]["edge_idx"]=str(c["motifs"][0]["edges"][0]["edge_idx"])
run("edge_idx en chaine",st)
def inf(c): c["n_vertices"]=float("inf")
run("n_vertices infini",inf)
def finf(c): c["motifs"][0]["weight"]=float("inf")
run("poids de motif infini",finf)
def none(c): c["realnvp_weights"]=[]
run("realnvp_weights en liste",none)
def nomot(c): c["motifs"]=None
run("motifs absents (None)",nomot)
def notdict(c): c["lean_proof_obligation"]={"snippet":"","axioms":[]}
run("preuve Lean vide",notdict)
def lowf(c): c["f_var_interval"]=[float(Fr(c["e_dual_rational"]))]*2; c["f_var_upper"]=float(Fr(c["e_dual_rational"]))
run("borne haute = borne duale (sous E0)",lowf)
def nosam(c): c["sample_enclosures"]=[]
run("aucun echantillon",nosam)
