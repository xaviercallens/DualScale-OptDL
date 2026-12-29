# DualScale-OptDL — Exploratory Formal, Numerical & Deep Learning Suite (`v0.1.0-exploratory`)

> [!IMPORTANT]
> **Statut (`v0.1.0-exploratory`) : Implémentation Exploratoire Complète des Lots `WP1` à `WP4` — Paliers maintenus en `Proposed Tier A / B / X (awaiting independent cross-model review)`.**
>
> Les quatre lots pré-enregistrés (`DSDL-WP1-01` à `DSDL-WP4-01`) ont été exécutés, vérifiés par CI GitHub Actions et fusionnés dans `main` (PRs `#1` à `#4`). Conformément au protocole Elenchus v2.0 (`Producteur != Vérificateur`), **aucun palier épistémique n'est auto-promu** et les **deux verdicts négatifs de seuil pré-enregistrés (`WP2 H3` et `WP3 H4`) sont rapportés intégralement sans retouche** dans [`RESULTS_LOG.md`](RESULTS_LOG.md) et [`LL.md`](LL.md).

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

1. **Couche 1 — Paysages de perte en Deep Learning `[Tier L + X]` :** instrumenter la dynamique d'optimisation face aux points selles, aux barrières métastables et aux transitions de jamming sous plafond local `<= 8 Go VRAM`.
2. **Couche 2 — Moindre effort & énergie libre effective `[Tier L + C + X]` :** pénaliser la courbure locale via la matrice positive semi-définie de Gauss-Newton généralisée $G_{\text{GGN}}(\theta) \succeq 0$ (quadrature stochastique de Lanczos SLQ) et instrumenter l'énergie matérielle en **mode fail-closed (NVML + RAPL, contrôle Williams AB/BA)**.
3. **Couche 3 — Régularisation Double-Échelle (« bol en U ») `[Proposed Tier A algébrique + Tier X empirique]` :** s'appuyer sur l'identité $\operatorname{tr} G + \operatorname{tr} G^{-1} \ge 2d$ (`dualScaleVec_ge`, qui dépend uniquement de `propext, Classical.choice, Quot.sound`) pour tester l'**homotopie spectrale SVD $\sigma(t)$** (WP2) et l'**homotopie spatiale d'Ewald $\kappa(t)$** (WP3).
4. **Couche 4 — Descente vers l'optimisation frustrée `[Proposed Tier A + B + X]` :** injecter la décomposition de Hodge discrète et le transport parallèle $\mathbb{Z}_2$ dans un GNN (`Hodge-PI-GNN`, WP4a) et encadrer l'écart à l'optimalité par intervalles sortants `OutwardIv` (`RealNVP` dyadique) et borne inférieure duale rationnelle fail-closed (WP4b).

---

## 2. Synthèse des Lots Implémentés (`WP1`–`WP4`)

