# V2 verdict, WP4b-WP13 and the extensions WP14 (PR #49) and WP15 (PR #50): Claude, cross-family verifier

- **Verifier:** Claude Code, model `claude-opus-5-5` (Anthropic). The producer was `agy` (Gemini): a different model family.
- **Machine:** `socreateai-agora-hermes-node1`.
- **Date:** 30 December 2026.
- **Run conditions:** CPU only, 1 core, `nice -n 19`, `CUDA_VISIBLE_DEVICES=""`. No GPU claim (H-GCP). No tier promoted (H-TIER).
- **Target:** tag `v0.2.0-exploratory` = `0ee3f13`, with 139/139 `SHA256SUMS.txt` OK; WP4b is in the WP1-WP4 verdict.

## Cold replay of the pytest list (WP5b-WP13 part)

All tests in `wp5b`, `wp6`, `wp8`, `wp10`, `wp12` and `wp13` pass. Three tests fail, and only on **time limits**:

| test | failed assertion | the correctness parts of the same test |
|---|---|---|
| `test_wp7_h2_live_lean4_constructive_reflective_kernel` | `lean_elapsed_sec` 31.98 > 25.0 | pass: kernel executed, 8 verified, 0 `Classical.choice`, 0 bad axioms |
| `test_wp9_full_preregistered_study_and_determinism` | `total_kernel_sec` 41.37 > 28.0 | pass: summary digests equal across runs, 7/7 Lean targets, 0 choice, 0 disagreement |
| `test_wp11_full_preregistered_study_and_determinism` | `total_kernel_sec` 84.24 > 75.0 | pass: same as WP9 |

**Correction:** wall-clock limits depend on the machine. With them inside verdict tests, a cold replay on another machine "fails" for a reason that is not about truth. The release text "62.71 s <= 75 s" is a measurement on the producer's machine, not a property of the proof. Move the timings to a separate benchmark, or report them without asserting them.

## Counterfactual mutants written by the verifier (new)

| layer | mutant | verdict |
|---|---|---|
| Python (WP12) | P2: plaquette frustration `0.5(1 - prod)` turned into `0.5(1 + prod)` | KILLED |
| Receipts (WP12) | a GPU receipt written by hand on a CPU-only machine (`target: t4`, `device: cuda:0 Tesla T4`, `peak_vram_mib: 1200`, `start_utc_hour: 10`, self-seal recomputed) given to `validate_gpu_campaign_receipt` | **SURVIVED: `verified: True`** |
| Lean (WP14) | WP14-M1: `sphere_defect_charge_twelve` with 11 | KILLED |
| Lean (WP14) | WP14-M2: `loesch_eq_zero_iff` weakened to `a = 0` | KILLED |
| Python (WP15) | WP15-M1: girth computed one too large | KILLED |
| Python (WP15) | WP15-M2: gate accepts girth 6 | KILLED |

**On the surviving receipt.** The WP12 receipt gate checks that a receipt is consistent; it does not show that a GPU ran. The self-seal is a hash anyone can recompute. So the "10/10 GPU receipt mutants rejected" claim covers malformed receipts only. A GPU result must not be promoted on such a receipt alone. It needs evidence the producer cannot write: for example a signature by the node that holds the GPU (AMCP signs events), or a log line from the shared GPU lease.

## WP14 (PR #49) and WP15 (PR #50)

- **PR #49:** the head reviewed is `78cc3ed`, not the `b833500` of the request. The extra commit moves the Lean kernel into `gauss_bonnet_eisenstein_lean4.txt`.
  - Tests: 2/2 pass.
  - Lean suite: 14 theorems checked, 0 `Classical.choice`, 12/12 producer mutants rejected; my 2 mutants are killed.
  - Summary SHA-256 recomputed: `573df582…5577`, equal to the request.
  - **Correction:** the kernel ran under the default `lean` of the machine, here **4.34.0-rc2**, not 4.26.0. Nothing pins the version (no `lean-toolchain` at the root, and `find_lean_binary` takes whatever `lean` is on the PATH). Either pin it (run from `lean/` or pass `+leanprover/lean4:v4.26.0`) or drop "Lean 4.26.0" from the claim.
  - Also, when no `lean` is found, the tests take a path without the kernel and still pass. The receipt should record whether the kernel ran.
- **PR #50:** tests 2/2 pass; my 2 mutants are killed; summary SHA-256 recomputed `4aea72fb…7e6`, equal to the request.

## Per-WP verdicts

| WP | verdict |
|---|---|
| WP5 / WP5b | Accept (replayed tests pass; no own mutant beyond the shared layers) |
| WP6 / WP8 | Accept. The negative verdict WP6 H2-B FAIL/RETRACTED stays as recorded. |
| WP7, WP9, WP11 | Accept with corrections: move the time limits out of the verdict tests |
| WP10, WP13 | Accept. WP13 H2 PARTIAL/REFUTED stays as recorded. |
| WP12 | Accept with corrections: receipts are self-attested; see above |
| WP14 (PR #49) | Accept with corrections: Lean version not pinned; head differs from the request |
| WP15 (PR #50) | Accept |

What this verdict does not cover:
- the physics wording of the reports;
- the Zenodo datasets used in WP5;
- any GPU result.

No tier is promoted by this verdict.
