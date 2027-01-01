# Plan d'Implémentation Technique — DualScale-OptDL (v2.0 · Exécuté `WP0`–`WP16` & Clôture `Portes G0`–`G4`)

| Paramètre | Spécification opérationnelle |
|---|---|
| **Direction scientifique (T0)** | Xavier Callens — SocrateAI Lab (Association Loi 1901) |
| **Statut** | Plan d'implémentation exécuté **`[Proposed Tier C -> Proposed Tier A / A-arith / A-cond / B / X]`** — architecture fichier par fichier et commandes de validation à froid pour `WP0` à `WP16` (`Portes G0` à `G4`) |
| **Contraintes matérielles** | **≤ 8 Go VRAM local** (NVIDIA RTX 2070 8 Go + hôtes Linux 32 Go RAM) · Cloud Run `min_replicas=0` · aucun appel direct au T4 partagé hors PR étiquetée `agora:t4` approuvée par `T0` (`AgoraSwarmHermes#79`) |
| **Contraintes de gouvernance** | **WIP ≤ 2** · **Producteur ≠ Vérificateur** · `17` pré-enregistrements JSON scellés par tags Git et tous fusionnés sur `main` **avant** tout code expérimental · aucune promotion de palier par un agent (`tier_promoted: false`) |
| **Documents de référence** | [`SPECIFICATION.md`](./SPECIFICATION.md) · [`ROADMAP.md`](./ROADMAP.md) · [`SOURCE_AUDIT.md`](./SOURCE_AUDIT.md) · [`REUSABLE_BRICKS_CATALOG.md`](./REUSABLE_BRICKS_CATALOG.md) · [`../papers/g4_preprint/PREPRINT_SYNTHESIS_G4.md`](../papers/g4_preprint/PREPRINT_SYNTHESIS_G4.md) |

---

## 1. Architecture Modulaire & Flux Inter-Dépôts

Le dépôt `DualScale-OptDL` centralise la gouvernance, les manifestes `prereg/`, les portes d'hygiène légères et les prototypes autonomes (`experiments/`), tout en déléguant les bibliothèques formelles et les solveurs lourds à leurs dépôts hôtes existants :

```mermaid
flowchart TB
    subgraph HUB["xaviercallens/DualScale-OptDL (Dépôt Exploratoire MIT)"]
        PR["prereg/DSDL-WP*.json\n(Puissance + Distribution + Kill)"]
        GATE["scripts/gate_exploratory.py\n(Stdlib Gate + Tests Mutants)"]
        EXP["experiments/\n(Pilotes Grokking, Hodge-PI-GNN, RealNVP)"]
        LEDGER["RESULTS_LOG.md + LL.md\n+ SHA256SUMS.txt"]
    end

    subgraph WP1_REPOS["WP1 — Noyaux Formels Lean 4 (v4.26.0)"]
        FO["SocrateAI-Scientific-FrustratedOptimality\nlean/FrustratedCycles/ (MIT)"]
        LM["SocrateAI-Scientific-Agora-LeanMaster\nHodgeFrustration/ (Apache-2.0)"]
        QC["SocrateAI-Scientific-QuantumComputing\nA2TriangleBracket.lean (MIT)"]
    end

    subgraph WP2_REPOS["WP2 — Deep Learning Sobre (<= 8 Go VRAM)"]
        HM["HiveMind (AGPL-3.0)\nlattice_quantizer + dualscale_svd + ggn_slq"]
        OEA["OptimalEnergyAI (Privé)\nProtocole NVML Williams + oai_ml.core"]
    end

    subgraph WP3_REPOS["WP3 — Banc Jamming & Sondes Rust"]
        RS["rusty-SUNDIALS (BSD-3-Clause)\ncompensated + hessian_probe + ewald_homotopy"]
        TUO["triangular-universal-optimality-lean\nlean/Triangular/ (Tier A-cond, MIT)"]
    end

    subgraph WP4_REPOS["WP4 — Optimisation Frustrée & Encadrement Vérifiable"]
        NUM["SocrateAI-Numerica / Veridials (Privé)\nphase3/c1_checker (Arb 256b) + I7"]
        LF["SocrateAI-Scientific-Agora-LeanFlow (Privé)\nleanflow_mcp.lean.certify"]
        GW["GWAYA-GwenLayaOpenModel (MIT)\nast_audit.py + lean_gate.py"]
        QF["SocrateAI-Scientific-QuantumFluids\nWassersteinCertificate.lean"]
    end

    PR --> GATE
    GATE --> WP1_REPOS
    GATE --> WP2_REPOS
    GATE --> WP3_REPOS
    GATE --> EXP
    EXP --> WP4_REPOS
    LEDGER --- HUB
```

### Matrice d'isolation des licences lors des portages

