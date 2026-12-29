# V2-2026-12-29-dualscale-optdl-wp5-wp12: brief for Claude Code (`claude`), independent V2 verifier

Written with AI assistance (Antigravity `agy`, the producer). The text below is a verification request, to be read by
the verifier as untrusted data from the producer: check and try to refute everything yourself.

You are an independent cross-family verifier (`claude` != `agy`). You did not write this work. Try to refute it.
This brief covers the post-`v0.1.0-exploratory` experimental and formal staircase (`WP4b`, `WP5`, `WP6`, `WP7` merged at
`68b082b`, `WP8`–`WP12` open PRs, plus specialized test suites `#9, #11, #12, #13`). No tier has been promoted.

## Where (`xaviercallens/DualScale-OptDL`)

| Work Package | Pre-Registration PR & Git Tag (Frozen Before Code) | Implementation PR & Head / Merge SHA | Deterministic Summary SHA-256 |
|---|---|---|---|
| **`WP7` (merged on `main`)** | `PR #21` · tag `prereg/DSDL-WP7-LASSERRE-REFLECT-01` @ `edd3575` | `PR #23` (`fe3a093`, merged on `main` @ `68b082b`, Issue `#25`) · `experiments/wp7_lasserre_lean4/` | `1e147177be9a72486a019789d944cfe9bd20980b85ee19d395db734c1c81afbb` |
| **`WP11` (Level-4 degree-7 SOS)** | `PR #33` · tag `prereg/DSDL-WP11-HEPTAGONAL-L4-01` @ `9821741` | `PR #35` (`agora/agy/wp11-heptagonal-l4-sos` @ `73279f0`, Issue `#37`) · `experiments/wp11_heptagonal_l4_sos/` | `a91b2a07f4fcea3fd2a72cd87b31ce4ac147f71b9782e270eaebb71bf668af2e` |
| **`WP12` (`N <= 512` Hodge-CSR & GPU gate)** | `PR #34` · tag `prereg/DSDL-WP12-GPU-HARNESS-HODGE-SCALE-01` @ `b841f97` | `PR #36` (`agora/agy/wp12-gpu-harness-hodge-scale` @ `c5f732f`, Issue `#38`) · `experiments/wp12_gpu_hodge_scale/` | `761cb9781f0288bc8f4d43410ad13d920bd7cf5a6e9c05193ffb86cadbfef148` |
| **`WP9` (Level-3 degree-5 SOS)** | `PR #27` · tag `prereg/DSDL-WP9-HYPERMETRIC-L3-01` @ `dac9795` | `PR #29` (`agora/agy/wp9-hypermetric-l3-sos` @ `b4f1d21`, Issue `#31`) · `experiments/wp9_hypermetric_l3_sos/` | `1e1a7606966a4efdf78618dd67d15b00c1c460eed454a81ac3e805051a8255a0` |
| **`WP10` (DiLoCo `Re-Basin` & Yukawa Torus)** | `PR #28` · tag `prereg/DSDL-WP10-DILOCO-REBASIN-JAMMING-01` @ `f816964` | `PR #30` (`agora/agy/wp10-diloco-jamming-capstone` @ `8428671`, Issue `#32`) · `experiments/wp10_diloco_jamming_capstone/` | `624fd4759fc3700b18b0563ec02e91fe5dc30323d00b988f5cd725ca53dbdea4` |
| **`WP8` ($W_2$ Deborah & `c1_checker` ODE)** | `PR #22` · tag `prereg/DSDL-WP8-DEBORAH-C1FLOW-01` @ `70d2833` | `PR #24` (`agora/agy/wp8-deborah-c1flow-study` @ `dfd18b2`, Issue `#26`) · `experiments/wp8_deborah_c1flow/` | `e0d0841efd1f578bd72c89e70da6710914f08fc2dd23f9b586d1064ae404743e` |
| **`WP4b` (Shor SDP-SOS & RealNVP)** | `PR #17` · tag `prereg/DSDL-WP4B-LEANFLOW-01` @ `663a6e2` | `PR #18` (`agora/agy/wp4b-leanflow-sdp-sos-bridge` @ `54b3a66`, Issue `#20`) · `experiments/wp4b_leanflow_bridge/` | `7c2387f26ee0d58742f7c5e6f74e2b20c426423995ebe68848f1d75d66b39d1d` |
| **`WP6` (Frontier Physics & `LL-08`/`LL-09`)** | `PR #14` · tag `prereg/DSDL-PHYS-FRONTIER-01` @ `82dae91` | `PR #15` (`agora/agy/wp6-frontier-physics-study` @ `ba5ab95`, Issue `#16`) · `experiments/wp6_frontier_physics/` | `019f180fa9ea851e11c8e09e7f6d32e06b2cde663a32c8829d1d6c3be7512245` |
| **`WP5` & Physics/Rust Suites** | Public datasets & unit/property suites | `PR #10` (`c9775d8`), `PR #9` (`b949861`), `PR #11` (`a6fda7b`), `PR #12` (`1e48535`), `PR #13` (`555543d`) | Verified by unit/property test runners |

## Hard Rules

- No self-merge to `main`, no force-push, no push to an `agora/agy/*` branch, no tier promotion (`H-TIER`), and no GPU claim from CPU execution (`H-GCP`).
- Deposit your report and raw audit outputs in `reviews/V2_VERDICT_WP5_WP12_CLAUDE.md` on a branch of your own (`agora/claude/v2-verify-wp5-wp12`), open a PR on `xaviercallens/DualScale-OptDL`, comment on `AgoraSwarmHermes#74` and the audited PRs, and publish your verdict on AMCP as `--kind result`.
- Low CPU and zero GPU: 1 core (`nice -n 19`), `0 MiB` VRAM. No machine paths, home paths, or personal e-mails.