| Lot & Pré-inscription | Dossier & Rapport | Résultats Vérifiés (y compris verdicts négatifs intacts) | Statut Épistémique |
|---|---|---|---|
| **WP1** ([`prereg/DSDL-WP1-01.json`](prereg/DSDL-WP1-01.json)) | [`lean/`](lean/) · [`wp1_lean_receipt.json`](lean/receipts/wp1_lean_receipt.json) | **PASS** — Noyaux Lean `4.26.0` sans dépendance externe (`DualScaleTrace`, `FrustratedCycles`, `HodgeFrustration` incluant `hodge_decomposition_exists_unique` constructif) : `22/22` théorèmes limités à `{propext, Classical.choice, Quot.sound}`, `11/11` mutants contre-factuels tués. | `Proposed Tier A (awaiting review)` |
| **WP2** ([`prereg/DSDL-WP2-01.json`](prereg/DSDL-WP2-01.json)) | [`experiments/wp2_grokking_occam_probe/`](experiments/wp2_grokking_occam_probe/) · [`REPORT_WP2.md`](experiments/wp2_grokking_occam_probe/REPORT_WP2.md) | **`H1, H2, H4, NC1–NC3` PASS · `H3` FAIL (non retouché)** — Budget VRAM `4 853,83 MiB <= 6 500 MiB` ; `10/10` victoires appariées à budget `480` unités (`p = 0,001953`, aplatissement `75,5 %` de $\lambda_{\max}(G_{\text{GGN}})$) ; `MSE(E8)/MSE(Z8) = 0,855226 < 1,0` (au-dessus du seuil `<= 0,85` à cause de la limite de Conway–Sloane $929/1080 = 0,860185$). | `Proposed Tier X (awaiting review)` |
| **WP3** ([`prereg/DSDL-WP3-01.json`](prereg/DSDL-WP3-01.json)) | [`rust/`](rust/) · [`REPORT_WP3.md`](rust/REPORT_WP3.md) | **`H1, H2, H3, NC1–NC4` PASS · `H4` FAIL (non retouché)** — Crate Rust `#![forbid(unsafe_code)]` + `mpmath` 50 chiffres (`DdReal` `rel_err = 0,0`, $w_c \in [1/3 \pm 2,22\times 10^{-16}]$, `100/100` séries, `4/4` planchers symplectiques, échappement selle carrée) ; `Arm-D` élimine `100 %` des défauts locaux de coordinence (`1,58 -> 0,00`) et réduit le piégeage combiné de `20/24` à `15/24` (`-0,2083` vs cible `-0,2500`), tandis que le recuit thermique `Arm-B` atteint `0/24` ($E = E_{A_2}$). | `Proposed Tier B/X (awaiting review)` |
| **WP4** ([`prereg/DSDL-WP4-01.json`](prereg/DSDL-WP4-01.json)) | [`experiments/wp4_frustrated_ising/`](experiments/wp4_frustrated_ising/) · [`REPORT_WP4.md`](experiments/wp4_frustrated_ising/REPORT_WP4.md) | **`H1–H4, NC1–NC3` PASS** — Dérive de jauge $\mathbb{Z}_2$ de `0,0` sur `100` transformations ; sur `50` graphes frustrés (`264` paramètres, `120` itérations), `Hodge_PIGNN` (`-39,98`) bat `Standard_PIGNN` (`-37,90`, `29V/13N/8D`, `p = 0,001587`), publié côte à côte avec `Greedy` (`-40,26`) et `ParallelTempering_SA` (`-42,62`) ; `4/4` encadrements $[E_{\text{dual}}, F_{\text{var,upper}}]$ ($n = 12..24$) et `10/10` certificats corrompus rejetés en fail-closed. | `Proposed Tier B/X (awaiting review)` |

---

## 3. Architecture du Dépôt

```text
DualScale-OptDL/
├── README.md                                 # Vue d'ensemble v0.1.0-exploratory, résultats WP1-WP4 et limites
├── AGENTS.md                                 # Règles Elenchus v2.0 (Producteur != Vérificateur, axiomes, hygiène)
├── RESULTS_LOG.md                            # Registre épistémique chronologique (incluant verdicts négatifs)
├── LL.md                                     # Leçons apprises LL-01 à LL-06 (audits DOI, Conway-Sloane, enroulement)
├── SHA256SUMS.txt                            # Empreintes SHA-256 globales vérifiées par gate_exploratory.py
├── docs/                                     # Spécification v1.2, Roadmap v1.3, Plan d'implémentation, Audit sources
├── prereg/                                   # Pré-enregistrements gelés par tags Git (DSDL-WP1-01 .. DSDL-WP4-01)
├── lean/                                     # WP1 : package Lean 4.26.0 (DualScaleTrace, FrustratedCycles, HodgeFrustration)
├── rust/                                     # WP3 : crate Rust #![forbid(unsafe_code)] + recoupement mpmath 50 chiffres
├── experiments/
│   ├── wp2_grokking_occam_probe/             # WP2 : Dual-Scale SVD, GGN-SLQ, E8-EF21, télémétrie énergie fail-closed
│   └── wp4_frustrated_ising/                 # WP4 : Hodge-PI-GNN Z2-équivariant & certificateur dual/intervalle
├── scripts/                                  # Porte d'hygiène stdlib gate_exploratory.py et autotests
└── .github/workflows/                        # 5 workflows CI (hygiène globale + WP1 Lean + WP2 + WP3 Rust + WP4)
```

---

## 4. Ce que ce Dépôt N'Établit Pas (Limites Explicites & Quarantaine)

