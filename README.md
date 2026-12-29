# DualScale-OptDL — Exploratory Formal, Numerical & Deep Learning Suite (`v0.1.0-exploratory` + Post-Release Extensions)

> [!IMPORTANT]
> **Statut au 29 décembre 2026 (`main` @ `454867b`) : Lots `WP1`–`WP4`, `WP4b` et `WP7`–`WP12` fusionnés sur `main` ; `WP5b`, `WP6` et `WP13` ouverts en PRs — Tous les paliers sont maintenus en `Proposed Tier A / A-arith / B / X (awaiting independent cross-model review)`.**
>
> Conformément au protocole Elenchus v2.0 (`Producteur = agy` $\ne$ `Vérificateur = claude`), **aucun palier épistémique n'est auto-promu**. Les demandes d'audit contradictoire V2 couvrant `WP1`–`WP4` et `WP4b`–`WP13` sont publiées dans [`reviews/`](reviews/README.md), sur `AgoraSwarmHermes#74` et sur le bus signé AMCP (`--kind doc`). Tous les verdicts négatifs ou réfutations partielles pré-enregistrés (`WP2 H3 FAIL`, `WP3 H4 FAIL`, `WP6 H2-B FAIL/RETRACTED`, `WP13 H2 PARTIAL/REFUTED LL-18`) sont consignés sans retouche dans [`RESULTS_LOG.md`](RESULTS_LOG.md) et [`LL.md`](LL.md).