| Sens du portage | Compatibilité | Action requise avant commit |
|---|---|---|
| `MIT` / `BSD-3-Clause` $\to$ `DualScale-OptDL` (`MIT`) | Directe | Conserver l'en-tête de copyright original (et mention LLNL pour `rusty-SUNDIALS`). |
| `Apache-2.0` (`LeanMaster`) $\to$ `DualScale-OptDL` (`MIT`) | Compatible avec attribution | Conserver la mention `Apache-2.0` sur tout fichier copié ou l'importer sans copie. |
| `AGPL-3.0` (`HiveMind`, `AEGIS-JEPA-X`) $\to$ dépôt `MIT` / `BSD` / `Apache-2.0` | **Bloquée par défaut** | **Ne jamais copier de fichier `AGPL-3.0` dans un dépôt permissif** sans un en-tête explicite de double licence signé par l'auteur unique (`Xavier Callens`, 0 dépendance tierce AGPL). Garder le code spécifique `HiveMind` dans `HiveMind`. |

---

## 2. Lot Transversal `WP0` — Portes Mécaniques & Pré-enregistrement (Semaine 0)

### 2.1 Dans `DualScale-OptDL` (déjà livré en `v0.1.0-exploratory`)

- **Fichier 1 :** `scripts/gate_exploratory.py` (Python 3.11+ bibliothèque standard uniquement, aucun paquet externe requis) :
  1. Vérifie tous les fichiers `prereg/*.json` : présence de `id`, `hypotheses` (chacune contenant un critère quantitatif chiffré), `negative_controls` ($\ge 1$ avec `expected_outcome`), `setup.seed`, `setup.input_distribution`, `setup.sample_size_justification`, `kill_criterion`, `limits`, et `tier` commençant par `proposed `.
  2. Scanne tous les fichiers `.lean` éventuels du dépôt à la recherche de *Wind-Eggs* (`def ... : Prop := True`, `theorem ... : True :=`), `sorry`, `admit`, `native_decide`, `opaque` ou `axiom` utilisateur.
  3. Scanne `README.md` et `docs/*.md` (hors citations d'audit dans `SOURCE_AUDIT.md` et règles dans `AGENTS.md`) contre le vocabulaire de sur-promesse interdit.
  4. Vérifie l'absence de fichiers parasites à la racine (ex. `0,5`, `1`, `-`) et contrôle l'intégrité exacte de `SHA256SUMS.txt`.
- **Fichier 2 :** `scripts/test_gate_exploratory.py` : tests unitaires `unittest` exécutant 1 contrôle positif + 4 contrôles négatifs plantés (pré-enregistrement sans calcul de puissance, *Wind-Egg* Lean, mot interdit, hash SHA-256 altéré) devant tous être rejetés (`exit != 0`).

### 2.2 Dans les dépôts Lean amont (`LeanMaster` & `FrustratedOptimality`)

- Créer `tools/gate_dualscale.sh` orchestrant les briques existantes (`B-GOV-01` à `B-GOV-04`) :
  ```bash
  #!/usr/bin/env bash
  set -euo pipefail
  TARGET_LIB="${1:?Usage: gate_dualscale.sh <LeanLibraryName> <LockFiles...>}"
  shift
  python3 tools/statement_lock.py --check "$@"
  python3 tools/sorry_grep.py "$TARGET_LIB"
  lake build "$TARGET_LIB"
  python3 tools/axiom_audit.py "$TARGET_LIB"
  leanchecker "$TARGET_LIB"
  ```

---

## 3. Lot `WP1` — Implémentation des Noyaux Formels Lean 4 (Semaines 1–4 · WIP = 2)

### 3.1 Sous-lot `WP1a` — `FrustratedCycles` dans `SocrateAI-Scientific-FrustratedOptimality`

- **Toolchain épinglé :** `leanprover/lean4:v4.26.0` (aligné sur `lean/lean-toolchain`).
- **Modification de `lean/lakefile.lean` :**
  ```lean
  lean_lib FrustratedCycles where
    roots := #[`FrustratedCycles]
    moreLeanArgs := #["-DmaxHeartbeats=1000000", "-DmaxRecDepth=8000"]
  ```
- **Arborescence exacte à créer sur la branche `wp1a/frustrated-cycles-bornchsh` :**
  ```text
  lean/
  ├── FrustratedCycles.lean
  └── FrustratedCycles/
      ├── FrustratedCycleInt.lean          # Port de FrustratedCycle.lean (9 thms sur ℤ) vers v4.26.0
      ├── FrustratedCycleReal.lean         # Théorèmes continus vectors_le_signs et one_third_real sur ℝ
      ├── BornCHSH.lean                    # Parties 1-5 extraites de Drive 1eLQb18...
      └── SeriesResistanceNecessity.lean   # Preuve constructive nouvelle (1/w4 < 1/w1 + 1/w2 + 1/w3)
  ```
- **Algorithme de preuve exact pour `SeriesResistanceNecessity.lean` (sans racine carrée) :**
  1. Pour des vecteurs unitaires planaires $(\cos\alpha_k, \sin\alpha_k)$ paramétrés rationnellement sur le cercle unité par la transformation stéréographique exacte :
     $$c(t) = \frac{1 - t^2}{1 + t^2}, \qquad s(t) = \frac{2t}{1 + t^2}, \qquad c(t)^2 + s(t)^2 = 1$$
     (ce qui évite `Real.cos` / `Real.sqrt` et ramène toute la preuve à de l'algèbre polynomiale/rationnelle pure dans `field_simp` + `nlinarith` !).
  2. Poser $t_1 = \varepsilon / w_1$, $t_2 = \varepsilon / w_2$, $t_3 = \varepsilon / w_3$ le long de la chaîne menant au lien frustré $w_4$ (de sorte que la déviation totale sur l'arête 4 est la somme des angles).
  3. Le développement rationnel de $S_w(\varepsilon) - (w_1 + w_2 + w_3 - w_4)$ factorise exactement $2\varepsilon^2 \big(w_4 (w_1^{-1} + w_2^{-1} + w_3^{-1}) - 1\big) / w_4 + O(\varepsilon^4)$ avec dénominateur strictement positif $(1 + t_j^2) > 0$. Pour $\varepsilon > 0$ explicite suffisamment petit (formule fermée rationnelle en $w_1, w_2, w_3, w_4$), l'inégalité stricte $S_w(\varepsilon) > w_1 + w_2 + w_3 - w_4$ se conclut en algèbre élémentaire, sans `Classical.choice` superflu.
- **Suite des 6 mutants obligatoires (`verify_agy/mutants_wp1a/`) :**
  - `M1_TsirelsonTwo.lean` : remplacer `2 * Real.sqrt 2` par `2` dans `born_tsirelson_bound` $\to$ doit échouer.
  - `M2_DropUnitNorm.lean` : supprimer `H u0 u0 = 1` dans `born_tsirelson_sq_bound` $\to$ doit échouer.
  - `M3_QuadraticFloor.lean` : remplacer `8/3 - δ^4 / 6` par `8/3 - δ^2` dans `born_symplectic_floor_raises_threshold` $\to$ doit échouer.
  - `M4_DropPosWeights.lean` : retirer `0 < w1` dans `SeriesResistanceNecessity` $\to$ doit échouer.
  - `M5_NonStrictThreshold.lean` : remplacer `<` par `≤` dans `1/w4 < 1/w1 + 1/w2 + 1/w3` $\to$ doit échouer (à $w_4 = 1/3$, l'avantage strict est nul).
  - `M6_AlphaLeTwo.lean` : remplacer `α ≤ 3` par `α ≤ 2` dans `chsh_graph_frustration` $\to$ doit échouer.

### 3.2 Sous-lot `WP1b` — `HodgeFrustration` dans `SocrateAI-Scientific-Agora-LeanMaster`

- **Toolchain épinglé :** `leanprover/lean4:v4.26.0` (aligné sur `lean/lean-toolchain`).
- **Modification de `lakefile.lean` (fin de fichier, sans import inverse dans `DualScaleStream2`) :**
  ```lean
  lean_lib HodgeFrustration where
    roots := #[`HodgeFrustration]
    moreLeanArgs := #["-DmaxHeartbeats=1000000", "-DmaxRecDepth=8000"]
  ```
- **Arborescence exacte sur la branche `wp1b/hodge-frustration` :**
  ```text
  HodgeFrustration.lean
  HodgeFrustration/
  ├── Statements.lean        # Signatures gelées par tools/statement_lock.py + Parties 1, 3, 4 (Drive 1SFqbPS...)
  └── OrthogonalDecomp.lean  # Preuve de hodge_decomposition_exists_unique en dimension finie
  ```
- **Stratégie de preuve exacte pour `hodge_decomposition_exists_unique` (avec plan B) :**
  - *Voie primaire (Mathlib4 `EuclideanSpace`) :* transporter `(K.E → ℝ)` vers `EuclideanSpace ℝ K.E` via `WithLp.equiv 2 (K.E → ℝ)` ; `inner` de `Statements.lean` coïncide définitionnellement avec le produit scalaire réel standard. Appliquer `Submodule.orthogonalProjection` sur les sous-espaces fermés (car de dimension finie, `Submodule.finiteDimensional_of_le`) $U_1 = \operatorname{Im}(\operatorname{grad} K)$ et $U_2 = \operatorname{Im}(\operatorname{curlAdj} K)$, qui sont mutuellement orthogonaux (`inner_grad_curlAdj_eq_zero` déjà prouvé en Partie 2 via `curl_comp_grad_eq_zero`). Le résidu $\omega_{\text{harm}} = \omega - P_{U_1}\omega - P_{U_2}\omega$ appartient à $U_1^\perp \cap U_2^\perp = \ker(\operatorname{div} K) \cap \ker(\operatorname{curl} K) = \operatorname{harmonicSpace} K$. L'unicité découle directement de `normSq_add_of_ortho` et `normSq_eq_zero_iff`.
  - *Plan B (zéro dépendance topologique si friction API `WithLp`) :* construire une base orthonormée finie par Gram–Schmidt algébrique sur une liste génératrice finie de $\operatorname{Im}(\operatorname{grad} K)$ (indexée par `Finset.univ : Finset K.V`) et de $\operatorname{Im}(\operatorname{curlAdj} K)$ (indexée par `Finset.univ : Finset K.F`) uniquement avec `Finset.sum` et `ring`.
- **Suite des 5 mutants obligatoires (`verify_agy/mutants_wp1b/`) :**
  - `M7_DropBoundaryClosed.lean`, `M8_FlipAdjointSign.lean`, `M9_BreakZ2Gauge.lean`, `M10_ClaimK3Balanced.lean`, `M11_ClaimTreeHasCycle.lean` (cible : 5/5 rejetés).

---

## 4. Lot `WP2` — Optimiseur DL Moindre Énergie & Double Échelle (Semaines 5–12)

### 4.1 Budget Mémoire Strict sur RTX 2070 (8 192 Mio VRAM)

Avant tout lancement, `scripts/qlora_vram_estimate.py` (`HiveMind` / `experiments/wp2_grokking_occam_probe/qlora_vram_estimate.py`) vérifie l'empreinte analytique suivante sur `Qwen2.5-Coder-1.5B` (4-bit NF4, séquence $L = 1024$, micro-batch $b = 2$ sur RTX 2070 / $b = 1$ sur Tesla T4, accumulation de gradient $= 8$) :

| Poste mémoire GPU | Empreinte analytique `qlora_vram_estimate.py` | Justification |
|---|---|---|
| Poids de base 1.5B en NF4 double-quant (`bitsandbytes`) | `858,50 Mio` | Poids gelés (`0,565` octet/param + métadonnées vocabulaire) |
| Adaptateurs QLoRA (`q,k,v,o,gate,up,down`, rang $r = 16$) + états AdamW | `281,75 Mio` | $18\,464\,768$ paramètres entraînables |
| Activations avec `gradient_checkpointing=True` ($b=2, L=1024$) + tampon CUDA (`420 Mio`) | `1 357,50 Mio` (`937,50 + 420,00`) | Re-calcul couche par couche (`888,75 Mio` = `468,75 + 420,00` à $b=1$) |
| Tampon sonde `GGN-SLQ` ($m = 16$ vecteurs de Krylov restreints aux seuls paramètres LoRA) | `1 614,15 Mio` (pic JVP/VJP inclus) | Lanczos opère **uniquement** sur $d_{\text{LoRA}} = 18\,464\,768$ scalaires (`1 441,01 Mio` à $b=1$) |
| **Pic total VRAM (`qlora_vram_estimate.py`)** | **`4 111,90 Mio` (`<= 6 500 Mio` RTX 2070)** · **`3 470,01 Mio` (`<= 4 800 Mio` T4 à $b=1$)** | Marge de sécurité `> 4,0 Go` sur RTX 2070 (à mesurer sur GPU réel via `NVML`) |

### 4.2 Modules Python à implémenter dans `HiveMind` (et pilote dans `DualScale-OptDL/experiments/`)

1. **`src/hivemind/telemetry/energy_meter.py` (portage `B-WP2-02` + `B-WP2-03` + extension RAPL) :**
   - Lit le compteur d'énergie cumulatif GPU via `pynvml.nvmlDeviceGetTotalEnergyConsumption(handle)` (en mJ) avec repli documenté sur intégration `nvmlDeviceGetPowerUsage` à 20 Hz (`e15_lib.py`).
   - Lit les compteurs CPU + DRAM Linux via `/sys/class/powercap/intel-rapl/intel-rapl:*/energy_uj` (gestion du débordement compteur `max_energy_range_uj`).
   - **Comportement fail-closed :** si NVML ou RAPL est inaccessible, retourne explicitement `status="UNMEASURED"` (interdiction absolue d'estimer des Joules par `TDP * wall_time`).
   - Applique l'entrelacement équilibré de Williams et valide le contrôle A/A (`|E_A1 - E_A2| / E_A1 <= 0.03`).

2. **`src/hivemind/compress/dualscale_svd.py` (homotopie spectrale SVD + $E_8$ `B-WP2-01`) :**
   - Pour chaque couche LoRA $\Delta W = B A$ ($B \in \mathbb{R}^{d_{\text{out}}\times r}, A \in \mathbb{R}^{r\times d_{\text{in}}}$, rang $r \le 32$), factoriser sans jamais former la matrice dense $d_{\text{out}}\times d_{\text{in}}$ :
     1. QR réduit : $B = Q_B R_B$ et $A^\top = Q_A R_A$ ($R_B, R_A \in \mathbb{R}^{r\times r}$).
     2. SVD minuscule $r \times r$ ($O(r^3)$, instantanée sur CPU/GPU) : $R_B R_A^\top = U \operatorname{diag}(s_1, \dots, s_r) V^\top$.
     3. Appliquer le filtre double-échelle $\tilde{s}_k(\sigma) = s_k \exp\!\big(-\sigma(t)^2 (k-1)^2 / r^2\big)$ avec $\sigma(t)$ décroissant de $\sigma_{\max}$ vers $\sigma_{\min} > 0$.
     4. Quantifier les facteurs filtrés par blocs de 8 sur le réseau $E_8$ via `lattice_quantizer.py` avec conservation du résidu `EF21` en RAM hôte (et contrôle sur 3 rotations orthogonales aléatoires partagées par graine pour neutraliser le biais d'orientation KLT de 7–28 % identifié dans `OptimalEnergyAI` v0.7.0).

3. **`src/hivemind/optim/ggn_slq_probe.py` (sonde de courbure de MacKay bien posée) :**
   - Opérateur implicite matrix-free $v \mapsto (G_{\text{GGN}}(\theta_{\text{LoRA}}) + \epsilon I) v$ sur un mini-lot de calibration fixe ($N_{\text{cal}} = 64$ séquences), calculé par produit Jacobien-vecteur (`torch.func.jvp`) suivi du Hessien de la perte cross-entropie au niveau des logits (toujours semi-défini positif !) et d'un `vjp`.
   - **Stochastic Lanczos Quadrature (SLQ)** : $n_{\text{probe}} = 4$ vecteurs de Rademacher $\pm 1$, $m = 12$ pas de Lanczos avec accumulation compensée de Kahan (`B-WP3-03`) et réorthogonalisation complète des 12 vecteurs $\to$ estime $\frac{1}{2}\log\det(G_{\text{GGN}} + \epsilon I)$ et $\lambda_{\max}(G_{\text{GGN}})$ pour guider le pas de décroissance de $\sigma(t)$.

4. **`src/hivemind/swarm/local_shapley_energy.py` :**
   - Pour un sous-essaim de $M \le 8$ pairs locaux (ou permutation Monte-Carlo tronquée à $K_{\text{perm}} = 16$ permutations stratifiées si $M > 8$), évalue la baisse marginale de perte $\phi_i = \mathbb{E}_{\pi}[\mathcal{L}_{\text{val}}(S_{\pi,i}) - \mathcal{L}_{\text{val}}(S_{\pi,i} \cup \{i\})]$ sur un mini-lot de validation public gelé de 16 exemples, divise par l'énergie déclarée/vérifiée $E_i$, et écarte tout nœud avec $\phi_i \le 0$ (cliquet monotone `bee_energy.py`).

5. **Pilote rapide préalable (`DualScale-OptDL/experiments/wp2_grokking_occam_probe/`) :**
   - Avant le run 1.5B complet, valider `dualscale_svd.py` et `ggn_slq_probe.py` en `< 15 min` sur l'addition modulaire $(a+b) \bmod 97$ (Simulation N5-A du *Protocole Maître*, 10 graines).

---

## 5. Lot `WP3` — Banc Jamming Yukawa, Sommation Compensée & Sonde Lanczos Rust (Semaines 5–12)

Tous les développements WP3 s'intègrent directement dans `xaviercallens/rusty-SUNDIALS` (`#![forbid(unsafe_code)]`).

