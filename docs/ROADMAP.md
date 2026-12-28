# Feuille de Route Opérationnelle — DualScale-OptDL (v1.3 · Q1–Q2 2027 · 22 Semaines)

| Paramètre de pilotage | Règle contraignante (Elenchus v2.0 + Guide Anti-Dispersion 2026–2027) |
|---|---|
| **Direction scientifique (T0)** | Xavier Callens — SocrateAI Lab (Association Loi 1901) |
| **Version & Base d'audit** | **v1.3** (28 déc. 2026 — calibrée sur les **14 dépôts cibles** + scan transversal de réutilisation sur **64 dépôts clonés, 436 dépôts GitHub et 68 documents Google Drive**) |
| **Horizon & Contraintes** | **22 semaines (5 mois)** · **WIP ≤ 2** · **Zéro nouveau dépôt GitHub** · **≤ 8 Go VRAM local** (RTX 2070 + laptops Linux 32 Go RAM ; Cloud Run `min_replicas=0`) · **Producteur (Claude Code) ≠ Vérificateur (`agy`)** |
| **Accélérateurs clés réutilisés (~65 % du socle déjà codé)** | • **Phase 0 :** linters `prereg_lint.py`, `power_calc.py`, `lean_axioms_gate.py`, `gpu_receipt_check.py` (`QuantumComputing/scripts/`) + anti-vacuité *Wind-Egg* `elenchus_gate.py` (`AgoraSwarmHermes`).\ • **WP1 & WP4b (Lean 4) :** `A2TriangleBracket.lean` (plancher triangle Ising + borne duale d'Anderson, `QuantumComputing`) + `WassersteinCertificate.lean` (dualité faible LP, `QuantumFluids`).\ • **WP2 :** harnais NVML Williams (`OptimalEnergyAI`) + thread `pynvml` (`HiveMind/scripts/e15_lib.py`) + `lattice_quantizer.py` ($E_8$ + EF21) + mini-banc Grokking N5-A (Drive `1OEfWUT...`).\ • **WP3 :** `sundials-core/src/dual.rs` (nombres duaux) + portage Rust de `kahan_lanczos_min_eig` (`QuantumComputing`) + `cholesky_lower`/`det_spd` (`frustopt/src/linalg.rs`).\ • **WP4 :** intervalles purs Rust `Iv` + 2-jets Hessien `Jet` (`FrustratedOptimality/rust/frustopt/src/{interval,cert}.rs`) + `SocrateAI-Numerica` (`Ball(arb_struct)`, `c1_checker`, `I7`) + `LeanFlow` (`leanflow_mcp.lean.certify`) + `GWAYA` + `xgudhi-devel` + `equivariant_gnn.py`. |
| **Documents associés** | Catalogue des briques : [`REUSABLE_BRICKS_CATALOG_DualScale_OptDL.md`](./REUSABLE_BRICKS_CATALOG.md) · Spécification v1.2 : [`SPECIFICATION_DualScale_OptDL.md`](./SPECIFICATION.md) · Audit v1.2 : [`SOURCE_AUDIT_DualScale_OptDL.md`](./SOURCE_AUDIT.md) · Prereg WP1 : [`prereg/DSDL-WP1-01.json`](../prereg/DSDL-WP1-01.json) |

---

## 1. Architecture des Dépendances et Séquencement (WIP ≤ 2)

```mermaid
flowchart LR
    P0["Phase 0 (S0)\nHygiène DOI, Gate Unifié,\nPinning Tier L & Lock"] --> WP1A["WP1a / Étape 1 (S1-S4)\nFrustratedCycles & BornCHSH\nLean 4 Tier A"]
    P0 --> WP1B["WP1b / Étape 2 (S1-S4)\nHodgeFrustration Z2\nLean 4 Tier A"]

    WP1A --> G1{"Porte G1 (S4)\nAudit agy + T0\nRelecture Porte 1"}
    WP1B --> G1

    G1 --> WP2["WP2 / Étape 4 (S5-S12)\nSVD QLoRA + E8 + GGN-SLQ\nPortage NVML OptimalEnergyAI + RAPL\nHiveMind + OptimalEnergyAI"]
    G1 --> WP3["WP3 / Étape 3 (S5-S12)\nYukawa 288: Ewald kappa(t)\nKahan/f128 + Lanczos/Occam\nrusty-SUNDIALS"]

    WP2 --> G2{"Porte G2 (S12)\nReçus SHA-256\nTests Puissance"}
    WP3 --> G2

    G2 --> WP4A["WP4a / Étape 5 (S13-S17)\nHodge-PI-GNN (Z2) PyTorch\nvs PI-GNN, Greedy, SA/PT"]
    WP3 --> WP4B_PREP["Prérequis WP4b (S13-S16)\nDurcissement c1_checker (mutants)\n+ Pont leanflow_mcp.lean.certify"]

    WP4A --> G3{"Porte G3 (S17)\nInvariance Jauge\n& Pont Intervalles"}
    WP4B_PREP --> WP4B["WP4b / Étape 6 (S17-S22)\nBoltzmann Generator Certifié\nVeridials + LeanFlow + GWAYA"]
    G3 --> WP4B

    WP4B --> G4{"Porte G4 (S22)\nTriplet Certifié\nPreprint + Archive Zenodo"}
```

---

## 2. Phase 0 — Hygiène, Réparation des Sources & Outillage (Semaine 0 · 3–5 jours)

| Tâche | Action concrète | Critère de fin (Definition of Done) | Responsable |
|---|---|---|---|
| **P0.1 — Purge des DOI erronés** | Corriger `10.5281/zenodo.20068724` (Kwon & Shin → `24216837`/`24534472`/`24539567`) et `10.5281/zenodo.23095224` (Laya-LoRA → `25570824`/`23123923`), mettre à jour `FrustratedOptimality` vers `25485659` et corriger §2.3 CKMRV/$A_2$ dans les docs Drive actifs. | 0 DOI erroné ; dossier Drive v1.2 scellé SHA-256. | T0 + agy |
| **P0.2 — Script de porte unifié** | Créer `tools/gate_dualscale.sh` dans `LeanMaster` et `FrustratedOptimality` enchaînant les scripts réellement présents : `lake build`, `tools/statement_lock.py --check`, `tools/axiom_audit.py`, `tools/sorry_grep.py`, `repro/lean_certify.sh` et `leanchecker` (+ réutilisation du pattern `Controls.lean` d'`OptimalEnergyAI`). | Exit `0` sur `DualScaleStream2`, exit ≠ `0` sur mutant planté (`ctl_sorry`/`ctl_cheat`). | Claude Code → agy |
| **P0.3 — Épinglage corpus [Tier L]** | Générer `papers/foundations/MANIFEST_2026.md` (PDF + TXT + SHA-256) pour toutes les références Tier L (dont Angelini–Ricci-Tersenghi 2023, Lawson–Linden–Popescu 2010, MacKay 2003, CKMRV 2022, Ketcheson 2019, Conway–Sloane 1982). | `sha256sum -c` vert à 100 %. | T0 / agy |
| **P0.4 — Publication des 2 brouillons Zenodo Numerica (décision T0)** | Statuer sur la décision D1 de `SocrateAI-Numerica/papers/ZENODO_DRAFTS.md` (publier ou garder en brouillon `24929802` C1 v3 et `24929879` BIOMD742 avant de les citer). | Décision consignée ; aucun DOI réservé non publié cité comme publié. | T0 |

---

## 3. Phase 1 — Noyaux Formels Lean 4 : Cycles Frustrés & Hodge $\mathbb{Z}_2$ (Semaines 1–4 · WIP = 2)

> **Cible externe :** deux modules autonomes [Tier A], directement relisibles par **François Habdry (ENS)** et **Frédéric Legoff** (Porte 1).

### 3.1 WP1a (Étape 1) — `FrustratedCycles` & `BornCHSH` (`SocrateAI-Scientific-FrustratedOptimality`)
- **Cible :** `lean/FrustratedCycles/` (`lean/lakefile.lean`, toolchain `leanprover/lean4:v4.34.0-rc2`).
- **S1 :** Valider et tagger `prereg/DSDL-WP1-01` ([`prereg/DSDL-WP1-01.json`](../prereg/DSDL-WP1-01.json)) ; committer les brouillons Drive (`FrustratedCycle.lean`, `FrustratedCycleReal.lean`, `BornCHSH.lean` Parties 1–5) + signature verrouillée `SeriesResistanceNecessity.lean`.
- **S2–S3 (Claude Code — Producteur) :**
  - Porter `FrustratedCycle.lean` (Lean 4.26.0 → `v4.34.0-rc2`) et compiler `BornCHSH.lean` (Parties 1–5 dont plancher symplectique $S_{(1,1,1,1/3)} \le 8/3 - \delta^4/6$ et témoin $\delta=3/5$) + `FrustratedCycleReal.lean` sous Mathlib4.
  - Prouver `SeriesResistanceNecessity.lean` ($1/w_4 < \sum_{j=1}^3 1/w_j \implies$ avantage vectoriel strict par perturbation quadratique $\varepsilon_j = \varepsilon/w_j$).
  - Citer explicitement `Mathlib/Algebra/Star/CHSH.lean` et Lawson–Linden–Popescu (`arXiv:1011.6245`).
- **S4 (agy — Vérificateur) :** Rejeu `lake build` + `leanchecker` sur clone neuf, axiomes `{propext, Classical.choice, Quot.sound}` uniquement, **6/6 mutants M1–M6 tués**, contrôle négatif $\Phi = 0$, plus contre-vérification `mpmath` 50 chiffres de `born_chsh_phaseA.py`.

### 3.2 WP1b (Étape 2) — `HodgeFrustration` (`SocrateAI-Scientific-Agora-LeanMaster`)
- **Cible :** bibliothèque isolée `lean_lib HodgeFrustration` dans `lakefile.lean` (`v4.34.0-rc2`, import unidirectionnel hors `DualScaleStream2`).
- **S1 :** Committer `HodgeFrustration/Statements.lean` (Parties 1–4 depuis Drive `1SFqbPS...`), contrôle symbolique SymPy sur $K_3$ et $P_3$, verrouillage `tools/statement_lock.py`.
- **S2–S3 (Claude Code — Producteur) :** Prouver `hodge_decomposition_exists_unique` ($C^1(K) = \operatorname{Im}(\operatorname{grad}) \oplus \operatorname{Im}(\operatorname{curl}^*) \oplus \mathcal{H}^1(K)$ avec unicité et orthogonalité exacte) ; repli si friction `starProjection` : Gram–Schmidt / théorème du rang en dimension finie $\mathbb{R}^{|E|}$.
- **S4 (agy — Vérificateur) :** `tools/statement_lock.py --check`, `tools/axiom_audit.py`, `tools/sorry_grep.py`, `leanchecker`, contrôle positif $K_3$, contrôle négatif `treeP3` ($\mathcal{H}^1 = \{0\}$), **5/5 mutants tués**.

### 3.3 Porte de Sortie G1 (Fin Semaine 4)
- `AUDIT_REPORT_WP1A.md` & `AUDIT_REPORT_WP1B.md` `PASS` (autre famille de modèles) → décision T0 [Tier A] → envoi mono-sujet Porte 1.

---

## 4. Phase 2 — Bancs Empiriques & Numériques Sous Contrainte (Semaines 5–12 · WIP = 2)

### 4.1 WP2 (Étape 4) — Optimiseur DL Moindre Énergie & Double Échelle (`HiveMind` + `OptimalEnergyAI`)

**Accélération issue du scan `OptimalEnergyAI` :**
- Au lieu d'écrire une sonde NVML de zéro, on **porte directement le protocole NVML calibré** d'`OptimalEnergyAI/experiments/poc_energy_e0/` (fenêtres entrelacées de Williams, contrôle A/A ≤ 3 %, MDE 0,29 %) dans `HiveMind`, et on y ajoute la **mesure CPU/DRAM Linux RAPL** (`/sys/class/powercap/intel-rapl`, explicitement absente de `poc_energy_prefix/run.py`) afin de comptabiliser aussi le coût CPU du filtrage SVD et du quantificateur $E_8$ !
- On intègre dès la conception la leçon mesurée de `poc_energy_kernels` (H23.1 FAIL : sur GPU power-capped, les Joules suivent le temps mur) : **chaque bras rapporte conjointement $\Delta\mathcal{L}_{\text{val}}$, le temps mur, les Joules GPU NVML, les Joules CPU RAPL et le rendement total $\eta_{\text{phys}} = \Delta\mathcal{L}_{\text{val}} / E_{\text{tot}}$**.

- **S5–S6 :** Pré-enregistrement `prereg/DSDL-WP2-01.json` + tag Git. Modèle ≤ 8 Go VRAM (`Qwen2.5-Coder-1.5B` NF4 QLoRA $r=16$, pic VRAM ≤ 6,5 Go). 4 bras strictement appariés sur $K \ge 5$ graines × 3 rounds de fusion (15 paires Wilcoxon, budget Joules total identique) :
  - `Arm-0` (contrôle négatif) : DiLoCo-QLoRA standard ($\sigma=0$, pas de GGN-SLQ, moyenne simple).
  - `Arm-1` (ablation) : DiLoCo-QLoRA + quantification $E_8$ (`lattice_quantizer.py`, $\sigma=0$) — sépare le coût $E_8$ du gain homotopique.
  - `Arm-2` : Homotopie spectrale SVD $\sigma(t)$ ($s_k(\sigma) = s_k e^{-\sigma^2 (k/r)^2}$) + $E_8$.
  - `Arm-3` : Homotopie SVD $\sigma(t)$ + régularisation/sélection **GGN-SLQ (MacKay)** + pondération locale **Shapley-énergie** $\eta_i = \phi_i / E_i$.
  - *(Note contrôle issue d'`OptimalEnergyAI` v0.7.0 : fixer/randomiser les orientations de base SVD/$E_8$ sur ≥ 3 rotations de contrôle pour éviter l'artefact de 7–28 % observé en KLT.)*
- **S7–S9 (Claude Code — Producteur) :**
  - `src/hivemind/telemetry/energy_meter.py` (portage NVML Williams d'`OptimalEnergyAI` + RAPL CPU fail-closed `UNMEASURED`).
  - `src/hivemind/compress/dualscale_svd.py` (homotopie $\sigma(t)$ + $E_8$ + EF21 résiduel).
  - `src/hivemind/optim/ggn_slq_probe.py` (Gauss-Newton généralisée + Stochastic Lanczos Quadrature matrix-free, surcoût VRAM < 512 Mo).
  - `src/hivemind/swarm/local_shapley_energy.py` (Shapley local par voisinage + $\eta_i = \phi_i / E_i$).
- **S10–S12 (Exécution RTX 2070 + Audit agy) :** Scellement SHA-256, contrôle A/A NVML ≤ 3 % obligatoire. **Kill Criterion :** si `Arm-2`/`Arm-3` n'améliorent ni $\mathcal{L}_{\text{val}}$ (IC 95 %) ni la platitude GGN-SLQ à Joules totaux égaux, publier le résultat négatif en tête de tableau.

### 4.2 WP3 (Étape 3) — Banc Jamming Yukawa, Homotopie d'Ewald & Sonde Hessienne Rust (`rusty-SUNDIALS`)

**Ancrage `YUK-TRI-1` vérifié :** Sur `main_kappa2`, `hf_oc20/quench` donne 0/20 parfaits, 15/20 défectueux et **0/20 cols** (`hess_negative_runs = 0`).
- **S5–S6 :** Pré-enregistrement `prereg/DSDL-WP3-01.json` + tag Git.
  - **Puissance ≥ 80 % :** $n = 40$ configurations initiales appariées (`20 hf_oc20 + 20 uniform` déjà présentes dans `crates/qf-yukawa-crystal/data/initial/` ; nécessaire $n \ge 25$ pour passer de 75 % à 35 % de défauts ; test exact de McNemar apparié + IC Wilson 95 %).
  - **Budget `rhs_evals` strictement égal** entre `Arm-Quench` (contrôle négatif `YUK-TRI-1`), `Arm-Anneal` (Langevin existant) et `Arm-Ewald-Homotopy` (rampe $\kappa(t) : \kappa_0 \to \kappa_{\text{cible}}$ + trempe CVODE).
  - Ancrage $A_2$ étiqueté **`Tier A-cond`** (`triangular-universal-optimality-lean`), avec rappel de la limite harmonique `10.5281/zenodo.23721616`.
- **S7–S10 (Claude Code — Producteur) :**
  - `crates/sundials-core/src/compensated.rs` : sommation compensée Neumaier / double-double vérifiée contre `mpmath` 50 chiffres.
  - `crates/sundials-core/src/hessian_probe.rs` : sonde Hessienne matrix-free Lanczos (réorthogonalisée) + échappement de cols + facteur d'Occam $\frac{1}{2}\log\det(H^+)$.
  - `crates/qf-yukawa-crystal/src/ewald_homotopy.rs` : homotopie d'échelle $\kappa(t)$ + contrôle unilatéral `floor_check` contre $e_{\text{tri}}$.
- **S11–S12 (Campagne + Audit agy) :** 40 paires appariées + 3 contrôles obligatoires (`ctl_pos_perfect`, `ctl_neg_square_saddle` devant échapper les 72 modes négatifs, `ctl_neg_incommensurate_box` $N=289$). **Kill Criterion :** McNemar $p \ge 0{,}05$ à budget `rhs_evals` égal ou échec sur `ctl_neg_square_saddle`.

### 4.3 Porte de Sortie G2 (Fin Semaine 12)
- `AUDIT_REPORT_WP2.md` & `AUDIT_REPORT_WP3.md` vérifiés indépendamment + mise à jour `RESULTS_LOG.md` / `LL.md` → décision T0 d'ouverture de Phase 3.

---

## 5. Phase 3 — Descente vers l'Optimisation Frustrée & Certification (Semaines 13–22)

### 5.1 WP4a (Étape 5) — Prototype `Hodge-PI-GNN` ($\mathbb{Z}_2$) (Semaines 13–17 · WIP = 2 avec Prérequis WP4b)
- **Dépôt cible :** `SocrateAI-Scientific-FrustratedOptimality/experiments/hodge_pignn/` (zéro nouveau dépôt).
- **S13 :** Pré-enregistrement `prereg/DSDL-WP4A-01.json` ($n = 50$ instances/classe : Max-Cut $d$-réguliers $d \in \{3,5,8\}$, $n \in \{100,500,1000\}$ ; Edwards–Anderson 2D $L \in \{16,32\}$ et 3D $L \in \{6,8\}$).
- **Baselines obligatoires (contre-mesure Angelini & Ricci-Tersenghi 2023) :** `PI-GNN` standard (Schuetz 2022) + **Greedy (1/2-flip)** + **Recuit Simulé / Parallel Tempering** à budget temps/FLOPs égal.
- **S14–S16 (Claude Code) :** Couche de projection de Hodge discrète ($B_1, B_2 \to \operatorname{Im}(B_2^\top) \oplus \mathcal{H}^1$) strictement invariante sous $J_{ij} \to s_i s_j J_{ij}$ ; test unitaire d'invariance de jauge ($< 10^{-6}$ en `f32`, $< 10^{-12}$ en `f64` sur 100 transformations aléatoires).
- **S17 (Porte G3 — Audit agy) :** **Kill Criterion :** échec invariance de jauge OU `Hodge-PI-GNN` inférieur à `PI-GNN` sur graphes denses frustrés. *(Si `Hodge-PI-GNN > PI-GNN` mais `< SA/PT`, publier honnêtement ce résultat comme validation architecturale GNN + confirmation OGP/SA.)*

### 5.2 Prérequis WP4b (parallèle S13–S16) — Durcissement Veridials `c1_checker` + Pont `leanflow_mcp`
**Révision majeure v1.2 grâce au scan de `SocrateAI-Numerica` et `LeanFlow` :**
Au lieu d'inventer un crate `sundials-enclose` ex nihilo en 4 semaines, on s'appuie sur les briques **déjà éprouvées** des deux dépôts privés :
1. **Durcir `SocrateAI-Numerica/phase3/c1_checker`** : corriger les **2/4 mutants** détectés lors de son propre audit (`ν` optimiste et défaut tronqué qui passaient les barrières sans recoupement producteur) — porte préalable indispensable avant de certifier des bornes d'énergie libre !
2. **Valider l'adaptateur `SocrateAI-Scientific-Agora-LeanFlow/src/leanflow_mcp/lean/certify.py`** : relier la sortie JSON d'encadrement (`Arb` 256-bit / rationnels dyadiques) au générateur de certificats Lean 4 fail-closed (`interval claim → Lean → #print axioms`, ~1,7 s/certificat) et à `GWAYA` (`gwaya/ast_audit.py` + `gwaya/lean_gate.py`).
3. **Décision d'architecture réaliste (leçon Michaelis–Menten 13,7 ms/pas) :** pour le Boltzmann Generator en WP4b, prévoir deux voies pré-enregistrées :
   - **Voie A (Flux continu 2D/faible dim.) :** Probability Flow ODE polynomiale/lisse encadrée par `c1_checker` (Rust/Arb 256-bit) + `I7.stepRun` (Lean).
   - **Voie B (Ising $n \in \{12,16,20,24\}$ — recommandée par défaut contre le *wrapping effect*) :** Flux normalisant à **couplage affine triangulaire (RealNVP)** dont le Jacobien $\log|\det J|$ est une somme algébrique exacte certifiable directement en arithmétique de boules `Arb` + **`leanflow_mcp.lean.certify`** sans millions de pas ODE !

### 5.3 WP4b (Étape 6) — Boltzmann Generator Certifié & Boucle Duale Fail-Closed (Semaines 18–22 · WIP = 1)
- **Dépôts cibles :** `SocrateAI-Numerica` (`phase3/c1_checker` + `phase5/i7_verified_kernel`) + `SocrateAI-Scientific-Agora-LeanFlow` (`leanflow_mcp.lean`) + `GWAYA-GwenLayaOpenModel` (`ast_audit.py`, `lean_gate.py`) + `SocrateAI-Scientific-Agora-LeanMaster`.
- **S18 :** Pré-enregistrement `prereg/DSDL-WP4B-01.json` sur instances Ising/Max-Cut frustrées $n \in \{12, 16, 20, 24\}$.
- **S19–S20 :** Entraînement Boltzmann Generator léger (≤ 8 Go VRAM) + certification [Tier B] de la borne supérieure sur $F(q_\theta)$ (via `Arb` / `c1_checker`) + certification [Tier A] d'une borne inférieure duale rationnelle (relaxation SDP/LP ou décomposition de cycles) via **`leanflow_mcp.lean.certify`** + porte fail-closed **`GWAYA`**.
- **S21 (Tests adversariaux & Audit agy) :** Injecter **10 certificats duaux volontairement corrompus** (borne trop haute de $+10^{-6}$, `sorry`, axiome caché, intervalle non englobant, mutant `ν`) → **10/10 doivent être rejetés (`UNVERIFIED`, $E = 10^6$)**.
- **S22 (Porte G4) :** Rejeu clone neuf, contrôle `external-brief-gate` (« 10 premières minutes hostiles »), bilan complet honnête (incluant tous négatifs et limites OGP) et archivage Zenodo.

---

## 6. Checklist d'Exécution Immédiate (Semaine 0 → Jour 1)

1. **Valider les corrections v1.2** ([`SOURCE_AUDIT_DualScale_OptDL.md`](./SOURCE_AUDIT.md)) — notamment la purge des DOI `20068724` et `23095224` et la décision sur les 2 brouillons Zenodo de `SocrateAI-Numerica` (`24929802`, `24929879`).
2. **Choisir le dépôt hôte** pour archiver ces 4 fichiers (zéro nouveau dépôt : ex. `docs/dualscale_optdl/` dans `SocrateAI-Scientific-FrustratedOptimality` ou `SocrateAI-Scientific-Agora-LeanMaster`).
3. **Verrouiller et tagger [`prereg/DSDL-WP1-01.json`](../prereg/DSDL-WP1-01.json)** (`git tag prereg/DSDL-WP1-01`) pour lancer Phase 1 (**WP1a `FrustratedCycles`** + **WP1b `HodgeFrustration`**, WIP = 2).