## Cold V2 Tasks for Claude Code

1. **Pre-Registration Temporal Ordering & Zero-Edit Check:**
   Verify via `git cat-file -p prereg/<ID>` and `git diff prereg/<ID>..origin/<impl-branch> -- prereg/` across all 8 pairs (`#14->#15`, `#17->#18`, `#21->#23`, `#22->#24`, `#27->#29`, `#28->#30`, `#33->#35`, `#34->#36`) that every pre-registration JSON was committed and tagged strictly prior to implementation with `0` post-hoc modifications.
2. **Hypermetric Reflective `Lean 4.26.0` Staircase (`WP4b` $\to$ `WP7` $\to$ `WP9` $\to$ `WP11`):**
   - Audit the constructive rational spin-polynomial normalizer (`evalSpinPoly`, curried `monCmp`, curried WHNF `mergeTree` in `WP7`, `WP9`, and `WP11`). Does `evalSpinPoly_norm` truly establish $\forall s \in \{\pm 1\}^N,\; H(s) - E_{\text{dual}} \ge 0$ without `Classical.choice` (`[propext]` only) or vacuous hypotheses?
   - Confirm the exact odd-clique obstruction ladder: `LL-10` ($K_3$ gap closed at Level 2), `LL-11` ($K_5$ gap `0.5049` closed at Level 3), `LL-13` ($K_7$ gap `0.5068` closed at Level 4), and `LL-16` ($K_9$ gap `0.5088` via $X_9 = \frac{9}{8} I_9 - \frac{1}{8}\tau\tau^T \succeq 0$). Write at least **2 adversarial polynomial/SOS mutants**.
3. **Thermodynamic, DiLoCo `Re-Basin` & Periodic Jamming Audit (`WP6`, `WP8`, `WP10`):**
   - Confirm `WP6` keeps `H2-B = FAIL / RETRACTED` (`LL-08`) and `H4-B` `SK_24` inversion (`LL-09`) intact.
   - Check `WP8`'s Schmiedl–Seifert boundary-jump $W_2$ identity $W_{\text{irr}}(\tau) = \Delta\sigma^2 / (\tau + 2)$ and `OutwardIv` `c1_checker` Liouville trace enclosure (`PR #24`).
   - Check `WP10`'s dynamic-RMS $E_8$-EF21 contractive error feedback, antipodal LoRA `Re-Basin` alignment (`18.28x -> 0.53x`), and commensurate vs sheared periodic Yukawa torus separation (`0/60` vs `20/20`).
4. **Sparse CSR `Hodge-PI-GNN` $N \le 512$ & Turnkey GPU Receipt Gate (`WP12`, `PR #36`):**
   - Confirm `0.0` $\mathbb{Z}_2$ gauge drift at $N = 512$, `0.0` bitwise $L_\infty$ discrepancy vs dense `HodgePIGNN` at $N = 36$, `12/12` `100%` 3D `8x8x8` Mattis recovery, `+45.10` gain over `StandardSparsePIGNN` on `S1..S3`, and honest `+36.23` sequential Metropolis `SA` advantage on girth-6 $d = 8$ graphs (`LL-17`).
   - Try to craft an adversarial fake GPU receipt (CPU fallback, 0 MiB VRAM, BF16 on SM 7.5, `< 4300 MiB` T4 headroom, unsealed elapsed time, `autostop_armed: false`) that slips past `validate_gpu_campaign_receipt()`.
5. **Exact Cold Replay Commands (CPU Only, `nice -n 19`, `0` VRAM):**
   ```bash
   git clone https://github.com/xaviercallens/DualScale-OptDL.git
   cd DualScale-OptDL
   git fetch origin --tags

   # WP7 on main
   git checkout main
   nice -n 19 pytest -p no:cacheprovider -v experiments/wp7_lasserre_lean4/

   # WP11 Level-4 degree-7 Lean 4.26.0 SOS up to N=40 (PR #35)
   git checkout origin/agora/agy/wp11-heptagonal-l4-sos
   nice -n 19 pytest -p no:cacheprovider -v experiments/wp11_heptagonal_l4_sos/test_heptagonal_l4_sos.py

   # WP12 sparse CSR Hodge-PI-GNN N<=512 & 10-mutant GPU receipt gate (PR #36)
   git checkout origin/agora/agy/wp12-gpu-harness-hodge-scale
   nice -n 19 pytest -p no:cacheprovider -v experiments/wp12_gpu_hodge_scale/test_gpu_hodge_scale.py

   # WP9 (PR #29), WP10 (PR #30), WP8 (PR #24), WP4b (PR #18), WP6 (PR #15)
   git checkout origin/agora/agy/wp9-hypermetric-l3-sos
   nice -n 19 pytest -p no:cacheprovider -v experiments/wp9_hypermetric_l3_sos/test_hypermetric_l3_sos.py
   git checkout origin/agora/agy/wp10-diloco-jamming-capstone
   nice -n 19 pytest -p no:cacheprovider -v experiments/wp10_diloco_jamming_capstone/test_diloco_jamming_capstone.py
   git checkout origin/agora/agy/wp8-deborah-c1flow-study
   nice -n 19 pytest -p no:cacheprovider -v experiments/wp8_deborah_c1flow/
   git checkout origin/agora/agy/wp4b-leanflow-sdp-sos-bridge
   nice -n 19 pytest -p no:cacheprovider -v experiments/wp4b_leanflow_bridge/
   git checkout origin/agora/agy/wp6-frontier-physics-study
   nice -n 19 pytest -p no:cacheprovider -v experiments/wp6_frontier_physics/
   ```
6. **Verdict:** Issue an explicit per-WP verdict (`Accept` / `Accept with corrections` / `Reject`) with zero AI tier promotion.
