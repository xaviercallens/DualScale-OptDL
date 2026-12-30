"""Consigne A / WP14. usage: wp14_lean.py <worktree>  (HOME et PATH choisis par l'appelant)"""
import sys,time,json; sys.path.insert(0,sys.argv[1])
import experiments.wp14_gauss_bonnet_eisenstein.gauss_bonnet_eisenstein as g
src=g.LEAN_PATH.read_text(encoding="utf-8")
print("commande :",getattr(g,"resolve_pinned_lean_cmd",g.find_lean_binary)())
t=time.time(); print("suite :",json.dumps(g.run_wp14_lean_and_mutant_suite(run_lean_kernel=True)),round(time.time()-t,1),"s")
print("etage qui rejette chaque mutant du producteur (noyau demande) :")
for n,a,b in g.COUNTERFACTUAL_MUTANTS: print("  ",n,g.audit_lean_source(src.replace(a,b,1),run_lean_kernel=True))
save=g.COUNTERFACTUAL_MUTANTS; g.COUNTERFACTUAL_MUTANTS=()
print("memes mutants, liste textuelle videe :")
for n,a,b in save: print("  ",n,g.audit_lean_source(src.replace(a,b,1),run_lean_kernel=True))
own=[("propre-1 : sphere 12 -> 13","defectCharge zs = 12 :=","defectCharge zs = 13 :="),("propre-2 mod3 ne 2 -> ne 0","loesch a b % 3 ≠ 2 :=","loesch a b % 3 ≠ 0 :="),("propre-3 det 35 -> 34","det2 5 0 (-2) 7 = 35","det2 5 0 (-2) 7 = 34")]
g.COUNTERFACTUAL_MUTANTS=save; print("mutants propres, code intact :")
for n,a,b in own:
    assert src.count(a)==1,n; print("  ",n,g.audit_lean_source(src.replace(a,b,1),run_lean_kernel=True))