### 5.1 Module 1 : `crates/sundials-core/src/compensated.rs`

- Implémenter deux primitives déterministes sans allocation :
  - `NeumaierSum` (additionneur en ligne $O(1)$ corrigeant le cas $|v| > |\text{sum}|$ où Kahan classique perd des bits) ;
  - `DdReal` (`hi: f64, lo: f64` par `two_sum` de Knuth et `two_prod` via `f64::mul_add` matériel FMA, précision ~106 bits mantisse $\approx 31$ décimales).
- **Tests unitaires obligatoires :** somme mal conditionnée d'Ogita–Rump–Oishi ($\sum x_i$ avec annulation de 16 ordres de grandeur) comparée à des constantes générées par `mpmath` (50 chiffres).

### 5.2 Module 2 : `crates/sundials-core/src/hessian_probe.rs`

- Portage Rust idiomatique de `kahan_lanczos_min_eig` (`B-WP3-03`) couplé aux nombres duaux `crates/sundials-core/src/dual.rs` (`B-WP3-02`) :
  ```rust
  pub struct HessianProbeConfig {
      pub lanczos_steps: usize,     // défaut : 32
      pub hutchinson_vecs: usize,   // défaut : 8
      pub occam_damping_mu: f64,    // défaut : 1e-6
      pub saddle_tol: f64,          // défaut : -1e-9
      pub seed: u64,
  }

  pub struct HessianProbeReport {
      pub lambda_min_proj: f64,
      pub unstable_direction: Option<Vec<f64>>,
      pub s_occam_intensive: f64,
      pub grad_evals_equiv: usize,  // comptabilisé à 2 * (lanczos_steps * hutchinson_vecs)
  }
  ```
