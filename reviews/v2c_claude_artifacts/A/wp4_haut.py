"""Mutant propre WP4 : borne haute fausse, sous le vrai fondamental, avec borne duale affaiblie. usage: <worktree>"""
import sys,copy; sys.path.insert(0,sys.argv[1])
from fractions import Fraction as F
from experiments.wp4_frustrated_ising.certified_ising_dual import _rehash,build_certified_ising_bracket as B,build_frustrated_triangular_ladder as L,verify_dual_certificate as V
c=copy.deepcopy(B(L(12),seed=20261228)); print("E0 vrai",c["e_gs_exact"],"dual",c["e_dual_rational"],"haut",c["f_var_upper"])
m=c["motifs"][0]; m["e_min"]=str(F(m["e_min"])-4); d=F(c["e_dual_rational"])-4*F(m["weight"]); c["e_dual_rational"]=str(d); c["e_dual_float"]=float(d)
c["f_var_interval"]=[float(d)+.5]*2; c["f_var_upper"]=float(d)+.5
print("encadrement annonce [",float(d),",",c["f_var_upper"],"] ->",V(_rehash(c)))
