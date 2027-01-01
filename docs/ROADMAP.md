# Feuille de Route Exécutée & Clôture Exploratoire — DualScale-OptDL (v2.0 · Portes G0–G4)

| Paramètre de pilotage | État d'exécution final (`v2.0` — 1er janvier 2027 · `v0.3.0-exploratory` · Elenchus v2.0) |
|---|---|
| **Direction scientifique (`T0`)** | Xavier Callens — SocrateAI Lab (Association Loi 1901) |
| **Version & Couverture** | **v2.0 — Clôture exploratoire `Portes G0` à `G4`** (succède au plan prospectif `v1.3` du 28 déc. 2026 ; couvre **`17` pré-enregistrements `prereg/*.json` scellés par tags Git et tous fusionnés sur `main`**, les lots **`WP0` à `WP16`** fusionnés sur `main`, le registre de convergence [`CONVERGENCE.md`](./CONVERGENCE.md) `PR #62`, les verdicts contradictoires `V2`/`V2C` `PRs #51, #60, #61, #66, #67` et les remédiations finales `PRs #64, #65, #70`) |
| **Statut épistémique strict** | **`Proposed Tier A / A-arith / A-cond / B / X (awaiting final T0 decision)`** — aucune auto-promotion de palier (`tier_promoted: false`), aucune archive Zenodo déclarée publiée avant déclenchement humain (`doi_published: false`), exécutions numériques scellées **in silico sur CPU (`0 Mio` VRAM)**, harnais GPU diurne `--require-gpu` prêt (`AgoraSwarmHermes#79`). |
| **Intégrité des résultats négatifs** | **Sept verdicts négatifs / retraits / réfutations partielles / clauses non reproduites et sept barrières structurelles conservés intacts en tête de registre** : `WP2 H3 FAIL` (`LL-05`), `WP3 H4 FAIL` (`LL-06`), `WP5 H1-UC1 PARTIEL/FAIL` (`LL-19`), `WP6 H2-B FAIL/RÉTRACTÉ` (`LL-08`), `WP11 H2` plafond `75,0 s` non reproduit sur `1/3` machine (`84,24 s`, `PRs #51, #60, #61`), **`WP13 H2 RETIRÉE PAR T0` & `NC2 RÉFUTÉ` (`LL-18`, cristal $A_2$ exact non équilatéral $5e_1 \times 7e_2$ sans déformation, `PRs #67, #70`)**, clause `w4 = 1/4` réfutée vs $w_4 = 1/2 > 1/3$ prouvé `25 515 > 24 565` (`WP16 H2`, `LL-22`), plus `LL-09` (`SK_24`), `LL-10`/`LL-11`/`LL-13`/`LL-16` ($K_3 \to K_5 \to K_7 \to K_9$), `LL-17` ($d=8$ maille $6$), `LL-20` et `LL-21` ($S_N$ résolu en couronne). |
| **Livrables associés** | Spécification : [`SPECIFICATION.md`](./SPECIFICATION.md) · Plan d'implémentation v2.0 : [`IMPLEMENTATION_PLAN.md`](./IMPLEMENTATION_PLAN.md) · Audit des sources : [`SOURCE_AUDIT.md`](./SOURCE_AUDIT.md) · Convergence : [`CONVERGENCE.md`](./CONVERGENCE.md) · Catalogue des briques : [`REUSABLE_BRICKS_CATALOG.md`](./REUSABLE_BRICKS_CATALOG.md) · Préprint de synthèse G4 : [`../papers/g4_preprint/PREPRINT_SYNTHESIS_G4.md`](../papers/g4_preprint/PREPRINT_SYNTHESIS_G4.md) · Brief externe 10 min : [`../papers/g4_preprint/EXTERNAL_BRIEF_QA_10MIN.md`](../papers/g4_preprint/EXTERNAL_BRIEF_QA_10MIN.md) · Citation & métadonnées Zenodo : [`../CITATION.cff`](../CITATION.cff), [`../papers/g4_preprint/zenodo_metadata.json`](../papers/g4_preprint/zenodo_metadata.json) |

---

## 1. Architecture Exécutée des Dépendances (`G0` $\to$ `G4`, `WP0` $\to$ `WP16`)