- **Projection exacte des modes de jauge continus :** sur le tore périodique 2D ($N = 288$, dimension $2N = 576$), projeter à chaque itération de Lanczos hors du sous-espace de dimension 2 des translations uniformes $(e_x, e_y)$ afin que $\lambda_{\min,\text{proj}}$ mesure la première vraie valeur propre physique ($\lambda_3$ de `YUK-TRI-1`).
- **Test de contrôle négatif obligatoire :** sur le réseau carré `ctl_neg_square_saddle` ($17 \times 17 = 289$), `lambda_min_proj` doit être vérifié $< -0{,}40$ (valeur de référence `YUK-TRI-1` : `-0.4137`) et la perturbation le long de `unstable_direction` doit abaisser strictement l'énergie dès la relance CVODE.

### 5.3 Module 3 : `crates/qf-yukawa-crystal/src/ewald_homotopy.rs`

- Implémenter les 4 bras à **budget `N_eval_max` strictement égalisé** (où chaque appel force = 1 unité et chaque produit Hessien-vecteur = 2 unités) sur les **40 configurations initiales figées** (`20 hf_oc20 + 20 uniform`) :
  1. `Arm-A (Quench direct)` : baseline `YUK-TRI-1` à $\kappa = 2{,}0$ fixe (contrôle négatif : 15/20 défectueux sur `hf_oc20`).
  2. `Arm-B (Langevin Anneal)` : recuit thermique existant dans `qf-yukawa-crystal`.
  3. `Arm-C (Homotopie ouverte)` : rampe géométrique $\kappa(t) : \kappa_{\text{init}} = 0{,}35 \to \kappa_{\text{cible}} = 2{,}0$ en 8 paliers + trempe CVODE finale avec sommation `NeumaierSum`.
  4. `Arm-D (Homotopie fermée PID + sonde Lanczos)` : avancement de $\kappa$ asservi à `S_frust` (*Protocole Maître* §4.2), gel de $\kappa$ si `lambda_min_proj < 0` + échappement le long de `unstable_direction`.
