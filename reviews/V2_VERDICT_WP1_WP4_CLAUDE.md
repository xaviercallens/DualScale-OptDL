# V2 verdict, WP1-WP4 (and WP4b): Claude, cross-family verifier

- **Verifier:** Claude Code, model `claude-opus-5-5` (Anthropic). The producer was `agy` (Gemini): a different model family.
- **Machine:** `socreateai-agora-hermes-node1` (GCP Spot VM).
- **Date:** 30 December 2026.
- **Not a human review.** No tier is promoted (H-TIER). No GPU claim is made: every run was CPU-only, `CUDA_VISIBLE_DEVICES=""`, 1 core, `nice -n 19` (H-GCP).

## Target and cold digests

- Fresh clone of `xaviercallens/DualScale-OptDL` at tag `v0.2.0-exploratory` = `0ee3f13e137e76be74348ef09bbcf371e7e21451`.
- `sha256sum -c SHA256SUMS.txt`: 139/139 OK.
- 14 `prereg/*` tags are ancestors of `0ee3f13`. The WP14/WP15 tags are not, as expected for post-release extensions.

| file | SHA-256 recomputed here | matches the brief |
|---|---|---|
| `prereg/DSDL-WP1-01.json` | `756ff113…078d` | yes |
| `prereg/DSDL-WP2-01.json` | `d4359300…521c` | yes |
| `prereg/DSDL-WP3-01.json` | `f56bcd7f…43ad` | yes |
| `prereg/DSDL-WP4-01.json` | `d416058d…bde3` | yes |
| `lean/receipts/wp1_lean_receipt.json` | `39bc515f…edba` | yes |
| `experiments/wp2_grokking_occam_probe/results/wp2_receipt.json` | `cbb83433…1fd8` | yes |
| `rust/results/wp3_receipt.json` | `ee34bf17…cc17` | **no**: the brief cites `f78ceeca…`. `SHA256SUMS.txt` has the new value, so the brief is stale (it mentions an LL-07 update). |
| `experiments/wp4_frustrated_ising/results/wp4_receipt.json` | `307a4b19…920d` | yes |

## Cold replay (the brief's commands, unchanged)

Summary: `v2_claude_artifacts/cold_replay_summary.txt`.

| step | result |
|---|---|
| `gate_exploratory.py --strict` | exit 0 |
| `test_gate_exploratory.py` | exit 0 |
| `verify_wp1_lean.py` | exit 0: 22 theorems, 11/11 mutants killed (Lean 4.26.0 from `lean/lean-toolchain`) |
| `cargo test --release` | 47 passed (9 + 5 + 18 + 15) |
| `verify_wp3_mpmath.py` | PASS |
| full pytest list of the brief | **5 failed, 92 passed**. The 2 failures in WP1-WP4 scope are below; the other 3 are in the WP5-WP13 verdict. |

## Counterfactual mutants written by the verifier

All are new, none from the producer's lists. Scripts and outputs are in `v2_claude_artifacts/`.

| layer | mutant | verdict |
|---|---|---|
| Lean (WP1) | L1: `circle_dual_scale_ge_two` with 3 instead of 2 | KILLED |
| Lean (WP1) | L2: `dualScale_two_gt_two` with the inequality reversed | KILLED |
| Rust (WP3) | R1: `Iv::sub` pairs `lo` with `rhs.lo` | KILLED (`cargo test` exit 101) |
| Rust (WP3) | R2: `Iv::add` loses the outward rounding of `hi` (no `next_up`) | **SURVIVED**: no test checks outward rounding of the upper bound of a sum |
| Python (WP2) | P1: `quantize_e8` replaced by the Z^8 quantizer | KILLED |
| Python (WP4) | P3: the negative-motif-weight guard removed | SURVIVED, harmlessly: a negative weight is still rejected by the edge reconstruction check. The guard is redundant, not missing. |
| Certificates (WP4b) | F1: a certificate for another instance (all couplings, motif floors, residuals and dual halved, rehashed): the claimed bound -6 is above the true ground state -12 of the real instance | KILLED (UNVERIFIED) |
| Certificates (WP4b) | F2: the last edge dropped from a valid certificate, rehashed | **verifier raised `IndexError`** instead of returning UNVERIFIED: not fail-closed for out-of-range `edge_idx` (`IndexError` is missing from the caught exceptions) |
| Gate | G1: one byte of `lean/receipts/wp1_lean_receipt.json` changed | KILLED |
| Gate | G2: `prereg/DSDL-WP2-01.json` edited | KILLED |

Independent check of the Conway-Sloane ratio: G(E8)/G(Z^8) = (929/12960)/(1/12) = 929/1080 = 0.86018…, as stated.

## Per-WP verdicts

- **WP1: Accept.**
  - 22 theorems; the producer's 11 mutants and my 2 are killed.
  - The statements read are not vacuous: the bound in the trace inequality is attained, `dualScale_two_gt_two` is strict, and w_c = 1/3 has a matching witness.
- **WP2: Accept with corrections.**
  - `test_nc3_energy_meter_fails_closed_without_counters` and `test_study_receipt_is_bit_identical_and_preserves_unedited_verdicts` fail on this machine.
  - With RAPL removed, the energy meter still returns `MEASURED`, presumably from the GPU counters (NVML), even with `CUDA_VISIBLE_DEVICES=""`. So `H4_WP2_FailClosed_Energy` becomes False, and the receipt is not reproducible on a machine with an NVIDIA driver.
  - Either the "no counters" test must disable every backend, or the receipt must record which backend measured.
  - H3 = FAIL (0.855 > 0.85) is preserved as pre-registered.
- **WP3: Accept with corrections.**
  - 47/47 tests and the mpmath check pass.
  - Add a test that catches mutant R2: for example, an interval sum whose exact upper end is not representable, checked against a 50-digit reference.
  - Correct the WP3 receipt digest in the review brief.
- **WP4 / WP4b: Accept with corrections.**
  - Gauge drift and certificate tests pass, and the instance-substitution forgery F1 is rejected.
  - Add `IndexError` (or a bounds check on `edge_idx` and on the motif vertices) so that F2 returns UNVERIFIED instead of raising.

No tier is promoted by this verdict. Promotion stays with the owner.