```mermaid
flowchart LR
    P0["Phase 0 / Porte G0\nPurge DOI, Corpus Tier L,\ngate_exploratory.py (LIVRÉ)"] --> WP1A["WP1a — FrustratedCycles\nLean 4.26.0 : cycles + BornCHSH\n(LIVRÉ, 6/6 mutants tués)"]
    P0 --> WP1B["WP1b — HodgeFrustration\nLean 4.26.0 : Hodge Z2 + DualScaleTrace\n(LIVRÉ, 5/5 mutants tués)"]

    WP1A --> G1{"Porte G1\n22/22 thms Lean 4.26.0\nRevue V2 Claude Accept (PR #51)"}
    WP1B --> G1

    G1 --> WP2["WP2 — DL Moindre Énergie\nSVD QLoRA, E8-EF21, GGN-SLQ,\nNVML/RAPL fail-closed (H3 FAIL LL-05)"]
    G1 --> WP3["WP3 — Yukawa 2D Rust\nDdReal, Iv, Lanczos, Ewald\n48/48 tests (V2C Accept PR #60)"]

    WP2 --> G2{"Porte G2\nReçus SHA-256 + Correctifs V2/V2C\n(PR #52 Accept, PR #53 + LL-22)"}
    WP3 --> G2

    G2 --> WP4A["WP4a — Hodge-PI-GNN Z2\nvs PI-GNN, Greedy, PT/SA\n+ Wegner-Wilson (LIVRÉ)"]
    WP3 --> WP4B["WP4b — RealNVP Dyadique\n+ Pont SDP-SOS Shor -> Lean 4\nOutwardIv recalculé (LIVRÉ)"]

    WP4A --> G3{"Porte G3\nExtensions Falsifiables\nWP5..WP15 (11 lots fusionnés)"}
    WP4B --> G3

    G3 --> EXT["WP5/5b (S2 + Delta-LoRA) · WP6 (Crooks/SK24)\nWP7/9/11 (SOS L2->L3->L4 deg 7, 0 choice)\nWP8 (W2 + c1_checker) · WP10/13/14 (Re-Basin, PR-SL2Z, HNF)\nWP12 (CSR N=512 + Ed25519 GPU gate) · WP15 (Ihara-Bass + TAP)"]
    EXT --> WP16["WP16 — Capstone Porte G4\n4 bras DiLoCo sans fuite + Couronne Z2 wr S_N\n+ 24/24 Triplets liés à l'instance"]
    WP16 --> G4{"Porte G4\nPréprint + Brief 10 min\nCITATION.cff + Zenodo prêt T0"}
```

---

## 2. Phase 0 & `Porte G0` — Hygiène des Sources, Corpus `[Tier L]` & Portes Mécaniques (`COMPLÉTÉ`)

| Tâche initialement planifiée | Réalisation vérifiée dans le dépôt | Statut |
|---|---|---|
| **P0.1 — Purge des DOI erronés** | Purge complète des DOI inexistants ou hors-sujet (`20068724`, `23095224`, `11653594`), alignement de `FrustratedOptimality` (`10.5281/zenodo.25485659`) et qualification explicite de `Tier A-cond` (Montgomery 1988 vs CKMRV 2022 en 2D) consignés dans [`SOURCE_AUDIT.md`](./SOURCE_AUDIT.md) (`LL-01`, `LL-02`, `LL-22`). | **LIVRÉ (`6f6ad5e` $\to$ `G4`)** |
| **P0.2 — Portes mécaniques stdlib** | [`scripts/gate_exploratory.py`](../scripts/gate_exploratory.py) + [`scripts/test_gate_exploratory.py`](../scripts/test_gate_exploratory.py) (`1` positif + `4` mutants négatifs) complétés à la clôture par [`scripts/gate_g4_closure.py`](../scripts/gate_g4_closure.py) + [`scripts/test_gate_g4_closure.py`](../scripts/test_gate_g4_closure.py) (`1` positif + `10` mutants négatifs). | **LIVRÉ (`v0.1.0` $\to$ `G4`)** |
| **P0.3 — Épinglage corpus `[Tier L]`** | [`papers/foundations/MANIFEST_2026.md`](../papers/foundations/MANIFEST_2026.md) scellé dans [`SHA256SUMS.txt`](../SHA256SUMS.txt) (MacKay 2003, CKMRV 2022, Montgomery 1988, Conway & Sloane 1982/1999, Angelini & Ricci-Tersenghi 2023, Schmiedl & Seifert 2007, Laurent & Poljak 1995, Bass 1992). | **LIVRÉ (`SHA256SUMS.txt`)** |
| **P0.4 — Brouillons Zenodo non publiés** | Liste blanche stricte des DOI Zenodo audités imposée automatiquement par `gate_g4_closure.py` ; aucun DOI réservé ou non vérifié n'est admis. | **LIVRÉ (porte active)** |