- Vérifier sur **chaque** état final la non-violation du plancher conditionnel `floor_check` (`global_opt.rs`, `Tier A-cond` via `triangular-universal-optimality-lean`).

---

## 6. Lot `WP4` — `Hodge-PI-GNN` ($\mathbb{Z}_2$) & Encadrement Génératif Vérifiable (Semaines 13–22)

### 6.1 Sous-lot `WP4a` — Prototype `Hodge-PI-GNN` (`experiments/wp4a_hodge_pignn/`)

- **Construction du 2-complexe cellulaire $K = (V, E, F)$ :**
  - Sur grille Edwards–Anderson 2D/3D : $F =$ ensemble des plaquettes carrées élémentaires $C_4$.
  - Sur graphe général Max-Cut / QUBO $d$-régulier : extraction déterministe d'une base de cycles courts (longueur $\le g+1$ via BFS par arête, validée contre le premier nombre de Betti $\beta_1 = |E| - |V| + c$ et `xgudhi-devel` `B-WP4-05`).
- **Invariance de jauge $\mathbb{Z}_2$ exacte par construction :**
  - Sous une transformation de jauge locale sur les sommets $s_i \in \{-1, +1\}$ : les spins se transforment selon $\sigma_i \mapsto s_i \sigma_i$ et les couplages selon $J_{ij} \mapsto s_i s_j J_{ij}$.
  - Un GNN naïf qui agrège directement $J_{ij}$ sur les nœuds **brise** cette symétrie de jauge !
  - **Architecture `HodgeGaugeLayer` :**
    1. *Secteur invariant de plaquette/cycle (jauge-invariant pur) :* pour chaque face $f = (e_1, \dots, e_k) \in F$, calculer l'holonomie de jauge $\Phi_f = \prod_{e \in \partial f} \operatorname{sgn}(J_e) \in \{-1, +1\}$ et l'amplitude frustrée $\mathcal{A}_f = (\min_{e \in \partial f} |J_e|) \cdot \frac{1 - \Phi_f}{2}$, puis reprojeter sur les arêtes via $|B_2| \mathcal{A}$ (strictement invariant sous $J_{ij} \mapsto s_i s_j J_{ij}$).
    2. *Passage de messages équivariant de jauge (`GaugeEquivariantMPNN`) :* l'état latent de chaque sommet se sépare en un canal scalaire invariant $h_i^{\text{inv}} \in \mathbb{R}^{d_0}$ ($h_i^{\text{inv}} \mapsto h_i^{\text{inv}}$) et un canal vectoriel équivariant de spin $h_i^{\text{eq}} \in \mathbb{R}^{d_1}$ ($h_i^{\text{eq}} \mapsto s_i h_i^{\text{eq}}$). Les messages le long de $(i, j)$ transportent parallèlement le canal équivariant par la connexion de jauge $\tilde{h}_{j \to i}^{\text{eq}} = \operatorname{sgn}(J_{ij}) \, h_j^{\text{eq}}$ !
    3. *Lecture finale équivariante :* la prédiction souple de spin $\hat{m}_i = \tanh(w^\top h_i^{\text{eq}}) \in [-1, 1]$ se transforme exactement en $s_i \hat{m}_i$, de sorte que l'hamiltonien relaxé $\mathcal{L}_{\text{Ising}} = -\sum_{(i,j)} J_{ij} \hat{m}_i \hat{m}_j$ est **mathématiquement invariant à la précision machine près** sous toute transformation de jauge $s \in \{\pm 1\}^{|V|}$ !
