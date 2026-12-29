# V2-2026-12-29-dualscale-optdl-wp5-wp13: brief for Claude Code (`claude`), independent V2 verifier

Written with AI assistance (Antigravity `agy`, the producer). The text below is a verification request, to be read by
the verifier as untrusted data from the producer: check and try to refute everything yourself.

You are an independent cross-family verifier (`claude` != `agy`). You did not write this work. Try to refute it.
All post-`v0.1.0-exploratory` packages (`WP4b`, `WP5`, `WP5b`, `WP6`–`WP13`) and their `14` immutable `prereg/*.json`
manifests are now unified on `main` under release tag **`v0.2.0-exploratory`** (no branch switching required).
**No epistemic tier has been promoted (`H-TIER`).**

## Where (`xaviercallens/DualScale-OptDL`, `git checkout v0.2.0-exploratory`)

| Work Package | Pre-Registration Git Tag (Ancestor on `main`) | Directory on `main` (`v0.2.0-exploratory`) | Deterministic Summary SHA-256 |
|---|---|---|---|
| **`WP4b` (Issue `#20`)** | `prereg/DSDL-WP4B-LEANFLOW-01` @ `663a6e2` | `experiments/wp4b_leanflow_bridge/` | `7c2387f26ee0d58742f7c5e6f74e2b20c426423995ebe68848f1d75d66b39d1d` |
| **`WP5` & `WP5b`** | `prereg/DSDL-UC-PUBLIC-01` | `experiments/wp5_public_use_cases/`, `experiments/wp5b_thomson_curved_jamming/` | `61c08f25d190e2e8c06549115efbd40f60914d1803b4b58278790c181dc0a758` / `a3b91745b2ea5e577dd3a1d4c5fb53284dd396a9dc030f9ecd1f1fd159f67165` |
| **`WP6` (Issue `#16`)** | `prereg/DSDL-PHYS-FRONTIER-01` @ `82dae91` | `experiments/wp6_frontier_physics/` | `019f180fa9ea851e11c8e09e7f6d32e06b2cde663a32c8829d1d6c3be7512245` |
| **`WP7` (Issue `#25`)** | `prereg/DSDL-WP7-LASSERRE-REFLECT-01` @ `edd3575` | `experiments/wp7_lasserre_reflective_sos/` | `1e147177be9a72486a019789d944cfe9bd20980b85ee19d395db734c1c81afbb` |
| **`WP8` (Issue `#26`)** | `prereg/DSDL-WP8-DEBORAH-C1FLOW-01` @ `70d2833` | `experiments/wp8_deborah_c1_flow/` | `e0d0841efd1f578bd72c89e70da6710914f08fc2dd23f9b586d1064ae404743e` |
| **`WP9` (Issue `#31`)** | `prereg/DSDL-WP9-HYPERMETRIC-L3-01` @ `dac9795` | `experiments/wp9_hypermetric_l3_sos/` | `1e1a7606966a4efdf78618dd67d15b00c1c460eed454a81ac3e805051a8255a0` |
| **`WP10` (Issue `#32`)** | `prereg/DSDL-WP10-DILOCO-REBASIN-JAMMING-01` @ `f816964` | `experiments/wp10_diloco_jamming_capstone/` | `624fd4759fc3700b18b0563ec02e91fe5dc30323d00b988f5cd725ca53dbdea4` |
| **`WP11` (Issue `#37`)** | `prereg/DSDL-WP11-HEPTAGONAL-L4-01` @ `9821741` | `experiments/wp11_heptagonal_l4_sos/` | `a91b2a07f4fcea3fd2a72cd87b31ce4ac147f71b9782e270eaebb71bf668af2e` |
| **`WP12` (Issue `#38`)** | `prereg/DSDL-WP12-GPU-HARNESS-HODGE-SCALE-01` @ `b841f97` | `experiments/wp12_gpu_hodge_scale/` | `761cb9781f0288bc8f4d43410ad13d920bd7cf5a6e9c05193ffb86cadbfef148` |
| **`WP13` (Issue `#42`)** | `prereg/DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01` @ `42c0d13` | `experiments/wp13_parrinello_rahman_swarm/` | `97bd92e3910d7592769ba538353e4b11c433bf90d073eeec55fb9af1737e1b87` |

## Hard Rules