---

## 3. Phase 1 & `Porte G1` — Noyaux Formels `Lean 4.26.0` (`COMPLÉTÉ`, Revue V2 Passe 1 `Accept`)

- **`WP1` (`prereg/DSDL-WP1-01.json`, `PR #1` fusionnée `d73853a`) :**
  - [`lean/DualScaleOptDL/DualScaleTrace.lean`](../lean/DualScaleOptDL/DualScaleTrace.lean) : plancher auto-dual $\operatorname{tr} G + \operatorname{tr} G^{-1} \ge 2d$ (`dualScale_ge`).
  - [`lean/DualScaleOptDL/FrustratedCycles.lean`](../lean/DualScaleOptDL/FrustratedCycles.lean) : cycles frustrés pondérés, seuil exact $w = 1/3$ des résistances en série et borne algébrique `BornCHSH` (`6/6` mutants `M1`–`M6` tués).
  - [`lean/DualScaleOptDL/HodgeFrustration.lean`](../lean/DualScaleOptDL/HodgeFrustration.lean) : décomposition orthogonale constructive `hodge_decomposition_exists_unique` ($C^1 = \operatorname{Im}(\operatorname{grad}) \oplus \operatorname{Im}(\operatorname{curl}^*) \oplus \mathcal{H}^1$), invariance de jauge $\mathbb{Z}_2$, témoin frustré $K_3$ et contrôle négatif `treeP3` (`5/5` mutants `M7`–`M11` tués).
  - **Extensions constructives `0` `Classical.choice` (`{propext, Quot.sound}` uniquement, mode fail-closed sans binaire Lean) :**
    - `WP14` (`PR #49` fusionnée `114918d` + durcissement `LL-22`) : identité de Gauss–Bonnet discrète $\sum_i (6 - z_i) = 6\chi$ et arithmétique d'Eisenstein–Loesch $\mathbb{Z}[\omega]$ (`14/14` théorèmes, `14/14` mutants rejetés par le noyau `Lean 4.26.0` sans liste textuelle).
    - `WP16` (`H2`, `PR #57` fusionnée `effb413` + durcissement `LL-22`) : invariance quartique en couronne $\mathbb{Z}_2 \wr S_N$ (`wreath_quartic_sum_inv`) et paramétrisation rationnelle stéréographique $S^1$ à $w_4 = 1/2 > 1/3$ et $w_4 = 1/3$ (`8/8` théorèmes, `10/10` mutants tués ; coquille de prose `w4 = 1/4` du pré-enregistrement divulguée en `LL-22`).
- **Verdict `Porte G1` :** `22/22` théorèmes `WP1` audités **Accept** par `Claude Code` en Passe 1 (`PR #51`), statut maintenu `Proposed Tier A` en attente de décision `T0`.

---

## 4. Phase 2 & `Porte G2` — Bancs Deep Learning Sobre & Cristallisation Rust (`COMPLÉTÉ` + Correctifs V2/V2C)

### 4.1 `WP2` + Ablations Multi-Tours `WP5b`, `WP10`, `WP13`, `WP16` (Couches 1 & 2)
- **Socle `WP2` (`prereg/DSDL-WP2-01.json`, `PR #2` `f685580` + correctif déterminisme NVML & `EnergyReceipt.sources` `PR #53` `be87b4f` `LL-20`) :**
  - Empreinte mémoire analytique NF4 QLoRA `Qwen2.5-Coder-1.5B` bornée à `4 111,90 Mio <= 6 500 Mio` en `micro_batch = 2` sur RTX 2070 (`3 470,01 Mio <= 4 800 Mio` en `micro_batch = 1` sur Tesla T4, `H1` PASS) ; sonde matrix-free `GGN-SLQ` + filtrage SVD (`10/10` graines appariées, ratio de courbure `0,245 <= 0,85`, `H2` PASS) ; télémètre matériel `NVML + RAPL` fail-closed (`UNMEASURED` sans estimation `TDP * temps`, champ `sources`, protocole AB/BA de Williams, `H4` PASS).
  - **Verdict négatif préservé (`H3` FAIL, `LL-05`) :** à échelle fixe, $\mathrm{MSE}(E_8)/\mathrm{MSE}(\mathbb{Z}^8) = 0{,}855226 > 0{,}85$ (limite asymptotique de Conway–Sloane $929/1080 = 0{,}860185$).