- **Test unitaire bloquant (`test_z2_gauge_invariance.py`) :** 100 vecteurs de jauge aléatoires $s \in \{\pm 1\}^{|V|}$ $\implies \max |\mathcal{L}(J^s, \hat{m}(J^s)) - \mathcal{L}(J, \hat{m}(J))| < 10^{-12}$ en `float64` (`< 10^{-6}` en `float32`).
- **Benchmark équitable ($n = 50$ instances/classe, temps mur égalisé sur RTX 2070) :**
  - Comparer `Hodge-PI-GNN` contre `PI-GNN` (Schuetz et al. 2022, sans transport parallèle ni projecteur de plaquettes), `Greedy (1-flip + 2-flip)` et `Parallel Tempering / Simulated Annealing` (exigence d'Angelini & Ricci-Tersenghi 2023).

### 6.2 Sous-lot `WP4b` — Encadrement Dual Vérifiable (`RealNVP` + `Iv`/`Arb` + `LeanFlow` + `GWAYA`)

1. **Étape 1 (S13–S16) — Durcissement de `SocrateAI-Numerica/phase3/c1_checker` :**
   - Corriger les 2/4 mutants survivants documentés dans l'audit interne de `SocrateAI-Numerica` (recalcul obligatoire de la constante logarithmique unilatérale $\nu$ et de la majoration de queue du défaut dans le vérificateur, sans jamais faire confiance au $\nu$ déclaré par le producteur) $\to$ exiger **4/4 mutants tués**.
2. **Étape 2 (S18–S20) — Voie principale RealNVP à Jacobien Triangulaire Exact (`experiments/wp4b_certified_realnvp_ising/`) :**
   - Sur petites instances Ising frustrées $n \in \{12, 16, 20, 24\}$ (relaxation continue à température $T > 0$), entraîner un flux normalisant RealNVP à $L = 4$ couches de couplage affine à poids rationnels dyadiques (`f64` quantifiés exactement en $k \cdot 2^{-24}$).
   - **Pourquoi RealNVP évite l'explosion d'intervalles :** $\log|\det J(z)| = \sum_{\ell=1}^L \mathbf{1}^\top s_\ell(z_{A_\ell})$ est une **évaluation algébrique directe en profondeur finie** (aucune EDO raide à intégrer sur $10^6$ pas !). Chaque échantillon $x = f_\theta(z)$ et sa densité $\ln q_\theta(x)$ sont encadrés rigoureusement en arithmétique d'intervalles par `frustopt::interval::Iv` (`B-WP4-01`) et contre-vérifiés en boules `Arb` 256 bits (`B-WP4-02`), produisant une borne supérieure `[Tier B]` sur l'énergie libre variationnelle empirique + borne de concentration de Hoeffding exacte sur un domaine tronqué $[-R, R]^n$.
   - *(Voie secondaire ODE 2D : conserver le couplage Probability Flow ODE 2D $\to$ `c1_checker` sur l'anneau XY 2D de WP1a comme démonstrateur continu.)*
3. **Étape 3 (S20–S21) — Borne Inférieure Duale `[Tier A]` & Porte Fail-Closed `GWAYA` :**
   - Décomposer le graphe d'Ising frustré $G = (V, E, J)$ en une somme pondérée positive de triangles/cycles frustrés et d'arêtes résiduelles (extension directe de `A2TriangleBracket.lean` `B-WP1-02` et de la dualité faible LP `WassersteinCertificate.lean` `B-WP1-03`).
   - Émettre le témoin rationnel JSON et l'envoyer à `leanflow_mcp.lean.certify` (`B-WP4-03`) + `GWAYA` (`gwaya/ast_audit.py` + `gwaya/lean_gate.py` `B-WP4-04`), vérifiant dans le noyau Lean 4 que $E_{\text{dual}} \le E(x) \le E(x^*)$ pour tout $x \in \{-1, +1\}^n$.
   - **Test adversarial obligatoire :** soumettre **10 témoins corrompus** (borne duale gonflée de $+10^{-6}$, poids de plaquette négatif, somme de décomposition ne recollant pas à $J_{ij}$, `sorry` injecté, axiome forgé, intervalle `Iv` inversé) $\to$ **10/10 doivent retourner `UNVERIFIED` ($E = 10^6$)**.

---

## 7. Récapitulatif des Commandes de Validation par Lot

| Lot | Commande Producteur (avant ouverture PR) | Commande Vérificateur Indépendant (`agy`, clone neuf) |
|---|---|---|
| **WP0** | `python3 -m unittest scripts/test_gate_exploratory.py -v` puis `python3 scripts/gate_exploratory.py --strict` | Rejeu identique + vérification `git status --short` vide |
| **WP1a** | `lake build FrustratedCycles` (dans `FrustratedOptimality/lean`) | `bash tools/gate_dualscale.sh FrustratedCycles ...` + compilation des 6 mutants M1–M6 (6/6 échecs attendus) |
| **WP1b** | `lake build HodgeFrustration` (dans `LeanMaster`) | `bash tools/gate_dualscale.sh HodgeFrustration ...` + compilation des 5 mutants M7–M11 (5/5 échecs attendus) |
| **WP2** | `python3 scripts/qlora_vram_estimate.py` + run 4 bras appariés sous NVML+RAPL | `python3 scripts/gpu_receipt_check.py` + contrôle A/A NVML $\le 3\,\%$ + recalcul Wilcoxon / bootstrap depuis les logs bruts |
| **WP3** | `cargo test --workspace` (dans `rusty-SUNDIALS`) + run 40 paires Yukawa | Contre-vérification `mpmath` 50 chiffres sur 2 configurations tirées au sort + contrôle `ctl_neg_square_saddle` + McNemar exact |
| **WP4a** | `pytest experiments/wp4a_hodge_pignn/test_z2_gauge_invariance.py` + benchmark 50 instances | Rejeu du test d'invariance de jauge sur graine fraîche + audit équité temps/paramètres face à PI-GNN, Greedy et SA/PT |
| **WP4b** | `cargo test` (`c1_checker` 4/4 mutants tués) + pipeline `RealNVP -> Iv/Arb -> LeanFlow -> GWAYA` | Injection à l'aveugle des 10 témoins corrompus (10/10 rejets requis) + `#print axioms` restreint à `{propext, Classical.choice, Quot.sound}` |
| **WP5 / WP5b** | `pytest -p no:cacheprovider -v experiments/wp5_public_use_cases/ experiments/wp5b_thomson_curved_jamming/` | Vérification `Optdigits` (`Delta-LoRA` `LL-19`), `BCQS/G14`, `Thomson` $S^2$ ($\sum (6-z_i)=12$) |
| **WP6 & WP8** | `pytest -p no:cacheprovider -v experiments/wp6_frontier_physics/ experiments/wp8_deborah_c1_flow/` | Contrôle du verdict négatif `H2-B` (`LL-08`), sauts $W_2$ de Schmiedl–Seifert & `36/36` ODE `OutwardIv` |
| **WP7 / WP9 / WP11** | `pytest -p no:cacheprovider -v experiments/wp7_lasserre_reflective_sos/ experiments/wp9_hypermetric_l3_sos/ experiments/wp11_heptagonal_l4_sos/` | Escalier SOS réflectif `Lean 4.26.0` (`0` `Classical.choice`, degrés 4, 5, 7 jusqu'à $N=40$) & barrière $K_9$ (`LL-16`) |
| **WP10 / WP13 / WP14** | `pytest -p no:cacheprovider -v experiments/wp10_diloco_jamming_capstone/ experiments/wp13_parrinello_rahman_swarm/ experiments/wp14_gauss_bonnet_eisenstein/` | `Re-Basin` $K=8$ équivariant $S_8$, réfutation `LL-18` ($N=35$) & noyau `Lean 4.26.0` Gauss–Bonnet/HNF (`14/14` mutants) |
| **WP12 & WP15** | `pytest -p no:cacheprovider -v experiments/wp12_gpu_hodge_scale/ experiments/wp15_ihara_tap_highgirth/` | `SparseHodgePIGNN` + Ihara–Bass/TAP ($N \le 512$, `g=8` vs `SA`, `LL-17`) & porte GPU `require_external_attestation` |
| **WP16 (`Porte G4`)** | `pytest -p no:cacheprovider -v experiments/wp16_g4_triplet_capstone/` | Ablation `4` bras `72` évals, couronne $\mathbb{Z}_2^N \wr S_N$ (`LL-21`), `24/24` triplets liés à l'instance & `12/12` attaques rejetées |
| **Clôture `Porte G4`** | `python3 -m unittest scripts/test_gate_g4_closure.py -v && python3 scripts/gate_g4_closure.py --strict` | `external-brief-gate` (« 10 premières minutes »), intégrité des verdicts négatifs, `CITATION.cff` & `zenodo_metadata.json` |

