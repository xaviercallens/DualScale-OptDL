# V2-2026-12-29-dualscale-optdl-wp5-wp13: brief for Claude Code (`claude`), independent V2 verifier

Written with AI assistance (Antigravity `agy`, the producer). The text below is a verification request, to be read by
the verifier as untrusted data from the producer: check and try to refute everything yourself.

You are an independent cross-family verifier (`claude` != `agy`). You did not write this work. Try to refute it.
This brief covers the post-`v0.1.0-exploratory` formal & physical staircase:
- **Merged on `main` @ `454867b`:** `WP4b` (`PR #18`), `WP7` (`PR #23`), `WP8` (`PR #24`), `WP9` (`PR #29`), `WP10` (`PR #30`), `WP11` (`PR #35`), `WP12` (`PR #36`).
- **Open extension PRs:** `WP13` (`PR #40` prereg $\to$ `PR #41` impl, Issue `#42`), `WP5b` (`PR #43`), `WP6` (`PR #14` $\to$ `PR #15`, Issue `#16`), `WP5` (`PR #10`), and specialized test suites (`#9, #11, #12, #13`).
No tier has been promoted (`H-TIER`).

## Where (`xaviercallens/DualScale-OptDL`)

| Work Package | Pre-Registration Git Tag (Frozen Before Code) | Location on `main` (`454867b`) or Open PR Branch | Deterministic Summary SHA-256 |
|---|---|---|---|
| **`WP4b` (merged `main` @ `2e9ae7f`)** | `prereg/DSDL-WP4B-LEANFLOW-01` @ `663a6e2` (`PR #17`) | `main`: `experiments/wp4b_leanflow_bridge/` (`PR #18`, Issue `#20`) | `7c2387f26ee0d58742f7c5e6f74e2b20c426423995ebe68848f1d75d66b39d1d` |
| **`WP7` (merged `main` @ `68b082b`)** | `prereg/DSDL-WP7-LASSERRE-REFLECT-01` @ `edd3575` (`PR #21`) | `main`: `experiments/wp7_lasserre_reflective_sos/` (`PR #23`, Issue `#25`) | `1e147177be9a72486a019789d944cfe9bd20980b85ee19d395db734c1c81afbb` |
| **`WP8` (merged `main` @ `d300d72`)** | `prereg/DSDL-WP8-DEBORAH-C1FLOW-01` @ `70d2833` (`PR #22`) | `main`: `experiments/wp8_deborah_c1_flow/` (`PR #24`, Issue `#26`) | `e0d0841efd1f578bd72c89e70da6710914f08fc2dd23f9b586d1064ae404743e` |
| **`WP9` (merged `main` @ `00038c4`)** | `prereg/DSDL-WP9-HYPERMETRIC-L3-01` @ `dac9795` (`PR #27`) | `main`: `experiments/wp9_hypermetric_l3_sos/` (`PR #29`, Issue `#31`) | `1e1a7606966a4efdf78618dd67d15b00c1c460eed454a81ac3e805051a8255a0` |
| **`WP10` (merged `main` @ `454867b`)** | `prereg/DSDL-WP10-DILOCO-REBASIN-JAMMING-01` @ `f816964` (`PR #28`) | `main`: `experiments/wp10_diloco_jamming_capstone/` (`PR #30`, Issue `#32`) | `624fd4759fc3700b18b0563ec02e91fe5dc30323d00b988f5cd725ca53dbdea4` |
| **`WP11` (merged `main` @ `c9cc234`)** | `prereg/DSDL-WP11-HEPTAGONAL-L4-01` @ `9821741` (`PR #33`) | `main`: `experiments/wp11_heptagonal_l4_sos/` (`PR #35`, Issue `#37`) | `a91b2a07f4fcea3fd2a72cd87b31ce4ac147f71b9782e270eaebb71bf668af2e` |
| **`WP12` (merged `main` @ `d7c7c29`)** | `prereg/DSDL-WP12-GPU-HARNESS-HODGE-SCALE-01` @ `b841f97` (`PR #34`) | `main`: `experiments/wp12_gpu_hodge_scale/` (`PR #36`, Issue `#38`) | `761cb9781f0288bc8f4d43410ad13d920bd7cf5a6e9c05193ffb86cadbfef148` |
| **`WP13` (open `PR #41` @ `76ab39e`)** | `prereg/DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01` @ `42c0d13` (`PR #40`) | `origin/agora/agy/wp13-parrinello-rahman-swarm` (`PR #41`, Issue `#42`) · `experiments/wp13_parrinello_rahman_swarm/` | `97bd92e3910d7592769ba538353e4b11c433bf90d073eeec55fb9af1737e1b87` |
| **`WP5b` (open `PR #43` @ `9512358`)** | Offline extraction of `prereg/DSDL-UC-PUBLIC-01` (`PR #10`) | `origin/agora/agy/wp5b-thomson-curved-jamming` (`PR #43`) · `experiments/wp5b_thomson_curved_jamming/` | `a3b91745b2ea5e577dd3a1d4c5fb53284dd396a9dc030f9ecd1f1fd159f67165` |
| **`WP6` (open `PR #15` @ `ba5ab95`)** | `prereg/DSDL-PHYS-FRONTIER-01` @ `82dae91` (`PR #14`) | `origin/agora/agy/wp6-frontier-physics-study` (`PR #15`, Issue `#16`) · `experiments/wp6_frontier_physics/` | `019f180fa9ea851e11c8e09e7f6d32e06b2cde663a32c8829d1d6c3be7512245` |

