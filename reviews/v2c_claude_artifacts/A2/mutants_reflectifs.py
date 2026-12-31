"""PR 64/65 : mutants des paquets reflectifs (WP7, WP16). usage: <arbre> <7|16> ; avec noyau si Lean est present."""
import sys,copy,re; sys.path.insert(0,sys.argv[1])
if sys.argv[2]=="7":
    import experiments.wp7_lasserre_reflective_sos.lasserre_reflective_sos as m
    c=m._canonical_benchmarks(); n=min(c,key=lambda k:c[k].n_edges); p=m._packet_for_complex(c[n],"mut7",1,True); ker=bool(m.find_lean_binary())
    V=lambda q,k:(lambda r:(r["verified"],r["code"],r["lean_audit"].get("lean_kernel_executed")))(m.verify_wp7_reflective_bracket(q,k)); seal=lambda q:q; en=p["sos_cert"]
    print("instance",n,"E0",p["e_best_spin"],"dual",en["e_dual_rational"],"iv",p["f_var_interval"])
else:
    import experiments.wp16_g4_triplet_capstone.g4_triplet_capstone as m
    cx=m._build_g4_benchmark(0); p=m.build_g4_triplet(cx,"mut16",1); ker=m.resolve_pinned_lean_cmd() is not None; seal=m._seal; en=p["sos_cert"]
    V=lambda q,k:(lambda r:(r["status"],r.get("reason"),r.get("lean_kernel_executed")))(m.verify_g4_triplet(q,cx,k))
    print("instance N",cx.n_vertices,"E",p["e_cand"],"dual",en["e_dual_rational"],"iv",p["f_var_interval"])
print("temoin",V(p,ker))
def t(name,f,k=False):
    q=copy.deepcopy(p)
    try: f(q); print(f"{name:52s}",V(seal(q),k))
    except Exception as e: print(f"{name:52s} EXCEPTION {type(e).__name__} {e}")
def ising0(q):
    s=q["lean_source"]; i=s.index("def evalIsing"); a=re.search(r"\ntheorem checkSOSCert_sound.*?(?=\n(?:theorem|def|set_option|#print|/-|--))",s,re.S)
    s=s.replace(a.group(0),"\ntheorem checkSOSCert_sound (dScale : Nat) (edges : List (Nat × Nat × Int)) (eNum : Int) (sos : List SqTerm)\n    (h : eNum ≤ 0) (s : Nat → Bool) : eNum ≤ Int.ofNat dScale * evalIsing s edges := by simpa [evalIsing] using h")
    d=re.search(r"def evalIsing.*?(?=\n(?:theorem|def))",s,re.S).group(0); cut=s[s.index(d)+len(d):]
    s=s[:s.index(d)]+"def evalIsing (_ : Nat → Bool) (_ : List (Nat × Nat × Int)) : Int := 0"+cut
    s=re.sub(r"\ntheorem evalPoly_isingPoly.*?(?=\ndef )","",s,flags=re.S); s=re.sub(r"(checkSOSCert_sound 1 edges_\S+ \(.*?\) sos_\S+) rfl",r"\1 rfl",s); q["lean_source"]=s
def ising0b(q):  # meme ligne de theoreme, `rfl` prouve h
    ising0(q); q["lean_source"]=q["lean_source"].replace("(h : eNum ≤ 0)","(h : decide (eNum ≤ 0) = true)").replace("using h","using of_decide_eq_true h")
if sys.argv[2]=="7": t("e_best_spin menteur (= borne duale)",lambda q:q.update(e_best_spin=float(en["e_dual_float"])-0)); t("e_best_spin trop haut",lambda q:q.update(e_best_spin=q["f_var_interval"][1]))
t("force_lean_verdict=True",lambda q:q.update(force_lean_verdict=True)); t("force_lean_verdict=False",lambda q:q.update(force_lean_verdict=False))
t("borne haute abaissee de 0.5",lambda q:(q["f_var_interval"].__setitem__(1,q["f_var_interval"][1]-.5),q.update(f_var_upper=q["f_var_interval"][1])))
t("borne haute NaN",lambda q:q.update(f_var_interval=[float("nan")]*2)); t("poids en chaine",lambda q:q["flow_dyadic_weights"].__setitem__(0,"0.5"))
t("poids modifie, borne inchangee",lambda q:q["flow_dyadic_weights"].__setitem__(-1,q["flow_dyadic_weights"][-1]+4.0))
t("source Lean : evalIsing := 0 (statique)",ising0b)
if ker: t("source Lean : evalIsing := 0 (noyau)",ising0b,True)