1. **Aucune auto-promotion de palier épistémique (`v0.1.0-exploratory`) :** tous les modules conservent le statut `Proposed Tier ... (awaiting review)` tant que la revue indépendante inter-familles de modèles (`AgoraSwarmHermes` / `claude`, requête AMCP `amcp-1cd70953cef14fc8`) et la validation formelle de palier par `T0` ne sont pas closes.
2. **Pas de « Théorie du Tout » ontologique :** relier moindre effort, énergie libre et double échelle constitue un cadre heuristique générateur d'algorithmes testables `[Tier C]`, non une affirmation ontologique sur la physique fondamentale.
3. **Pas de contournement de $\mathrm{P}$ vs $\mathrm{NP}$ :** les solveurs neuronaux (`Hodge-PI-GNN`, modèles génératifs) restent soumis aux barrières asymptotiques (*Overlap Gap Property*, Gamarnik 2021) ; sur `N <= 36`, le recuit simulé avec échange de répliques (`ParallelTempering_SA`, `-42,62`) surpasse la relaxation différentiable (`Hodge_PIGNN`, `-39,98`), conformément à Angelini & Ricci-Tersenghi (2023). L'apport propre de `WP4b` réside dans l'encadrement déterministe $[E_{\text{dual}}, F_{\text{var,upper}}]$ rejetant `10/10` certificats falsifiés.
4. **Conditionnalité stricte en dimension 2 (`Tier A-cond`) :** Cohn, Kumar, Miller, Radchenko & Viazovska (2022) couvrent $E_8$ (8D) et $\Lambda_{24}$ (24D), **pas** le réseau triangulaire $A_2$ en 2D (prouvé parmi les réseaux par Montgomery, 1988). La référence $E_{A_2}$ en WP3 est citée strictement comme `Tier A-cond`.
5. **Étanchéité des paliers & Quarantaine :** un théorème Lean 4 (dont `#print axioms` dépend uniquement de `propext, Classical.choice, Quot.sound`) ne démontre jamais à lui seul un gain empirique en Deep Learning `[Tier X]`. Les pistes cosmologiques ou numérologiques mises en quarantaine ($\alpha' = \ell_P c / H_0$, $L = c/H$, fluide $\leftrightarrow$ K3, sélecteur $M_{24}$, facteur 27720) restent exclues.

---

## 5. Reproduction & Vérification Complète en Local

```bash
# 0. Porte globale d'hygiène, pré-enregistrement, anti-Wind-Egg, vocabulaire & SHA-256
python3 -m unittest scripts/test_gate_exploratory.py -v
python3 scripts/gate_exploratory.py --strict

# 1. WP1 — Noyaux formels Lean 4.26.0, audit d'axiomes (22/22) & test de mutation (11/11 tués)
(cd lean && lake build)
python3 lean/scripts/verify_wp1_lean.py
sha256sum -c lean/SHA256SUMS.txt

# 2. WP2 — Homotopie SVD, sonde GGN-SLQ, E8-EF21 & énergie fail-closed
pytest -p no:cacheprovider experiments/wp2_grokking_occam_probe/test_wp2.py -v
sha256sum -c experiments/wp2_grokking_occam_probe/SHA256SUMS.txt

# 3. WP3 — Crate Rust #![forbid(unsafe_code)] & vérificateur indépendant mpmath 50 chiffres
cargo test --release --manifest-path rust/Cargo.toml
python3 rust/scripts/verify_wp3_mpmath.py
sha256sum -c rust/SHA256SUMS.txt

# 4. WP4 — Hodge-PI-GNN Z2-équivariant & porte duale/intervalle fail-closed (10/10 attaques rejetées)
pytest -p no:cacheprovider experiments/wp4_frustrated_ising/test_z2_gauge_invariance.py -v
sha256sum -c experiments/wp4_frustrated_ising/SHA256SUMS.txt

# 5. Suite unifiée de tests unitaires & d'intégration inter-couches (Lean 4 <-> Rust <-> Python)
pytest -p no:cacheprovider scripts/test_gate_exploratory.py \
  experiments/wp2_grokking_occam_probe/test_wp2.py \
  experiments/wp4_frustrated_ising/test_z2_gauge_invariance.py \
  tests/ -v
```

---

## 6. Transparence IA & Licence

- **Transparence IA :** la spécification, l'audit des sources et l'implémentation des lots `WP1`–`WP4` ont été réalisés avec l'assistance d'agents IA (`Antigravity` / `Gemini` en production, `AgoraSwarmHermes` / `Claude` en vérification croisée) sous la direction scientifique et l'autorité finale (`T0`) de Xavier Callens.
- **Licence :** code et documentation originale distribués sous licence **[MIT](LICENSE)** (implémentations *clean-room* respectant strictement l'isolation vis-à-vis des dépôts amont `AGPL-3.0`, `Apache-2.0` et `BSD-3-Clause` documentée en §4 de [`docs/REUSABLE_BRICKS_CATALOG.md`](docs/REUSABLE_BRICKS_CATALOG.md)).
