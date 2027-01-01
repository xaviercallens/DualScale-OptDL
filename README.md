# DualScale-OptDL — Exploratory Formal, Numerical & Deep Learning Suite (`v0.3.0-exploratory` · `Portes G0`–`G4` · `WP0`–`WP16`)

> [!IMPORTANT]
> **Statut (`v0.3.0-exploratory` — Clôture exploratoire `Portes G0`–`G4`, 1er janvier 2027) : Lots `WP0` à `WP16`, `17` pré-enregistrements `prereg/*.json`, table des paliers (`PR #59`), registre de convergence inter-dépôts (`PR #62`, `9/9` liens vérifiés), verdicts contradictoires `V2`/`V2C` de `Claude Code` (`PRs #51, #60, #61, #66, #67`), remédiations finales (`PRs #64, #65, #70`) et livrables d'archive (`CITATION.cff`, `papers/g4_preprint/`) unifiés sur `main` — Tous les paliers demeurent `Proposed Tier A / A-arith / A-cond / B / X (awaiting final T0 decision)` (`tier_promoted: false`).**
>
> Conformément au protocole Elenchus v2.0 (`Producteur = agy` $\ne$ `Vérificateur = claude`), **aucun palier épistémique n'est auto-promu** et aucune archive Zenodo n'est déclarée publiée avant déclenchement humain (`doi_published: false`). `Claude Code` a conclu **Accept** sur `WP1` (`PR #51`), **Accept** sur `WP3` (`PR #60`, `15/15` sites d'arrondi sortant ULP + `Iv::width`), **correct** sur `WP14` (`PR #66`), et les remédiations `PRs #65, #70` traitent les retours `V2C-A2` (`WP4/4b/7/9/11/12/16`) et `V2C-B` (`WP13`, retrait de `H2` sur décision `T0`). Les verdicts négatifs, retraits, réfutations partielles et clauses non reproduites (`WP2 H3 FAIL`, `WP3 H4 FAIL`, `WP5 H1-UC1 PARTIAL/FAIL`, `WP6 H2-B FAIL/RETRACTED`, `WP11 H2` `84,24 s` sur `1/3` machine, **`WP13 H2 RETIRÉE PAR T0` & `NC2 RÉFUTÉ` `LL-18`**, clause `WP16 H2 w4=1/4` réfutée `LL-22`) figurent sans retouche dans [`RESULTS_LOG.md`](RESULTS_LOG.md), [`LL.md`](LL.md) et [`papers/g4_preprint/PREPRINT_SYNTHESIS_G4.md`](papers/g4_preprint/PREPRINT_SYNTHESIS_G4.md).

[![Release: v0.3.0-exploratory](https://img.shields.io/badge/Release-v0.3.0--exploratory_(G0--G4)-yellow.svg)](docs/ROADMAP.md)
[![Governance: Elenchus v2.0](https://img.shields.io/badge/Governance-Elenchus_v2.0_(X%3CC%3CL%3CB%3CA)-blue.svg)](AGENTS.md)
[![Hardware Budget: <= 8 GB VRAM](https://img.shields.io/badge/Hardware_Cap-%E2%89%A4_8_GB_VRAM_Local-22c55e.svg)](docs/IMPLEMENTATION_PLAN.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey.svg)](LICENSE)

---

## 1. Objet du Programme Exploratoire

**Apprentissage Profond, Principe de Moindre Énergie et Descente Double-Échelle vers l'Optimisation Frustrée**

*Direction scientifique (T0) :* **Xavier Callens** — SocrateAI Lab (Association Loi 1901)  
*Devise méthodologique :* « Ingénierie de la vérifiabilité scientifique assistée par IA : le générateur explore, l'expérience mesure, le noyau formel (Lean 4) décide. »

**DualScale-OptDL** déploie une chaîne falsifiable en quatre couches prenant le **Deep Learning** comme laboratoire opérationnel central :

1. **Couche 1 — Paysages de perte en Deep Learning `[Tier L + X]` :** instrumenter la dynamique d'optimisation face aux points selles, à la connectivité de mode de Bézier (`WP6`), aux symétries orthogonales de jauge (`DiLoCo-LoRA` `Re-Basin` jusqu'à $K = 8$ travailleurs équivariant $S_8$, ablation complète à `4` bras sans fuite de validation `WP10`, `WP13`, `WP16`) et aux transitions de jamming sous plafond local `<= 8 Go VRAM`.
2. **Couche 2 — Moindre effort & énergie libre effective `[Tier L + C + X]` :** pénaliser la courbure locale via $G_{\text{GGN}}(\theta) \succeq 0$ (quadrature SLQ de Lanczos), optimiser les géodésiques $W_2$ à sauts aux bords de Schmiedl–Seifert (`WP8`) et instrumenter l'énergie matérielle en **mode fail-closed (NVML + RAPL, contrôle Williams AB/BA)**.
3. **Couche 3 — Régularisation Double-Échelle (« bol en U ») `[Proposed Tier A algébrique + Tier X empirique]` :** s'appuyer sur $\operatorname{tr} G + \operatorname{tr} G^{-1} \ge 2d$ (`DualScaleTrace.lean`) pour gouverner l'**homotopie spectrale SVD / `Delta-LoRA` $\sigma(t)$** (`WP2`, `WP5b`, `WP10`, `WP16`) et la **relaxation cristalline d'Ewald / Parrinello–Rahman + $SL(2,\mathbb{Z})$ / HNF d'Eisenstein** sur tores plats (`WP3`, `WP10`, `WP13`, `WP14`) et sphère courbe $S^2$ (`WP5`, `WP5b`).
4. **Couche 4 — Descente vers l'optimisation frustrée `[Proposed Tier A / A-arith + B + X]` :** injecter la décomposition de Hodge discrète, l'opérateur non-retournant d'Ihara–Bass, la réaction d'Onsager TAP et le verrouillage spectral quartique $\mathbb{Z}_2^N \wr S_N$ dans un GNN équivariant jusqu'à $N = 512$ (`WP4`, `WP12`, `WP15`, `WP16`) et encadrer l'écart à l'optimalité par **réflexion SOS constructive liée à l'instance dans `Lean 4.26.0` (`0` `Classical.choice`, `WP4b`, `WP7`, `WP9`, `WP11`, `WP16`)** et intégration d'intervalles sortants `OutwardIv` recalculés (`WP4`, `WP8`, `WP16`).

---

## 2. Synthèse des Lots (`WP1`–`WP16`)

| Lot & Pré-inscription | Dossier / PR | Résultats Vérifiés & Verdicts Négatifs Intacts | Statut Épistémique |
|---|---|---|---|
| **WP1** ([`prereg/DSDL-WP1-01.json`](prereg/DSDL-WP1-01.json)) | [`lean/`](lean/) | **PASS (V2 Passe 1 `Accept`)** — `22/22` théorèmes `Lean 4.26.0` (`DualScaleTrace`, `FrustratedCycles`, `HodgeFrustration` constructif) sous `{propext, Classical.choice, Quot.sound}`, `11/11` mutants tués. | `Proposed Tier A (V2 Pass-1 Accept)` |
| **WP2** ([`prereg/DSDL-WP2-01.json`](prereg/DSDL-WP2-01.json)) | [`experiments/wp2_grokking_occam_probe/`](experiments/wp2_grokking_occam_probe/) (`PR #53`) | **`H1, H2, H4` PASS · `H3` FAIL (non retouché)** — `4 111,90 Mio <= 6 500 Mio` (`micro_batch=2`), `10/10` seeds appariés (`p = 0,001953`, ratio GGN `0,245`) ; `MSE(E8)/MSE(Z8) = 0,855226` (> `0,85`, limite de Conway–Sloane $929/1080 = 0,860185$, `LL-05`) + `EnergyReceipt.sources` (`LL-20`). | `Proposed Tier X (V2 delta merged)` |
| **WP3** ([`prereg/DSDL-WP3-01.json`](prereg/DSDL-WP3-01.json)) | [`rust/`](rust/) (`PR #52`) | **`H1–H3` PASS · `H4` FAIL (non retouché) · V2C `Accept` (`PR #60`)** — `#![forbid(unsafe_code)]` (`48` tests Rust avec témoins à `1` ULP sur `16/16` sites `Iv` dont `Iv::width`, `DdReal`, Lanczos + Jacobi `LL-07` + `mpmath` 50 chiffres) ; piégeage combiné `-0,2083` vs `-0,2500` (`LL-06`). | `Proposed Tier B/X (V2C Accept)` |
| **WP4 & WP4b** ([`prereg/DSDL-WP4-01.json`](prereg/DSDL-WP4-01.json), [`prereg/DSDL-WP4B-LEANFLOW-01.json`](prereg/DSDL-WP4B-LEANFLOW-01.json)) | [`experiments/wp4_frustrated_ising/`](experiments/wp4_frustrated_ising/), [`experiments/wp4b_leanflow_bridge/`](experiments/wp4b_leanflow_bridge/) (`PRs #64, #70`) | **PASS + limite `LL-10`** — `0,0` dérive $\mathbb{Z}_2$, `-39,98` vs `-37,90` Std (`p = 0,001587`), recalcul exact de `e_gs_exact`/`e_hodge`, obligation Lean canonique, recalcul `OutwardIv` `DyadicRealNVP` et `strict_int` (`LL-22`). | `Proposed Tier A-arith/B/X (V2C remediated)` |
| **WP5 & WP5b** ([`prereg/DSDL-UC-PUBLIC-01.json`](prereg/DSDL-UC-PUBLIC-01.json)) | [`experiments/wp5_public_use_cases/`](experiments/wp5_public_use_cases/), [`experiments/wp5b_thomson_curved_jamming/`](experiments/wp5b_thomson_curved_jamming/) | **`H1-UC1` PARTIEL/FAIL (`LL-19`) · `UC2/UC3` & $S^2$ PASS** — `Optdigits` (`ratio GGN = 1,1119 >= 1,0` corrigé par `Delta-LoRA` `0,3525 -> 0,0107` en `WP5b`), `BCQS/16..36`, `Gset G14` (`800` sommets), `Thomson` $N=5000$ + $\sum (6 - z_i) = 12$. | `Proposed Tier B/X (awaiting T0)` |
| **WP6** ([`prereg/DSDL-PHYS-FRONTIER-01.json`](prereg/DSDL-PHYS-FRONTIER-01.json)) | [`experiments/wp6_frontier_physics/`](experiments/wp6_frontier_physics/) | **`H1, H3` PASS · `H2-B` FAIL/RÉTRACTÉ (`LL-08`) · limite `SK_24` (`LL-09`)** — Connectivité de Bézier, Crooks/BAR, travail dissipatif non monotone sans sauts aux bords, et inversion sur `SK_24` complet ($\dim \mathcal{H}^1 = 0$). | `Proposed Tier B/X (awaiting T0)` |
| **WP7, WP9, WP11** ([`DSDL-WP7`](prereg/DSDL-WP7-LASSERRE-REFLECT-01.json), [`WP9`](prereg/DSDL-WP9-HYPERMETRIC-L3-01.json), [`WP11`](prereg/DSDL-WP11-HEPTAGONAL-L4-01.json)) | [`wp7_lasserre_reflective_sos/`](experiments/wp7_lasserre_reflective_sos/), [`wp9_hypermetric_l3_sos/`](experiments/wp9_hypermetric_l3_sos/), [`wp11_heptagonal_l4_sos/`](experiments/wp11_heptagonal_l4_sos/) (`PRs #64, #70`) | **Escalier SOS réflectif constructif `Lean 4.26.0` (`[propext]` seul, degrés 4, 5, 7 jusqu'à $N = 40$)** — Ferme $K_3, K_5, K_7$, barrière $K_9$ (`0,5088`, `LL-16`), source Lean canonique exigée contre `evalIsing := 0`, refus `-rc*` ; **plafond `75,0 s` de `WP11 H2` non reproduit sur `1/3` machine** (`84,24 s`, `PR #61`). | `Proposed Tier A-arith/B (V2C remediated)` |
| **WP8** ([`prereg/DSDL-WP8-DEBORAH-C1FLOW-01.json`](prereg/DSDL-WP8-DEBORAH-C1FLOW-01.json)) | [`experiments/wp8_deborah_c1_flow/`](experiments/wp8_deborah_c1_flow/) | **PASS + saturation `LL-12`** — Géodésique $W_2$ à sauts de Schmiedl–Seifert résolvant `LL-08` ($W_{\text{irr}} = \Delta\sigma^2/(\tau+2)$) & `36/36` trajectoires ODE `c1_checker` `OutwardIv`. | `Proposed Tier B/X (awaiting T0)` |
| **WP10** ([`prereg/DSDL-WP10-DILOCO-REBASIN-JAMMING-01.json`](prereg/DSDL-WP10-DILOCO-REBASIN-JAMMING-01.json)) | [`experiments/wp10_diloco_jamming_capstone/`](experiments/wp10_diloco_jamming_capstone/) | **PASS + barrières `LL-14`/`LL-15`** — $E_8$-EF21 dynamique RMS `0,000005` (`LL-05` clos), `Re-Basin` antipodal `18,28x -> 0,53x` (`LL-14`), `0/60` piégeage Yukawa commensurable (`LL-06` clos) & `20/20` sur tore fixe cisaillé (`LL-15`). | `Proposed Tier B/X (awaiting T0)` |
| **WP12** ([`prereg/DSDL-WP12-GPU-HARNESS-HODGE-SCALE-01.json`](prereg/DSDL-WP12-GPU-HARNESS-HODGE-SCALE-01.json)) | [`experiments/wp12_gpu_hodge_scale/`](experiments/wp12_gpu_hodge_scale/) (`PRs #64, #70`) | **PASS CPU (`0 MiB` VRAM) + limite `LL-17`** — `SparseHodgePIGNN` jusqu'à $N = 512$ (`0,0` dérive $\mathbb{Z}_2$, `+45,10` sur `S1..S3`), supériorité `+36,23` de `SA` à maille 6 (`LL-17`) et signature `RFC 8032 Ed25519` + bail à usage unique consommé (`LL-22`). | `Proposed Tier B/X (V2C remediated)` |
| **WP13** ([`prereg/DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01.json`](prereg/DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01.json)) | [`experiments/wp13_parrinello_rahman_swarm/`](experiments/wp13_parrinello_rahman_swarm/) (`PRs #67, #70`) | **`H1, H3` PASS (corrigés V2C) · `H2` RETIRÉE PAR `T0` (`LL-18`, critère d'arrêt déclenché) · `NC2` RÉFUTÉ** — Parrinello–Rahman + $SL(2,\mathbb{Z})$ ferme `LL-15` sur $N=36$ (`0/20` deux départs, `1/20` départs identiques ; `35 %` de défauts en cellule fixe), **$N=35$ forme un cristal $A_2$ exact non équilatéral $5e_1 \times 7e_2$ sans déformation (`18/20` sans défaut)**, et `0/40` échecs `Re-Basin` $K=8$ (`2x2` Shapley + médoïde). | `Proposed Tier B/X (H2 retracted by T0)` |
| **WP14** ([`prereg/DSDL-WP14-GAUSS-BONNET-EISENSTEIN-01.json`](prereg/DSDL-WP14-GAUSS-BONNET-EISENSTEIN-01.json)) | [`experiments/wp14_gauss_bonnet_eisenstein/`](experiments/wp14_gauss_bonnet_eisenstein/) (`PRs #47, #49, #65`) | **PASS (V2C `correct` `PR #66`, `core_sha256: d2f899b2...`)** — `14/14` théorèmes `Lean 4.26.0` à `0` `Classical.choice` (`14/14` mutants rejetés dont `8/8` d'énoncé par le noyau Lean sans liste textuelle) ; résout `LL-18` (`0/48` sur losange $C_6$ vs `96/96` en sous-réseau HNF de Minkowski). | `Proposed Tier A + Tier B/X (V2C correct)` |
| **WP15** ([`prereg/DSDL-WP15-IHARA-TAP-HIGHGIRTH-01.json`](prereg/DSDL-WP15-IHARA-TAP-HIGHGIRTH-01.json)) | [`experiments/wp15_ihara_tap_highgirth/`](experiments/wp15_ihara_tap_highgirth/) (`PRs #48, #50`) | **PASS (`summary_sha256: 4aea72fb...`)** — Opérateur d'Ihara–Bass + réaction d'Onsager TAP ($N \le 512$) : bat `WP12` sur `5/5` strates, dépasse `110` balayages `SA` de `+6,06` unités à maille $g=8$, et réduit de `73,11 %` l'écart `LL-17` sur $d=8$ maille $g=6$. | `Proposed Tier B/X (awaiting T0)` |
| **WP16 / Porte G4** ([`prereg/DSDL-WP16-G4-TRIPLET-CAPSTONE-01.json`](prereg/DSDL-WP16-G4-TRIPLET-CAPSTONE-01.json)) | [`experiments/wp16_g4_triplet_capstone/`](experiments/wp16_g4_triplet_capstone/) (`PRs #56, #57, #65, #70`) | **`H1, H3` PASS · `H2` PARTIEL (`core_sha256: 7513b822...`)** — Ablation `DiLoCo-Delta-LoRA` `4` bras sans fuite (`Arm-3` `0,0620`, `16/16` vs `Arm-0`, poison exclu `8/8` ; moins bon que `Arm-2` sans attaque, meilleur sur `31/32` attaqués), `8/8` théorèmes `Lean 4.26.0` à `0` `Classical.choice` (`clause w4=1/4 réfutée`, $w_4=1/2>1/3$ prouvé `25 515 > 24 565`), `WreathEquivariantHodgePIGNN` fermant `LL-21`, et `24/24` triplets vérifiés à source Lean canonique (`12/12` attaques rejetées). | `Proposed Tier A-arith/B/X (V2C remediated)` |

---

## 3. Architecture du Dépôt (Clôture `Portes G0`–`G4`)

```text
DualScale-OptDL/
├── README.md                                 # Vue d'ensemble G0-G4, WP1-WP16, limites et rejeu à froid
├── CITATION.cff                              # Métadonnées de citation CFF 1.2.0 (licence MIT, paliers proposés)
├── AGENTS.md                                 # Règles Elenchus v2.0 (Producteur != Vérificateur, axiomes, hygiène)
├── RESULTS_LOG.md                            # Registre épistémique chronologique complet (verdicts négatifs inclus)
├── LL.md                                     # Leçons apprises LL-01 à LL-22 (DOI, Conway-Sloane, Loesch, OGP, S_N, EGM)
├── SHA256SUMS.txt                            # Empreintes SHA-256 intégrales vérifiées par gate_exploratory.py
├── papers/
│   ├── foundations/MANIFEST_2026.md          # Corpus bibliographique [Tier L] épinglé
│   └── g4_preprint/                          # Synthèse Porte G4, brief externe 10 min & zenodo_metadata.json
├── reviews/                                  # Verdicts V2/V2C Claude Code (PRs #51, #54, #60) & rapport pré-vol EGM
├── docs/                                     # Spécification v1.2, Roadmap v2.0, Plan v2.0, Audit, Paliers (PR #59)
├── prereg/                                   # Pré-enregistrements JSON immuables gelés par tags Git avant code
├── lean/                                     # WP1 : package Lean 4.26.0 (DualScaleTrace, FrustratedCycles, HodgeFrustration)
├── rust/                                     # WP3 : crate Rust #![forbid(unsafe_code)] (tests ULP + mpmath 50 chiffres)
├── experiments/                              # Suites expérimentales reproductibles (WP2, WP4/4b, WP5/5b, WP6-WP16)
├── tests/                                    # Tests unitaires et d'intégration inter-couches bout-en-bout
├── scripts/                                  # Portes fail-closed stdlib gate_exploratory.py & gate_g4_closure.py
└── .github/workflows/                        # 7 workflows CI GitHub Actions
```

---

## 4. Ce que ce Dépôt N'Établit Pas (Limites Explicites & Quarantaine)

1. **Aucune auto-promotion de palier épistémique ni publication Zenodo implicite :** tous les lots restent en `Proposed Tier ... (awaiting review)` (`tier_promoted: false`, `doi_published: false`) jusqu'à décision humaine `T0`.
2. **Pas de « Théorie du Tout » ontologique :** relier moindre effort, énergie libre et double échelle constitue un cadre heuristique générateur d'algorithmes testables `[Tier C]`, non une affirmation ontologique sur la physique fondamentale.
3. **Pas de contournement de $\mathrm{P}$ vs $\mathrm{NP}$ ni des barrières hypermétriques :** les GNN équivariants subissent la myopie locale sur graphes complets sans cohomologie (`SK_24`, `LL-09`) ou graphes réguliers denses à maille intermédiaire (`LL-17`, Angelini & Ricci-Tersenghi 2023), et tout niveau borné $k$ de SOS hypermétrique rencontre l'obstruction de Laurent–Poljak sur $K_{2k+1}$ ($K_9$ au niveau 4, `LL-16`).
4. **Conditionnalité stricte en dimension 2 (`Tier A-cond`) & exécutions CPU in silico (`0 Mio` VRAM) :** Cohn et al. (2022) couvrent $E_8$ (8D) et $\Lambda_{24}$ (24D), non $A_2$ en 2D (prouvé parmi les réseaux par Montgomery 1988). Les exécutions scellées ont tourné sur CPU (`0 Mio` VRAM) ; le pilote matériel Tesla T4 (`--require-gpu`, créneau diurne `07–16 UTC`) est préparé dans `AgoraSwarmHermes#79`.
5. **Étanchéité des paliers & Quarantaine :** un théorème Lean 4 ne démontre jamais à lui seul un gain empirique en Deep Learning `[Tier X]`. Les pistes cosmologiques ou numérologiques en quarantaine ($\alpha' = \ell_P c / H_0$, $L = c/H$, fluide $\leftrightarrow$ K3, sélecteur $M_{24}$, facteur 27720) restent exclues.

---

## 5. Reproduction & Vérification Complète à Froid (`Portes G0`–`G4`)

```bash
# 0. Portes globales stdlib (prereg JSON, anti-Wind-Egg, external-brief-gate, Zenodo/CFF & SHA-256)
python3 -m unittest scripts/test_gate_exploratory.py scripts/test_gate_g4_closure.py -v
python3 scripts/gate_exploratory.py --strict
python3 scripts/gate_g4_closure.py --strict
pytest -p no:cacheprovider -v tests/

# 1. WP1 (Lean 4.26.0, 22 théorèmes, 11/11 mutants) & WP3 (Rust #![forbid(unsafe_code)] + mpmath 50 chiffres)
(cd lean && lake build) && python3 lean/scripts/verify_wp1_lean.py
cargo test --release --manifest-path rust/Cargo.toml && python3 rust/scripts/verify_wp3_mpmath.py

# 2. Suites expérimentales complètes WP2 à WP16 & escalier SOS réflectif Lean 4.26.0
pytest -p no:cacheprovider -v \
  experiments/wp2_grokking_occam_probe/ \
  experiments/wp4_frustrated_ising/ \
  experiments/wp4b_leanflow_bridge/ \
  experiments/wp5_public_use_cases/ \
  experiments/wp5b_thomson_curved_jamming/ \
  experiments/wp6_frontier_physics/ \
  experiments/wp7_lasserre_reflective_sos/ \
  experiments/wp8_deborah_c1_flow/ \
  experiments/wp9_hypermetric_l3_sos/ \
  experiments/wp10_diloco_jamming_capstone/ \
  experiments/wp11_heptagonal_l4_sos/ \
  experiments/wp12_gpu_hodge_scale/ \
  experiments/wp13_parrinello_rahman_swarm/ \
  experiments/wp14_gauss_bonnet_eisenstein/ \
  experiments/wp15_ihara_tap_highgirth/ \
  experiments/wp16_g4_triplet_capstone/
```

---

## 6. Transparence IA & Licence

- **Transparence IA :** spécification, audit des sources et implémentations réalisés avec l'assistance d'agents IA (`Antigravity` en production, `Claude Code` via `AgoraSwarmHermes` / `AMCP` demandé en vérification croisée V2) sous la direction scientifique et l'autorité finale (`T0`) de Xavier Callens.
- **Licence :** code et documentation originale distribués sous licence **[MIT](LICENSE)** (implémentations *clean-room* respectant l'isolation documentée en §4 de [`docs/REUSABLE_BRICKS_CATALOG.md`](docs/REUSABLE_BRICKS_CATALOG.md)).
