# Modules Expérimentaux & Ponts Certifiés (`experiments/`)

> **Règle de gouvernance ([`AGENTS.md`](../AGENTS.md)) :** aucun module expérimental confirmatoire n'est développé sans un manifeste `prereg/DSDL-*.json` validé, committé et taggé dans Git au préalable. Tous les résultats demeurent en `Proposed Tier ... (awaiting cross-model review)` tant que la revue V2 contradictoire (`Claude Code`, dossier [`../reviews/`](../reviews/README.md)) et la décision `T0` ne sont pas closes.

## Modules Fusionnés sur `main` (`<= 8 Go VRAM`, rejeu CPU `0 MiB` VRAM)

| Dossier sur `main` | Lot & Tag `prereg/*` | Contenu & Test de Vérification |
|---|---|---|
| [`wp2_grokking_occam_probe/`](wp2_grokking_occam_probe/) | **WP2** (`DSDL-WP2-01`) | Homotopie spectrale SVD $\sigma(t)$, sonde SLQ `ggn_slq_probe`, quantificateur $E_8$-EF21 (`H3 FAIL` Conway–Sloane conservé intact), allocation Shapley-énergie et compteur `EnergyMeter` fail-closed (`test_wp2.py`). |
| [`wp4_frustrated_ising/`](wp4_frustrated_ising/) | **WP4** (`DSDL-WP4-01`) | Complexe cellulaire 2D signé, `Hodge-PI-GNN` $\mathbb{Z}_2$-équivariant et certificateur dual/intervalle fail-closed rejetant `10/10` certificats falsifiés (`test_z2_gauge_invariance.py`). |
| [`wp4b_leanflow_bridge/`](wp4b_leanflow_bridge/) | **WP4b** (`prereg/DSDL-WP4B-LEANFLOW-01`) | Relaxation SDP-SOS rationnelle de Shor niveau 1 $\to$ sentinelle `Lean 4.26.0` et borne supérieure variationnelle `RealNVP` (`LL-10`, `test_leanflow_sdp_sos_bridge.py`). |
| [`wp7_lasserre_reflective_sos/`](wp7_lasserre_reflective_sos/) | **WP7** (`prereg/DSDL-WP7-LASSERRE-REFLECT-01`) | SOS Lasserre-Triangle niveau 2 (degré 4) et normaliseur polynomial réflectif constructif `Lean 4.26.0` (`[propext]` seul) jusqu'à $N = 24$ (`LL-10` clos, `LL-11` $K_5$ documenté, `test_lasserre_reflective_sos.py`). |
| [`wp8_deborah_c1_flow/`](wp8_deborah_c1_flow/) | **WP8** (`prereg/DSDL-WP8-DEBORAH-C1FLOW-01`) | Protocole géodésique $W_2$ à sauts aux bords de Schmiedl–Seifert (`LL-08` résolu, saturation `LL-12`) et `36/36` trajectoires Probability-Flow ODE certifiées par `OutwardIv` (`test_deborah_c1_flow_study.py`). |
| [`wp9_hypermetric_l3_sos/`](wp9_hypermetric_l3_sos/) | **WP9** (`prereg/DSDL-WP9-HYPERMETRIC-L3-01`) | SOS hypermétrique pentagonal niveau 3 (degré 5) et noyau réflectif `Lean 4.26.0` jusqu'à $N = 32$ (`LL-11` clos sur $K_5$, barrière $K_7$ `LL-13`, `test_hypermetric_l3_sos.py`). |
| [`wp10_diloco_jamming_capstone/`](wp10_diloco_jamming_capstone/) | **WP10** (`prereg/DSDL-WP10-DILOCO-REBASIN-JAMMING-01`) | $E_8$-EF21 à échelle RMS dynamique (`LL-05` clos), alignement orthogonal `Re-Basin` (`LL-14`) et recuit Yukawa périodique Thermal-Ewald (`LL-06` clos sur tore commensurable, barrière cisaillée `LL-15`, `test_diloco_jamming_capstone.py`). |
| [`wp11_heptagonal_l4_sos/`](wp11_heptagonal_l4_sos/) | **WP11** (`prereg/DSDL-WP11-HEPTAGONAL-L4-01`) | SOS hypermétrique heptagonal niveau 4 (degré 7) avec fusion `mergeTree` currifiée en WHNF dans `Lean 4.26.0` jusqu'à $N = 40$ (`LL-13` clos sur $K_7$, barrière $K_9$ `LL-16`, `test_heptagonal_l4_sos.py`). |
| [`wp12_gpu_hodge_scale/`](wp12_gpu_hodge_scale/) | **WP12** (`prereg/DSDL-WP12-GPU-HARNESS-HODGE-SCALE-01`) | `SparseHodgePIGNN` CSR jusqu'à $N = 512$ (`0,0` dérive $\mathbb{Z}_2$, `12/12` Mattis 3D, limite `SA` à maille 6 `LL-17`) et harnais GPU fail-closed `--require-gpu` pour `RTX 2070` / `Tesla T4` (`test_gpu_hodge_scale.py`). |

## Extensions Ouvertes en Pull Requests

- **`wp5_public_use_cases/` (`PR #10`) & `wp5b_thomson_curved_jamming/` (`PR #43`, hors-ligne *coach-clean*)** : cas publics (`Optdigits`, `Thomson` $S^2$ avec `12` pentagones de Gauss–Bonnet, `BCQS`, `Gset G14`) et correctif `Delta-LoRA` (`LL-19`).
- **`wp6_frontier_physics/` (`PR #14` $\to$ `PR #15`)** : connectivité de Bézier, Crooks/BAR, verdict négatif `H2-B FAIL/RETRACTED` (`LL-08`) et limite `SK_24` (`LL-09`).
- **`wp13_parrinello_rahman_swarm/` (`PR #40` $\to$ `PR #41`)** : relaxation à cellule variable Dual-Scale Parrinello–Rahman + $SL(2,\mathbb{Z})$ fermant `LL-15` (`0/20` piégé sur $N=36$), cristal chiral $N=37$ (`20/20`), réfutation honnête `PARTIAL_REFUTED_COHERENT_ELASTIC_STRAIN` sur $N=35=5\times 7$ (`LL-18`), et fusion $K=8$ `Spectral-Medoid Re-Basin` équivariante $S_8$.