- **Fermeture complète des ablations §4.1 de la feuille de route :**
  - `WP5` & `WP5b` (`PRs #10, #43`, `LL-19`) : constat honnête `H1-UC1 PARTIEL/FAIL` (`ratio GGN = 1,1119 >= 1,0`) sous amortissement multiplicatif cumulé (`0,3525`), résolu par le filtrage incrémental `Delta-LoRA` (`0,0107`).
  - `WP10` & `WP13` (`PRs #30, #41`, `LL-14`) : normalisation RMS dynamique $E_8$-EF21 (`0,000005`) et alignement spectral-médoïde `Re-Basin` $O(8)$ jusqu'à $K = 8$ travailleurs équivariant $S_8$ (`1,11e-15`, `0/40` échecs sous attaque du travailleur `0`).
  - **`WP16 H1` (Ablation finale à `4` bras appariés §4.1, budget strict `72` évaluations mini-lots/essai, zéro fuite de validation `LL-22`) :** `Arm-0` optimisé sur grille `3x3` (`1,7768`), `Arm-1` ($E_8$-EF21 dynamique + `Re-Basin` vérifié sur `3` rotations orthogonales $O(8)$ avec écart relatif `0,0083 <= 0,05`, battant `Arm-0` sur `8/8` essais propres), `Arm-2` (`Delta-LoRA` $\sigma(t)$ + $E_8$-EF21 + `Re-Basin`, battant `Arm-1` sur `7/8` essais propres avec ratio de courbure GGN `0,7501 <= 0,85`), et `Arm-3` (+ `GGN-SLQ` Occam + `Shapley-énergie` évalués sur sonde synthétique de consensus médian sans accès à `(x_val, y_val)`, abaissant la MSE globale à `0,0620`, gagnant `16/16` essais face à `Arm-0` et attribuant un poids `0,0` au travailleur corrompu sur `8/8` essais attaqués).

### 4.2 `WP3` + Extensions Géométriques `WP5b`, `WP10`, `WP13`, `WP14` (Couche 3)
- **Socle Rust `WP3` (`prereg/DSDL-WP3-01.json`, `PR #3` `23e120f` + `PRs #9, #11, #52` `b15e7ac` — `V2C Accept` en `PR #60`) :**
  - Crate `#![forbid(unsafe_code)]` (`DdReal` `106` bits, intervalles sortants `Iv` vérifiés à `1` ULP sur les `16/16` sites `+,-,*,/,sqr,sqrt,width` contre `DdReal` et mutant `R2` en `PR #52` validé `15/15` en `PR #60` + `Iv::width`, sonde Lanczos + Jacobi `LL-07`, contre-vérification `mpmath` 50 chiffres, `48/48` tests Rust).
  - **Verdict négatif préservé (`H4` FAIL, `LL-06`) :** à boîte périodique fixe et $T=0$, l'homotopie d'Ewald élimine `100 %` des défauts locaux mais laisse `15/24` réseaux dans le secteur d'enroulement orthogonal (`-0,2083` vs `-0,2500`).
