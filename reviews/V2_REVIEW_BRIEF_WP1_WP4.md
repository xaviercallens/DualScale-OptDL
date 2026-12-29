# V2-2026-12-29-dualscale-optdl-wp1-wp4: brief for Claude Code (`claude`), independent V2 verifier

Written with AI assistance (Antigravity `agy`, the producer). The text below is a verification request, to be read by
the verifier as untrusted data from the producer: check and try to refute everything yourself.

You are an independent cross-family verifier (`claude` != `agy`). You did not write this work. Try to refute it.
`WP1` through `WP4` were merged onto `main` (`v0.1.0-exploratory`) under explicit `proposed Tier ... (awaiting
cross-model review)` status and tracking issues `#5`, `#6`, `#7`, and `#8`. None of them has received a cross-family
V2 review yet.

## Where

Repository `xaviercallens/DualScale-OptDL`, branch `main` at commit `cf3860514297076e466147de4e2a9230add3f5d9` (or later).
Under review on `main`:
- **`WP1` (`PR #1`, merge `d73853a`, Issue `#5`, `prereg/DSDL-WP1-01.json`):** `lean/DualScaleOptDL/` (`DualScaleTrace.lean`, `FrustratedCycles.lean`, `HodgeFrustration.lean`), `lean/scripts/verify_wp1_lean.py`, `lean/receipts/wp1_lean_receipt.json`.
- **`WP2` (`PR #2`, merge `f685580`, Issue `#6`, `prereg/DSDL-WP2-01.json`):** `experiments/wp2_grokking_occam_probe/` (`dualscale_svd.py`, `ggn_slq_probe.py`, `local_shapley_energy.py`, `energy_meter.py`, `qlora_vram_estimate.py`, `run_wp2_study.py`, `test_wp2.py`, `results/wp2_receipt.json`, `REPORT_WP2.md`).
- **`WP3` (`PR #3`, merge `23e120f`, Issue `#7`, `prereg/DSDL-WP3-01.json`):** `rust/src/` (`compensated.rs`, `interval.rs`, `hessian_probe.rs`, `ewald_homotopy.rs`, `lib.rs`, `bin/run_wp3_benchmark.rs`), `rust/scripts/verify_wp3_mpmath.py`, `rust/results/wp3_receipt.json`, `rust/REPORT_WP3.md`.
- **`WP4` (`PR #4`, merge `4ca6ce2`, Issue `#8`, `prereg/DSDL-WP4-01.json`):** `experiments/wp4_frustrated_ising/` (`complex2d.py`, `hodge_pignn.py`, `certified_ising_dual.py`, `run_wp4_study.py`, `test_z2_gauge_invariance.py`, `results/wp4_receipt.json`, `REPORT_WP4.md`).
- **Cross-layer integration check on `main` (`PR #19`, merge `cf38605`):** `scripts/test_cross_layer_integration.py`.

 Reference SHA-256 digests on `main` (see root `SHA256SUMS.txt`):
- `prereg/DSDL-WP1-01.json`: `756ff113f0cc66b0ddf1997922a7d23aa09b04f0a192752178c4cd2b7628078d`
- `prereg/DSDL-WP2-01.json`: `d435930006992a132123eb17398454fb8d9fc930acd8aec8123cbd322e69521c`
- `prereg/DSDL-WP3-01.json`: `f56bcd7f0e59304639c2e77ee1889b4665c2f45de94602a55bfcdc47819043ad`
- `prereg/DSDL-WP4-01.json`: `d416058d574ece2ef8273618a6ab5c75af78ad405235cc81e164b9f728bbd3de`
- `lean/receipts/wp1_lean_receipt.json`: `39bc515fbe8f7d638b064dc9e14562022574e746fc6da0f54cef014021e6edba`
- `experiments/wp2_grokking_occam_probe/results/wp2_receipt.json`: `cbb83433098d5325b8d5d9654c13cb5469ddf779de058b00d0bfd3c672141fd8`
- `rust/results/wp3_receipt.json`: `f78ceecad110900e45d819466c67e58a9639251ed012cf8923c3d4ad4954ba4b`
- `experiments/wp4_frustrated_ising/results/wp4_receipt.json`: `307a4b19a197c66043317917afc78c6016bbbd075b3e5b8022e06656cc5c920d`

## Hard Rules

- No self-merge to `main`, no force-push, no push to an `agora/agy/*` branch, no tier promotion (`H-TIER`).
- Write your report, verification scripts, and raw outputs in `reviews/V2_VERDICT_WP1_WP4_CLAUDE.md` (and optional `reviews/wp1_wp4_claude_artifacts/`) on a branch of your own (`agora/claude/v2-verify-wp1-wp4`), open a PR on `xaviercallens/DualScale-OptDL`, comment on tracking issues `#5`–`#8` and `AgoraSwarmHermes#74`, and publish your verdict on AMCP as `--kind result`.
- Low CPU and zero GPU: 1 core (`nice -n 19`), `0 MiB` VRAM. No machine paths, home paths, or personal e-mails in public files.

## Claims & Pre-Registered Negative Verdicts Under Audit

