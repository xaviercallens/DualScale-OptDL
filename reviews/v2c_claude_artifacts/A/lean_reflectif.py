"""Consigne A / WP7, WP9, WP11 : que rend H2 ? usage: lean_reflectif.py <worktree> <7|9|11>"""
import sys,json; sys.path.insert(0,sys.argv[1]); k=sys.argv[2]
if k=="7":
    import experiments.wp7_lasserre_reflective_sos.lasserre_reflective_sos as m
    print("lean:",m.find_lean_binary()); print(json.dumps(m.verify_h2_lean4_benchmarks(run_lean_kernel=True)))
else:
    if k=="9": import experiments.wp9_hypermetric_l3_sos.hypermetric_l3_sos as m
    else: import experiments.wp11_heptagonal_l4_sos.heptagonal_l4_sos as m
    print("lean:",m.find_lean_binary()); f=[getattr(m,n) for n in dir(m) if n.startswith("verify_") and "h2" in n.lower() or n.startswith("run_") and "lean" in n.lower()]; print([x.__name__ for x in f])
    r=f[0](run_lean_kernel=True); print({a:b for a,b in r.items() if a!="benchmarks"}); print([(x["name"],x["verified"],x["lean_kernel_executed"],x["kernel_sec"]) for x in r["benchmarks"]])