- **Résolution physique et arithmétique (`WP5b`, `WP10`, `WP13`, `WP14`) :**
  - `WP10` (`PR #30`) : recuit couplé Thermal-Ewald (`0/60` piégeage sur tore commensurable, barrière `20/20` sur tore fixe cisaillé `LL-15`).
  - `WP13` (`PRs #41, #67, #70`) : relaxation cellulaire de Parrinello–Rahman + réduction $SL(2,\mathbb{Z})$ (`20/20 -> 0/20` sur $N=36$, `1/20` avec départs identiques ; `35 %` de défauts en cellule fixe), **`H2` retirée par `T0` (`LL-18`, critère d'arrêt déclenché : $N=35 = 5\times 7$ forme un cristal $A_2$ exact non équilatéral $5e_1 \times 7e_2$ sans déformation sur `18/20` essais, et sans départ construit $N=37$ descend à `13/20 < 0,80`)**, et `NC2` réfuté (`5,56 -> 4,63`).
  - `WP5b` & `WP14` (`PRs #43, #49`) : séparation formelle (`Lean 4.26.0`, `0` `Classical.choice`) et numérique entre charge topologique de courbure sur $S^2$ ($\sum (6 - z_i) = 12$) et commensurabilité HNF d'Eisenstein sur $T^2$ (`0/48` non-loeschien sur losange $60^\circ$ vs `96/96` en sous-réseau HNF de Minkowski).

---

## 5. Phase 3, Extensions `WP6`–`WP15` & `Porte G3` $\to$ `Porte G4` (`COMPLÉTÉ`)

### 5.1 Descente Équivariante sur Graphes Signés Frustrés (`WP4a`, `WP12`, `WP15`, `WP16 H2`)
- **`WP4a` (`PR #4`) & `WP12` (`PR #36`, `PR #53` + `LL-22`) :** `HodgePIGNN` et `SparseHodgePIGNN` CSR jusqu'à $N = 512$ (`0,0` dérive $\mathbb{Z}_2$, `+45,10` unités sur graphes structurés `S1..S3`, `12/12` Mattis 3D `8x8x8`, porte matérielle `--require-gpu` exigeant une signature `RFC 8032 Ed25519` de l'hôte + bail actif non consommé pour `externally_attested`, rétrogradant tout reçu non signé à `attestation_fields_present_unverified`).
- **Limites OGP documentées et atténuation non-retournante (`WP6`, `WP12`, `WP15`) :** confirmation d'Angelini & Ricci-Tersenghi (2023) sur `SK_24` (`LL-09`) et sur $d=8$ maille $g=6$ (`LL-17`, `+36,23` unités pour `SA`), réduite de `73,11 %` (`+8,91`) en `WP15` (`PR #50` fusionnée `1524d00`) grâce à l'opérateur d'Ihara–Bass et au terme de réaction d'Onsager TAP, qui dépasse `110` balayages `SA` de `+6,06` unités à grande maille $g=8$.
- **Fermeture de la dérive de renumérotation $S_N$ (`WP16 H2`, `LL-21`) :** diagnostic de la dérive `8,0` sous permutation des sommets $S_N$ induite par l'ancrage sur l'indice `0` dans `WP4`, et résolution exacte (`0,0` dérive sur `40/40` transformations complètes $\mathbb{Z}_2^N \wr S_N \times S_{|E|}$, gain énergétique moyen `-1,65` unité sur l'ancrage `WP4`) par ensemencement spectral verrouillé via l'invariant quartique $\gamma_k = \sum_i u_1(i)^3 u_k(i)$.

### 5.2 Escalier d'Encadrement Dual `Lean 4.26.0` & Intervalles Sortants (`WP4b`, `WP7`, `WP8`, `WP9`, `WP11`, `WP16 H3`)
- **Flux continus & intervalles sortants recalculés (`WP4`, `WP4b`, `WP8`, `LL-22`) :** reconstruction systématique du flot `DyadicRealNVP` et recalcul `OutwardIv` de la borne supérieure variationnelle (tuant le mutant `wp4_haut.py` de `PR #60`), géodésique $W_2$ optimale de Schmiedl–Seifert résolvant `LL-08`, et `36/36` trajectoires ODE de Liouville vérifiées par `c1_checker` (`4/4` mutants `ν`/troncature tués).
- **Escalier SOS réflectif constructif `Lean 4.26.0` (`[propext]` seul, `0` `Classical.choice`, `0` validé si Lean absent) :**
  - Niveau 1 (`WP4b`, Shor SDP) $\to$ écart $-4/3$ sur $K_3$ (`LL-10`) ;
  - Niveau 2 (`WP7`, triangles Lasserre, $N \le 24$) $\to$ ferme $K_3$, barrière `0,5049` sur $K_5$ (`LL-11`) ;
  - Niveau 3 (`WP9`, hypermétrique pentagonal degré 5, $N \le 32$) $\to$ ferme $K_5$, barrière `0,5068` sur $K_7$ (`LL-13`) ;
  - Niveau 4 (`WP11`, hypermétrique heptagonal degré 7 `mergeTree` WHNF, $N \le 40$) $\to$ ferme $K_7$, démontre la barrière de Laurent–Poljak `0,5088` sur $K_9$ (`LL-16`), avec plafond horloge `<= 75,0 s` de `H2` **non reproduit sur `1` machine sur `3`** (`62,71 s`, `61,80 s`, `84,24 s`, décision `T0` `PR #61`).
- **Triplet Vérifiable de Clôture `Porte G4` (`WP16 H3`) :**
  - Sur `24` instances frustrées ($N \in \{12, 16, 20, 24\}$), `24/24` triplets $(x_{\text{cand}}, F_{\text{var,upper}}, E_{\text{dual}})$ vérifient $E_{\text{dual}} \le E_{\text{gs}} \le E(x_{\text{cand}}) \le F_{\text{var,upper}}$ avec recalcul `OutwardIv` du flot `DyadicRealNVP` (écart nul `0,0` sur `8/8` verres de Mattis `NC1`), `6/6` théorèmes représentatifs compilent dans `+leanprover/lean4:v4.26.0` en **liant explicitement les arêtes et les termes SOS de l'instance dans l'énoncé du théorème**, et **`12/12` triplets adversariaux** (sans aucune clé `force_lean_verdict`) sont rejetés en `UNVERIFIED` (`pénalité = 10^6`).

---

## 6. Clôture `Porte G4` — État des Revues Croisées & Portes Humaines `T0`

| Jalon de sortie `Porte G4` | Livrable dans le dépôt | Autorité restante (`T0` humain uniquement) |
|---|---|---|
| **Revues contradictoires V2 / V2C & Passe `Elephant-Goldfish`** | Passe 1 `Claude Code` [`PR #51`](https://github.com/xaviercallens/DualScale-OptDL/pull/51) (`WP1` Accept) ; Verdict `V2C` Consigne A [`PR #60`](https://github.com/xaviercallens/DualScale-OptDL/pull/60) fusionné sur `main` (`WP3` `PR #52` **Accept** + retours sur `WP4`, `WP7/9/11`, `WP12`, `WP14`) ; passe d'auto-vérification `Elephant-Goldfish` (`agora-egm-verify` + `Gemini Flash` à contexte zéro, [`reviews/EGM_GOLDFISH_PREFLIGHT_2026-12-31.md`](../reviews/EGM_GOLDFISH_PREFLIGHT_2026-12-31.md)) ayant corrigé `LL-22` avant relecture finale `Claude Code`. | Verdict inter-familles `Claude Code` sur les correctifs `LL-22` / `WP15` / `WP16` et fusion par `T0` (`no self-merge`). |
| **Seconde passe V2 à l'aveugle (`V2C`)** | Consignes [`PR #54`](https://github.com/xaviercallens/DualScale-OptDL/pull/54) (`reviews/V2C_CONSIGNES_SECONDE_PASSE.md`), table de correspondance des paliers [`docs/PALIERS_CORRESPONDANCE.md`](./PALIERS_CORRESPONDANCE.md) (`PR #59` fusionnée) et dossier récapitulatif [`reviews/V2_FINAL_CLOSURE_DOSSIER_G0_G4.md`](../reviews/V2_FINAL_CLOSURE_DOSSIER_G0_G4.md). | Validation finale par `Claude Code` et `T0`. |
| **Synthèse `Porte G4` & `external-brief-gate`** | [`papers/g4_preprint/PREPRINT_SYNTHESIS_G4.md`](../papers/g4_preprint/PREPRINT_SYNTHESIS_G4.md) + [`papers/g4_preprint/EXTERNAL_BRIEF_QA_10MIN.md`](../papers/g4_preprint/EXTERNAL_BRIEF_QA_10MIN.md) vérifiés mécaniquement par [`scripts/gate_g4_closure.py`](../scripts/gate_g4_closure.py) (`10/10` mutants rejetés). | Revue visuelle humaine finale (`T0`) avant tout partage externe. |
| **Campagne GPU physique (`H-GCP`)** | Harnais `--require-gpu` + signature `Ed25519` de bail hôte (`WP12`) et requête de créneau diurne `07h–16h59 UTC` [`AgoraSwarmHermes#79`](https://github.com/xaviercallens/AgoraSwarmHermes/pull/79). | Exécution supervisée sur Tesla T4 / RTX 2070 libre sur décision `T0`. |
| **Promotion de palier (`H-TIER`) & Dépôt Zenodo (`H-PUB`)** | [`CITATION.cff`](../CITATION.cff) et [`papers/g4_preprint/zenodo_metadata.json`](../papers/g4_preprint/zenodo_metadata.json) (`doi_published: false`, `tier_promoted: false`). | Décision souveraine `T0` de promotion de palier et de publication Zenodo. |