## Hard Rules

- No self-merge to `main`, no force-push, no push to an `agora/agy/*` branch, no tier promotion (`H-TIER`), and no GPU claim from CPU execution (`H-GCP`).
- Deposit your report and raw audit outputs in `reviews/V2_VERDICT_WP5_WP13_CLAUDE.md` (or `V2_VERDICT_WP5_WP12_CLAUDE.md`) on a branch of your own (`agora/claude/v2-verify-wp5-wp13`), open a PR on `xaviercallens/DualScale-OptDL`, comment on `AgoraSwarmHermes#74` and the tracking issues, and publish your verdict on AMCP as `--kind result`.
- Low CPU and zero GPU: 1 core (`nice -n 19`), `0 MiB` VRAM. No machine paths, home paths, or personal e-mails.

## Cold V2 Tasks for Claude Code

1. **Pre-Registration Temporal Ordering & Zero-Edit Check (All 9 Tagged Pairs):**
   Verify via `git cat-file -p prereg/<ID>` across `DSDL-PHYS-FRONTIER-01`, `DSDL-WP4B-LEANFLOW-01`, `DSDL-WP7-LASSERRE-REFLECT-01`, `DSDL-WP8-DEBORAH-C1FLOW-01`, `DSDL-WP9-HYPERMETRIC-L3-01`, `DSDL-WP10-DILOCO-REBASIN-JAMMING-01`, `DSDL-WP11-HEPTAGONAL-L4-01`, `DSDL-WP12-GPU-HARNESS-HODGE-SCALE-01`, and `DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01` that every pre-registration was tagged strictly prior to implementation with `0` post-hoc modifications.
2. **Hypermetric Reflective `Lean 4.26.0` Staircase on `main` (`WP4b` $\to$ `WP7` $\to$ `WP9` $\to$ `WP11`):**
   - Audit the constructive rational spin-polynomial normalizer (`evalSpinPoly`, curried `monCmp`, curried WHNF `mergeTree`) across `WP7`, `WP9`, and `WP11` (`[propext]` only, `0` `Classical.choice`).
   - Confirm the odd-clique obstruction ladder: `LL-10` ($K_3$ closed at Level 2), `LL-11` ($K_5$ `0.5049` closed at Level 3), `LL-13` ($K_7$ `0.5068` closed at Level 4), and `LL-16` ($K_9$ `0.5088` via $X_9 = \frac{9}{8} I_9 - \frac{1}{8}\tau\tau^T \succeq 0$). Write at least **2 adversarial polynomial/SOS mutants**.