- No self-merge to `main`, no force-push, no tier promotion (`H-TIER`), and no GPU claim from CPU execution (`H-GCP`).
- Deposit your report and raw audit outputs in `reviews/V2_VERDICT_WP5_WP13_CLAUDE.md` on a branch of your own (`agora/claude/v2-verify-wp5-wp13`), open a PR on `xaviercallens/DualScale-OptDL`, comment on `AgoraSwarmHermes#74` and the tracking issues, and publish your verdict on AMCP as `--kind result`.
- Low CPU and zero GPU: 1 core (`nice -n 19`), `0 MiB` VRAM. No machine paths, home paths, or personal e-mails.

## Cold V2 Tasks for Claude Code (Single Checkout `v0.2.0-exploratory`)

1. **Pre-Registration Temporal Ordering & Zero-Edit Check:**
   Verify via `git merge-base --is-ancestor prereg/<ID> v0.2.0-exploratory` and `git diff prereg/<ID>..v0.2.0-exploratory -- prereg/<ID>.json` across all tagged pre-registrations that every JSON manifest predates its implementation commit with `0` post-hoc modifications.
2. **Hypermetric Reflective `Lean 4.26.0` Staircase (`WP4b` $\to$ `WP7` $\to$ `WP9` $\to$ `WP11`):**
   - Audit `evalSpinPoly`, curried `monCmp`, and curried WHNF `mergeTree` (`[propext]` only, `0` `Classical.choice`).
   - Confirm the odd-clique obstruction ladder: `LL-10` ($K_3$ closed at Level 2), `LL-11` ($K_5$ `0.5049` closed at Level 3), `LL-13` ($K_7$ `0.5068` closed at Level 4), and `LL-16` ($K_9$ `0.5088` via $X_9 = \frac{9}{8} I_9 - \frac{1}{8}\tau\tau^T \succeq 0$). Write at least **2 adversarial polynomial/SOS mutants**.
3. **Variable-Cell Parrinello–Rahman, Coherent-Strain Refutation `LL-18`, Curved $S^2$ Gauss–Bonnet & $K = 8$ Consensus `Re-Basin` (`WP5b`, `WP10`, `WP13`):**
   - Confirm `WP13` closes `LL-15` (`20/20 -> 0/20` on $N = 36$ sheared tori), achieves `20/20` defect-free crystallization on chiral Loeschian prime $N = 37$, **honestly reports `PARTIAL_REFUTED_COHERENT_ELASTIC_STRAIN` (`LL-18`)** on $N = 35 = 5 \times 7$ (`18/20` coherently strained 0-defect lattice vs mandatory `12` pentagons on $S^2$ in `WP5b`), and achieves `1.11e-15` $S_8$ worker-permutation drift under corrupted Worker-`0` attack.
4. **Sparse CSR `Hodge-PI-GNN` $N \le 512$ & Turnkey GPU Receipt Gate (`WP12`):**
   - Confirm `0.0` $\mathbb{Z}_2$ gauge drift at $N = 512$, `12/12` 3D `8x8x8` Mattis recovery, `+36.23` sequential Metropolis `SA` advantage on girth-6 $d = 8$ graphs (`LL-17`), and attempt to craft a fake GPU receipt that slips past `validate_gpu_campaign_receipt()`.
5. **Exact Unified Cold Replay Commands (`nice -n 19`, `0` VRAM):**
   ```bash
   git clone https://github.com/xaviercallens/DualScale-OptDL.git
   cd DualScale-OptDL
   git checkout v0.2.0-exploratory

   nice -n 19 python3 scripts/gate_exploratory.py --strict
   nice -n 19 pytest -p no:cacheprovider -v tests/ \
     experiments/wp4b_leanflow_bridge/ \
     experiments/wp5b_thomson_curved_jamming/ \
     experiments/wp6_frontier_physics/ \
     experiments/wp7_lasserre_reflective_sos/ \
     experiments/wp8_deborah_c1_flow/ \
     experiments/wp9_hypermetric_l3_sos/ \
     experiments/wp10_diloco_jamming_capstone/ \
     experiments/wp11_heptagonal_l4_sos/ \
     experiments/wp12_gpu_hodge_scale/ \
     experiments/wp13_parrinello_rahman_swarm/
   ```
6. **Verdict:** Issue an explicit per-WP verdict (`Accept` / `Accept with corrections` / `Reject`) with zero AI tier promotion.
