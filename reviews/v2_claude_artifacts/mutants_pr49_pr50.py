"""V2 counterfactual mutants (Claude) on DualScale-OptDL PR #49 (WP14, 78cc3ed) and PR #50 (WP15, de045fe)."""
import json, os, subprocess, sys, time
D = sys.argv[1]; OUT = sys.argv[2]
ENV = dict(os.environ, CUDA_VISIBLE_DEVICES="", PATH=os.path.expanduser("~/.elan/bin") + ":/usr/local/bin:/usr/bin:/bin")
W14 = ("taskset -c 4 nice -n 19 python3 -c \"from experiments.wp14_gauss_bonnet_eisenstein import gauss_bonnet_eisenstein as m; "
       "r=m.run_wp14_lean_and_mutant_suite(run_lean_kernel=True); print(r); assert r['base_verified'] and r['theorems_checked']==14\"")
W15 = "taskset -c 4 nice -n 19 python3 -m pytest -q -p no:cacheprovider experiments/wp15_ihara_tap_highgirth/"
MUT = [
  ("pr49", "WP14-M1 sphere defect charge 12 -> 11", "experiments/wp14_gauss_bonnet_eisenstein/gauss_bonnet_eisenstein_lean4.txt",
   "    defectCharge zs = 12 := by\n  have h := gauss_bonnet_defect_charge zs E F hhand hface", "    defectCharge zs = 11 := by\n  have h := gauss_bonnet_defect_charge zs E F hhand hface", W14),
  ("pr49", "WP14-M2 Loeschian zero set weakened to a = 0", "experiments/wp14_gauss_bonnet_eisenstein/gauss_bonnet_eisenstein_lean4.txt",
   "loesch a b = 0 ↔ (a = 0 ∧ b = 0)", "loesch a b = 0 ↔ a = 0", W14),
  ("pr50", "WP15-M1 girth off by one", "experiments/wp15_ihara_tap_highgirth/ihara_tap_highgirth.py",
   "best = min(best, du + dist[v] + 1)", "best = min(best, du + dist[v] + 2)", W15),
  ("pr50", "WP15-M2 gate accepts girth 6", "experiments/wp15_ihara_tap_highgirth/ihara_tap_highgirth.py",
   "or girth_s5 < 8 or", "or girth_s5 < 6 or", W15),
]
res = []
for wt, mid, f, old, new, cmd in MUT:
    W = os.path.join(D, wt); p = os.path.join(W, f); orig = open(p, encoding="utf-8").read()
    if orig.count(old) != 1:
        res.append({"pr": wt, "id": mid, "verdict": "NOT_APPLIED", "why": f"anchor x{orig.count(old)}"}); print(mid, "NOT_APPLIED", flush=True); continue
    open(p, "w", encoding="utf-8").write(orig.replace(old, new)); t0 = time.time()
    try:
        r = subprocess.run(["bash", "-c", cmd], cwd=W, env=ENV, capture_output=True, text=True, timeout=3600); rc, tail = r.returncode, (r.stdout + r.stderr)[-500:]
    finally:
        open(p, "w", encoding="utf-8").write(orig)
    res.append({"pr": wt, "id": mid, "file": f, "exit": rc, "verdict": "KILLED" if rc else "SURVIVED", "seconds": round(time.time() - t0, 1), "tail": tail})
    print(time.strftime("%H:%M:%S"), mid, res[-1]["verdict"], rc, flush=True)
    json.dump(res, open(OUT, "w"), indent=1, ensure_ascii=False)
for wt in ("pr49", "pr50"):
    assert subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=os.path.join(D, wt), capture_output=True, text=True).stdout.strip() == ""
print("worktrees restored")