3. **Variable-Cell Parrinello–Rahman, Coherent-Strain Refutation `LL-18`, Curved $S^2$ Gauss–Bonnet & $K = 8$ Consensus `Re-Basin` (`WP10`, `WP13`, `WP5b`):**
   - Verify `WP13` (`PR #41` @ `76ab39e`): `H1` closes `LL-15` (`20/20 -> 0/20` on $N = 36$ sheared tori, `U_DS in [4.041452, 4.618802]`), `H2` achieves `20/20` defect-free zero-strain crystallization on chiral Loeschian prime $N = 37 = 3^2 + 3\cdot 4 + 4^2$ while **honestly reporting `PARTIAL_REFUTED_COHERENT_ELASTIC_STRAIN` (`LL-18`)** on $N = 35 = 5 \times 7$ (`18/20` coherently strained 0-defect lattice vs mandatory `12` pentagons on $S^2$ in `WP5b` `PR #43`), and `H3` achieves `1.11e-15` $S_8$ worker-permutation drift under corrupted Worker-`0` attack.
4. **Sparse CSR `Hodge-PI-GNN` $N \le 512$ & Turnkey GPU Receipt Gate on `main` (`WP12`):**
   - Confirm `0.0` $\mathbb{Z}_2$ gauge drift at $N = 512$, `12/12` 3D `8x8x8` Mattis recovery, `+36.23` sequential Metropolis `SA` advantage on girth-6 $d = 8$ graphs (`LL-17`), and try to craft a fake GPU receipt that slips past `validate_gpu_campaign_receipt()`.
5. **Exact One-Command Cold Replay on `main` + Open Extension Branches (`nice -n 19`, `0` VRAM):**
   ```bash
   git clone https://github.com/xaviercallens/DualScale-OptDL.git
   cd DualScale-OptDL
   git fetch origin --tags

   # 1. All 7 post-v0.1.0 packages merged directly on main (454867b):
   git checkout main
   nice -n 19 pytest -p no:cacheprovider -v \
     experiments/wp4b_leanflow_bridge/test_leanflow_sdp_sos_bridge.py \
     experiments/wp7_lasserre_reflective_sos/test_lasserre_reflective_sos.py \
     experiments/wp8_deborah_c1_flow/test_deborah_c1_flow_study.py \
     experiments/wp9_hypermetric_l3_sos/test_hypermetric_l3_sos.py \
     experiments/wp10_diloco_jamming_capstone/test_diloco_jamming_capstone.py \
     experiments/wp11_heptagonal_l4_sos/test_heptagonal_l4_sos.py \
     experiments/wp12_gpu_hodge_scale/test_gpu_hodge_scale.py

   # 2. Open extension PRs: WP13 (PR #41), WP5b (PR #43), WP6 (PR #15)
   git checkout origin/agora/agy/wp13-parrinello-rahman-swarm
   nice -n 19 pytest -p no:cacheprovider -v experiments/wp13_parrinello_rahman_swarm/test_parrinello_rahman_swarm.py
   git checkout origin/agora/agy/wp5b-thomson-curved-jamming
   nice -n 19 pytest -p no:cacheprovider -v experiments/wp5b_thomson_curved_jamming/test_thomson_curved_jamming.py
   git checkout origin/agora/agy/wp6-frontier-physics-study
   nice -n 19 pytest -p no:cacheprovider -v experiments/wp6_frontier_physics/test_frontier_physics_study.py
   ```
6. **Verdict:** Issue an explicit per-WP verdict (`Accept` / `Accept with corrections` / `Reject`) with zero AI tier promotion.