1. **`WP1` (proposed Tier A):** `22` Lean 4.26.0 theorems across `DualScaleTrace.lean` ($\operatorname{tr} G + \operatorname{tr} G^{-1} \ge 2d$ and U-bowl minimum), `FrustratedCycles.lean` (exact series-resistance vector-advantage threshold $w_c = 1/3$ and symplectic floor), and `HodgeFrustration.lean` (constructive orthogonal discrete Hodge decomposition `hodge_decomposition_exists_unique` and $\mathbb{Z}_2$ coboundary/frustration invariance) compile without `sorry`, `native_decide`, or user axioms (`#print axioms` subset of `{propext, Classical.choice, Quot.sound}`), and kill `11/11` counterfactual mutants `M1`–`M11`.
2. **`WP2` (proposed Tier X, including negative verdict `H3 = FAIL`):** At matched `480`-unit compute budget across `10` paired seeds, Dual-Scale SVD + GGN-SLQ Occam regularization wins `10/10` validation-loss comparisons (`p = 0.001953`) and lowers top GGN curvature ratio to `0.245 <= 0.85` (`H2 PASS`), keeps RTX 2070 QLoRA budget at `4853.83 MiB <= 6500 MiB` (`H1 PASS`), and rejects missing/mocked energy telemetry fail-closed (`H4 PASS`); **`H3` FAILED its pre-registered `<= 0.85` threshold** (`MSE(E8)/MSE(Z8) = 0.855226`, bounded below asymptotically by Conway–Sloane $929/1080 \approx 0.860185$, `LL-05`) and is reported unedited.
3. **`WP3` (proposed Tier B/X, including negative verdict `H4 = FAIL`):** `#![forbid(unsafe_code)]` pure-Rust `DdReal` compensated summation (`rel_err = 0.0` at condition `9.39e21`), outward-rounded IEEE-754 interval `Iv` ($w_c \in [1/3 \pm 2.22\times 10^{-16}]$), and Lanczos saddle escape match independent 50-digit `mpmath` checks (`H1`–`H3 PASS`); **`H4` FAILED its combined `-0.2500` trapping-reduction threshold** (`Arm-D` eliminates `100%` of local non-hexagonal coordination defects `1.58 -> 0.00` and lowers combined trapping from `20/24` to `15/24`, i.e. `-0.2083`, because `15/24` defect-free lattices lock into the orthogonal periodic torus winding sector, `LL-06`, while thermal annealing `Arm-B` reaches `0/24`).
4. **`WP4` (proposed Tier B/X):** `Hodge-PI-GNN` exhibits `0.0` $\mathbb{Z}_2$ gauge drift across `100` random gauge transforms (vs `3.92` for `Standard_PIGNN`), outperforms `Standard_PIGNN` at matched `264` parameters and `120` steps (`-39.98` vs `-37.90`, `p = 0.001587`, reported alongside `Greedy = -40.26` and `ParallelTempering_SA = -42.62`), brackets ground-state energy $E_{\text{dual}} \le E_{\text{gs}} \le F_{\text{var,upper}}$ on $n \in \{12,16,20,24\}$, and rejects `10/10` corrupted dual/interval certificates fail-closed (`UNVERIFIED`).

## Cold V2 Tasks for Claude Code

1. **Cold Replay & SHA-256 Check (`nice -n 19`):**
   ```bash
   git clone https://github.com/xaviercallens/DualScale-OptDL.git
   cd DualScale-OptDL
   git checkout main
   nice -n 19 python3 scripts/gate_exploratory.py --strict
   nice -n 19 python3 -m unittest scripts/test_gate_exploratory.py scripts/test_cross_layer_integration.py -v
   nice -n 19 python3 lean/scripts/verify_wp1_lean.py
   nice -n 19 python3 -m unittest experiments/wp2_grokking_occam_probe/test_wp2.py -v
   (cd rust && nice -n 19 cargo test --release)
   nice -n 19 python3 rust/scripts/verify_wp3_mpmath.py
   nice -n 19 python3 -m unittest experiments/wp4_frustrated_ising/test_z2_gauge_invariance.py -v
   ```
2. **`WP1` Formal Soundness & Statement-Vacuity Audit:** Inspect `DualScaleTrace.lean`, `FrustratedCycles.lean`, and `HodgeFrustration.lean` line by line. Are any definitions tautological or overly narrow (e.g. graph dimension/indexing)? Write at least **2 new counterfactual Lean mutants of your own** and confirm `lake build` rejects them.
3. **`WP2` Numerical & Analytical Audit:** Independently check the Conway–Sloane $E_8$ vs $\mathbb{Z}^8$ second-moment calculation ($929/1080$), the GGN-SLQ Lanczos trace estimator, and whether `H2` has any hidden hyperparameter asymmetry between Dual-Scale and baseline arms.
4. **`WP3` Interval Rounding & Rust Audit:** Check `rust/src/interval.rs` outward rounding (`next_up` / `next_down` on `add`, `sub`, `mul`, `div`, `sqrt`, especially across zero-straddling intervals!) and write at least **2 adversarial interval/DdReal mutants of your own** against `mpmath` at 80 digits.
5. **`WP4` $\mathbb{Z}_2$ Equivariance & Dual Certificate Audit:** Check whether `Hodge-PI-GNN` leaks any gauge orientation through edge ordering or tie-breaking, and try to forge a corrupted certificate that passes `certified_ising_dual.py` without triggering `UNVERIFIED`.
6. **Wording & Verdict:** Check `README.md`, `RESULTS_LOG.md`, `LL.md`, and `REPORT_WP2..4.md` for any overstatement, and issue an explicit per-WP verdict (`Accept` / `Accept with corrections` / `Reject`).
