"""V2 counterfactual mutants (Claude) on DualScale-OptDL v0.2.0-exploratory. Each mutant is applied in a separate worktree,
the named check is run, and the file is restored. KILLED = the check fails (non-zero exit), SURVIVED = it still passes."""
import json, os, subprocess, sys, time
W = sys.argv[1]; OUT = sys.argv[2]
ENV = dict(os.environ, CUDA_VISIBLE_DEVICES="", CARGO_TARGET_DIR=os.path.join(os.path.dirname(W), "cargo_target_mut"),
           PATH=os.path.expanduser("~/.elan/bin") + ":" + os.path.expanduser("~/.cargo/bin") + ":/usr/local/bin:/usr/bin:/bin")
PY = "taskset -c 5 nice -n 19 python3"
LEAN = "cd lean && taskset -c 5 nice -n 19 lake env lean DualScaleOptDL/DualScaleTrace.lean"
RUST = "cd rust && taskset -c 5 nice -n 19 cargo test --release -q"
MUTANTS = [
  # layer, id, file, old, new, check
  ("lean", "L1 dual-scale bound raised 2 -> 3", "lean/DualScaleOptDL/DualScaleTrace.lean",
   "theorem circle_dual_scale_ge_two (g : Rat) (hg : 0 < g) : (2 : Rat) ≤", "theorem circle_dual_scale_ge_two (g : Rat) (hg : 0 < g) : (3 : Rat) ≤", LEAN),
  ("lean", "L2 strict inequality reversed", "lean/DualScaleOptDL/DualScaleTrace.lean",
   "theorem dualScale_two_gt_two : (2 : Rat) < (2 : Rat) + (2 : Rat)⁻¹", "theorem dualScale_two_gt_two : (2 : Rat) + (2 : Rat)⁻¹ < (2 : Rat)", LEAN),
  ("rust", "R1 interval sub pairs lo with rhs.lo", "rust/src/interval.rs",
   "Self::new((self.lo - rhs.hi).next_down(), (self.hi - rhs.lo).next_up())", "Self::new((self.lo - rhs.lo).next_down(), (self.hi - rhs.hi).next_up())", RUST),
  ("rust", "R2 interval add loses outward rounding on hi", "rust/src/interval.rs",
   "Self::new((self.lo + rhs.lo).next_down(), (self.hi + rhs.hi).next_up())", "Self::new((self.lo + rhs.lo).next_down(), self.hi + rhs.hi)", RUST),
  ("python-wp2", "P1 E8 quantizer replaced by Z8", "experiments/wp2_grokking_occam_probe/dualscale_svd.py",
   "def quantize_e8(x: np.ndarray, scale: float = 1.0) -> np.ndarray:", "def quantize_e8(x: np.ndarray, scale: float = 1.0) -> np.ndarray:\n    return quantize_z8(x, scale)\n\n\ndef _unused_e8(x: np.ndarray, scale: float = 1.0) -> np.ndarray:",
   PY + " -m pytest -q -p no:cacheprovider experiments/wp2_grokking_occam_probe/test_wp2.py"),
  ("python-wp12", "P2 plaquette frustration sign inverted", "experiments/wp12_gpu_hodge_scale/gpu_hodge_scale.py",
   "ff = 0.5 * (1.0 - prod)", "ff = 0.5 * (1.0 + prod)",
   PY + " -m pytest -q -p no:cacheprovider experiments/wp12_gpu_hodge_scale/test_gpu_hodge_scale.py"),
  ("python-wp4", "P3 frustrated-cycle verifier accepts a negative motif weight", "experiments/wp4_frustrated_ising/certified_ising_dual.py",
   "            if w_p < 0:\n                return reject(", "            if False:\n                return reject(",
   PY + " -m pytest -q -p no:cacheprovider experiments/wp4_frustrated_ising/"),
  ("gate", "G1 one byte of the WP1 receipt changed", "lean/receipts/wp1_lean_receipt.json", None, None,
   PY + " scripts/gate_exploratory.py --strict && sha256sum -c --quiet SHA256SUMS.txt"),
  ("gate", "G2 WP2 pre-registration edited", "prereg/DSDL-WP2-01.json", None, None,
   PY + " scripts/gate_exploratory.py --strict && sha256sum -c --quiet SHA256SUMS.txt"),
]
res = []
for layer, mid, f, old, new, cmd in MUTANTS:
    p = os.path.join(W, f); orig = open(p, "rb").read()
    if old is None:  # byte-level edit of a sealed file
        t = orig.decode(); i = max(t.find('"'), 0) + 1
        mutated = (t[:i] + ("X" if t[i] != "X" else "Y") + t[i + 1:]).encode()
    else:
        t = orig.decode()
        if t.count(old) != 1:
            res.append({"layer": layer, "id": mid, "verdict": "NOT_APPLIED", "why": f"anchor found {t.count(old)} times"}); continue
        mutated = t.replace(old, new).encode()
    open(p, "wb").write(mutated)
    t0 = time.time()
    try:
        r = subprocess.run(["bash", "-c", cmd], cwd=W, env=ENV, capture_output=True, text=True, timeout=3600)
        rc, tail = r.returncode, (r.stdout + r.stderr)[-600:]
    except subprocess.TimeoutExpired:
        rc, tail = -1, "timeout"
    finally:
        open(p, "wb").write(orig)
    res.append({"layer": layer, "id": mid, "file": f, "check": cmd, "exit": rc, "verdict": "KILLED" if rc != 0 else "SURVIVED", "seconds": round(time.time() - t0, 1), "tail": tail})
    print(time.strftime("%H:%M:%S"), layer, mid, res[-1]["verdict"], rc, flush=True)
    json.dump(res, open(OUT, "w"), indent=1, ensure_ascii=False)
assert subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=W, capture_output=True, text=True).stdout.strip() == "", "worktree not restored"
print("worktree restored")