[![Release: v0.1.0-exploratory](https://img.shields.io/badge/Release-v0.1.0--exploratory-yellow.svg)](RESULTS_LOG.md)
[![Governance: Elenchus v2.0](https://img.shields.io/badge/Governance-Elenchus_v2.0_(X%3CC%3CL%3CB%3CA)-blue.svg)](AGENTS.md)
[![Hardware Budget: <= 8 GB VRAM](https://img.shields.io/badge/Hardware_Cap-%E2%89%A4_8_GB_VRAM_Local-22c55e.svg)](docs/IMPLEMENTATION_PLAN.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey.svg)](LICENSE)

---

## 1. Objet du Programme Exploratoire

**Apprentissage Profond, Principe de Moindre Énergie et Descente Double-Échelle vers l'Optimisation Frustrée**

*Direction scientifique (T0) :* **Xavier Callens** — SocrateAI Lab (Association Loi 1901)  
*Devise méthodologique :* « Ingénierie de la vérifiabilité scientifique assistée par IA : le générateur explore, l'expérience mesure, le noyau formel (Lean 4) décide. »

**DualScale-OptDL** explore une chaîne falsifiable en quatre maillons prenant le **Deep Learning** comme laboratoire opérationnel central :

1. **Couche 1 — Paysages de perte en Deep Learning `[Tier L + X]` :** instrumenter la dynamique d'optimisation face aux points selles, aux symétries orthogonales de jauge (`DiLoCo-LoRA` `Re-Basin` jusqu'à $K = 8$ travailleurs) et aux transitions de jamming sous plafond local `<= 8 Go VRAM`.
2. **Couche 2 — Moindre effort & énergie libre effective `[Tier L + C + X]` :** pénaliser la courbure locale via $G_{\text{GGN}}(\theta) \succeq 0$ (quadrature SLQ de Lanczos), optimiser les protocoles de transport $W_2$ à temps fini de Schmiedl–Seifert (`WP8`) et instrumenter l'énergie matérielle en **mode fail-closed (NVML + RAPL, contrôle Williams AB/BA)**.
3. **Couche 3 — Régularisation Double-Échelle (« bol en U ») `[Proposed Tier A algébrique + Tier X empirique]` :** s'appuyer sur $\operatorname{tr} G + \operatorname{tr} G^{-1} \ge 2d$ (`DualScaleTrace.lean`) pour gouverner l'**homotopie spectrale SVD / `Delta-LoRA` $\sigma(t)$** (`WP2`, `WP5b`, `WP10`) et la **relaxation cristalline d'Ewald / Parrinello–Rahman + $SL(2,\mathbb{Z})$** (`WP3`, `WP10`, `WP13`).
4. **Couche 4 — Descente vers l'optimisation frustrée `[Proposed Tier A / A-arith + B + X]` :** injecter la décomposition de Hodge discrète $\mathbb{Z}_2$-équivariante dans un GNN creux jusqu'à $N = 512$ (`WP4`, `WP12`) et encadrer l'écart à l'optimalité par **réflexion SOS constructive dans `Lean 4.26.0` (niveaux 1 à 4, degrés 2 à 7 jusqu'à $N = 40$ sous `[propext]` seul : `WP4b`, `WP7`, `WP9`, `WP11`)** et intégration d'intervalles sortants `OutwardIv` (`WP4`, `WP8`).

---

## 2. Synthèse des Lots Fusionnés sur `main` et des Extensions Ouvertes

| Lot & Pré-inscription | Emplacement | Résultats Vérifiés & Verdicts Négatifs Intacts | Statut Épistémique |
|---|---|---|---|
| **WP1** ([`prereg/DSDL-WP1-01.json`](prereg/DSDL-WP1-01.json)) | [`lean/`](lean/) (`main`) | **PASS** — `22/22` théorèmes `Lean 4.26.0` (`DualScaleTrace`, `FrustratedCycles`, `HodgeFrustration` constructif) sous `{propext, Classical.choice, Quot.sound}`, `11/11` mutants tués. | `Proposed Tier A (awaiting review)` |
| **WP2** ([`prereg/DSDL-WP2-01.json`](prereg/DSDL-WP2-01.json)) | [`experiments/wp2_grokking_occam_probe/`](experiments/wp2_grokking_occam_probe/) (`main`) | **`H1, H2, H4` PASS · `H3` FAIL (non retouché)** — `10/10` seeds appariés (`p = 0,001953`, ratio GGN `0,245`) ; `MSE(E8)/MSE(Z8) = 0,855226` (> `0,85`, limite de Conway–Sloane $929/1080 = 0,860185$, `LL-05`). | `Proposed Tier X (awaiting review)` |
| **WP3** ([`prereg/DSDL-WP3-01.json`](prereg/DSDL-WP3-01.json)) | [`rust/`](rust/) (`main`) | **`H1–H3` PASS · `H4` FAIL (non retouché)** — `#![forbid(unsafe_code)]` (`DdReal`, `Iv`, Lanczos + `mpmath` 50 chiffres) ; `Arm-D` élimine `100 %` des défauts locaux (`1,58 -> 0,00`) mais piégeage combiné `-0,2083` vs `-0,2500` (enroulement torique `LL-06`). | `Proposed Tier B/X (awaiting review)` |
| **WP4 & WP4b** ([`prereg/DSDL-WP4-01.json`](prereg/DSDL-WP4-01.json), `PR #17`) | [`experiments/wp4_frustrated_ising/`](experiments/wp4_frustrated_ising/), [`experiments/wp4b_leanflow_bridge/`](experiments/wp4b_leanflow_bridge/) (`main`) | **PASS + limite `LL-10`** — `0,0` dérive $\mathbb{Z}_2$, `-39,98` vs `-37,90` Std (`p = 0,001587`, comparé à `Greedy = -40,26`, `PT_SA = -42,62`), `10/10` certificats falsifiés rejetés ; pont rationnel Shor SDP-SOS + `RealNVP` (`LL-10` écart $-4/3$ sur $K_3$). | `Proposed Tier A-arith/B/X (awaiting review)` |
| **WP7, WP9, WP11** (`PRs #21, #27, #33`) | [`wp7_lasserre_reflective_sos/`](experiments/wp7_lasserre_reflective_sos/), [`wp9_hypermetric_l3_sos/`](experiments/wp9_hypermetric_l3_sos/), [`wp11_heptagonal_l4_sos/`](experiments/wp11_heptagonal_l4_sos/) (`main`) | **Escalier SOS réflectif constructif `Lean 4.26.0` (`[propext]` seul, degrés 4, 5, 7 jusqu'à $N = 40$)** — Ferme successivement $K_3$ (`WP7`, `LL-10`), $K_5$ (`WP9`, `LL-11`, `26,27 s`) et $K_7$ (`WP11`, `LL-13`, `62,71 s <= 75 s`), et établit la barrière $K_9$ (`0,5088`, `LL-16`). | `Proposed Tier A-arith/B (awaiting review)` |
| **WP8** (`PR #22`) | [`experiments/wp8_deborah_c1_flow/`](experiments/wp8_deborah_c1_flow/) (`main`) | **PASS + saturation `LL-12`** — Géodésique $W_2$ à sauts de Schmiedl–Seifert résolvant `LL-08` ($W_{\text{irr}} = \Delta\sigma^2/(\tau+2)$) & `36/36` trajectoires ODE `c1_checker` `OutwardIv`. | `Proposed Tier B/X (awaiting review)` |
| **WP10** (`PR #28`) | [`experiments/wp10_diloco_jamming_capstone/`](experiments/wp10_diloco_jamming_capstone/) (`main`) | **PASS + barrières `LL-14`/`LL-15`** — $E_8$-EF21 dynamique RMS `0,000005` (`LL-05` clos), `Re-Basin` antipodal `18,28x -> 0,53x` (`LL-14`), `0/60` piégeage Yukawa commensurable (`LL-06` clos) & `20/20` sur tore fixe cisaillé (`LL-15`). | `Proposed Tier B/X (awaiting review)` |
| **WP12** (`PR #34`) | [`experiments/wp12_gpu_hodge_scale/`](experiments/wp12_gpu_hodge_scale/) (`main`) | **PASS CPU (`0 MiB` VRAM) + limite `LL-17`** — `SparseHodgePIGNN` jusqu'à $N = 512$ (`0,0` dérive $\mathbb{Z}_2$, `+45,10` sur `S1..S3`, `12/12` Mattis 3D `8x8x8`), supériorité honnête `+36,23` de `SA` sur graphes de maille 6 $d=8$ (`LL-17`), et porte `--require-gpu` (`10/10` mutants GPU rejetés). | `Proposed Tier B/X (awaiting review & daytime T4 run)` |
| **WP5 / WP5b, WP6 & WP13** (`PRs #10, #14/#15, #40/#41, #43`) | Branches PR ouvertes | **`WP5b` (`PR #43`)** : selles Thomson $S^2$ ($N=12,24,32$ à `<= 4,2e-10`, `12` pentagones Gauss–Bonnet & `Delta-LoRA` `LL-19`) ; **`WP6` (`PR #15`)** : `H2-B FAIL/RETRACTED` (`LL-08`) & `SK_24` (`LL-09`) ; **`WP13` (`PR #41`)** : Parrinello–Rahman + $SL(2,\mathbb{Z})$ fermant `LL-15` (`20/20 -> 0/20` sur $N=36$), `20/20` chiral $N=37$, **réfutation honnête `H2 PARTIAL/REFUTED` sur $N=35=5\times 7$ déformé sans défaut (`LL-18`)**, et `0/40` échecs `Re-Basin` $K=8$ équivariant $S_8$. | `Proposed Tier B/X (awaiting review)` |

---

## 3. Architecture du Dépôt (`main`)

```text
DualScale-OptDL/
├── README.md                                 # Vue d'ensemble, résultats WP1-WP13, limites et rejeu à froid
├── AGENTS.md                                 # Règles Elenchus v2.0 (Producteur != Vérificateur, axiomes, hygiène)
├── RESULTS_LOG.md                            # Registre épistémique chronologique complet (verdicts négatifs inclus)
├── LL.md                                     # Leçons apprises LL-01 à LL-19 (audits DOI, Conway-Sloane, Loesch, OGP)
├── SHA256SUMS.txt                            # Empreintes SHA-256 globales vérifiées par gate_exploratory.py --strict
├── reviews/                                  # Briefs d'audit contradictoire V2 Claude Code (WP1-WP4 & WP5-WP13)
├── docs/                                     # Spécification v1.2, Roadmap v1.3, Plan d'implémentation, Audit sources
├── prereg/                                   # Pré-enregistrements gelés par tags Git avant code
├── lean/                                     # WP1 : package Lean 4.26.0 (DualScaleTrace, FrustratedCycles, HodgeFrustration)
├── rust/                                     # WP3 : crate Rust #![forbid(unsafe_code)] + recoupement mpmath 50 chiffres
├── experiments/                              # WP2, WP4, WP4b, WP7, WP8, WP9, WP10, WP11, WP12 (+ PRs WP5b, WP6, WP13)
├── tests/                                    # Suite d'intégration inter-couches bout-en-bout (WP1-WP4)
├── scripts/                                  # Porte fail-closed stdlib gate_exploratory.py et autotests
└── .github/workflows/                        # Workflows CI GitHub Actions
```

---

## 4. Ce que ce Dépôt N'Établit Pas (Limites Explicites & Quarantaine)

1. **Aucune auto-promotion de palier épistémique :** tous les lots restent en `Proposed Tier ... (awaiting review)` jusqu'au dépôt des rapports contradictoires de `Claude Code` dans [`reviews/`](reviews/README.md) (`AgoraSwarmHermes#74`, AMCP `--kind doc`) et décision humaine `T0`.
2. **Pas de « Théorie du Tout » ontologique :** relier moindre effort, énergie libre et double échelle constitue un cadre heuristique générateur d'algorithmes testables `[Tier C]`, non une affirmation ontologique sur la physique fondamentale.
3. **Pas de contournement de $\mathrm{P}$ vs $\mathrm{NP}$ ni des barrières hypermétriques :** les GNN équivariants subissent la myopie locale sur graphes complets sans cohomologie (`SK_24`, `LL-09`) ou graphes réguliers à grande maille sans plaquettes courtes (`LL-17`, Angelini & Ricci-Tersenghi 2023), et tout niveau borné $k$ de SOS hypermétrique rencontre l'obstruction de Laurent–Poljak sur $K_{2k+1}$ ($K_9$ au niveau 4, `LL-16`).
4. **Conditionnalité stricte en dimension 2 (`Tier A-cond`) & aucun reçu GPU simulé :** Cohn et al. (2022) couvrent $E_8$ (8D) et $\Lambda_{24}$ (24D), non $A_2$ en 2D (prouvé parmi les réseaux par Montgomery 1988). Les exécutions Python/Rust/Lean présentes sur `main` ont tourné sur CPU (`0 MiB` VRAM) ; le pilote matériel Tesla T4 (`--require-gpu`, créneau `07–16 UTC`) est planifié séparément dans `AgoraSwarmHermes#79`.
5. **Étanchéité des paliers & Quarantaine :** un théorème Lean 4 ne démontre jamais à lui seul un gain empirique en Deep Learning `[Tier X]`. Les pistes cosmologiques ou numérologiques en quarantaine ($\alpha' = \ell_P c / H_0$, $L = c/H$, fluide $\leftrightarrow$ K3, sélecteur $M_{24}$, facteur 27720) restent exclues.

---

## 5. Reproduction & Vérification Complète en Local (`main`)

```bash
# 0. Porte globale d'hygiène, pré-enregistrement, anti-Wind-Egg, vocabulaire & SHA-256 + intégration WP1-WP4
python3 -m unittest scripts/test_gate_exploratory.py tests/test_cross_layer_end_to_end.py -v
python3 scripts/gate_exploratory.py --strict

# 1. WP1 (Lean 4.26.0, 22 théorèmes, 11/11 mutants) & WP3 (Rust #![forbid(unsafe_code)] + mpmath 50 chiffres)
(cd lean && lake build) && python3 lean/scripts/verify_wp1_lean.py
cargo test --release --manifest-path rust/Cargo.toml && python3 rust/scripts/verify_wp3_mpmath.py

# 2. Suites Python & escalier SOS réflectif Lean 4.26.0 fusionnés sur main (WP2, WP4, WP4b, WP7-WP12)
pytest -p no:cacheprovider -v \
  experiments/wp2_grokking_occam_probe/test_wp2.py \
  experiments/wp4_frustrated_ising/test_z2_gauge_invariance.py \
  experiments/wp4b_leanflow_bridge/test_leanflow_sdp_sos_bridge.py \
  experiments/wp7_lasserre_reflective_sos/test_lasserre_reflective_sos.py \
  experiments/wp8_deborah_c1_flow/test_deborah_c1_flow_study.py \
  experiments/wp9_hypermetric_l3_sos/test_hypermetric_l3_sos.py \
  experiments/wp10_diloco_jamming_capstone/test_diloco_jamming_capstone.py \
  experiments/wp11_heptagonal_l4_sos/test_heptagonal_l4_sos.py \
  experiments/wp12_gpu_hodge_scale/test_gpu_hodge_scale.py
```

---

## 6. Transparence IA & Licence

- **Transparence IA :** spécification, audit des sources et implémentations réalisés avec l'assistance d'agents IA (`Antigravity` en production, `Claude Code` via `AgoraSwarmHermes` / `AMCP` demandé en vérification croisée V2) sous la direction scientifique et l'autorité finale (`T0`) de Xavier Callens.
- **Licence :** code et documentation originale distribués sous licence **[MIT](LICENSE)** (implémentations *clean-room* respectant l'isolation documentée en §4 de [`docs/REUSABLE_BRICKS_CATALOG.md`](docs/REUSABLE_BRICKS_CATALOG.md)).
