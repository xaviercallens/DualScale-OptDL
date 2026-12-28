# Spécification de Projet — DualScale-OptDL (v1.2 — Audit Complet 14/14 Dépôts)

## Apprentissage Profond, Principe de Moindre Énergie et Descente Double-Échelle vers l'Optimisation Frustrée

| Paramètre de cadrage | Définition opérationnelle et gouvernance |
|---|---|
| **Direction scientifique (T0)** | Xavier Callens — SocrateAI Lab (Association Loi 1901) |
| **Version & Date** | **v1.2** (audit complet des 10 dépôts publics + 4 dépôts privés, Zenodo, Drive et Tier L) — 28 décembre 2026 |
| **Statut épistémique global** | Spécification de projet et architecture pré-enregistrable **[Tier C]**, ancrée sur des modules formels existants **[Tier A / Tier A-cond]** et numériques/certifiés **[Tier B / Tier C / Tier X]**. Aucune affirmation nouvelle n'est promue dans ce document. |
| **Gouvernance** | Protocole **Elenchus v2.0** (`X < C < L < B < A`), séparation stricte **Producteur ≠ Vérificateur**, verrouillage `tools/statement_lock.py`, **WIP ≤ 2** chantiers actifs simultanés, **zéro nouveau dépôt GitHub**, plafond matériel local **≤ 8 Go VRAM** (RTX 2070 + laptops Linux 32 Go RAM ; Cloud Run `min_replicas=0`), quarantaine respectée (§5). |
| **Devise fondatrice** | « Ingénierie de la vérifiabilité scientifique assistée par IA : le générateur explore, l'expérience mesure, le noyau formel (Lean 4) décide. » |
| **Documents associés** | Audit complet : [`SOURCE_AUDIT_DualScale_OptDL.md`](./SOURCE_AUDIT.md) · Feuille de route : [`ROADMAP_DualScale_OptDL.md`](./ROADMAP.md) · Prereg WP1 : [`prereg/DSDL-WP1-01.json`](../prereg/DSDL-WP1-01.json) |

---

## 1. Thèse Directrice et Renversement de Perspective

Plutôt que d'aborder l'optimisation frustrée uniquement par la théorie asymptotique des verres de spins ou le calcul quantique dédié, **DualScale-OptDL** prend les **algorithmes de Deep Learning** comme laboratoire opérationnel central et déroule une chaîne continue en quatre maillons testables :

1. **Point d'entrée — Algorithmes de Deep Learning :** Comprendre, instrumenter et stabiliser la façon dont SGD, Adam, DiLoCo-QLoRA, les GNN et les modèles de diffusion naviguent dans des paysages non convexes de très haute dimension sans rester piégés dans des bassins vitreux.
2. **Principe moteur — Moindre effort et énergie libre comme algorithme physique :** Formuler l'apprentissage et la dynamique physique sous un même principe variationnel — minimisation de l'énergie libre ($F = \mathbb{E}[E] - T S$), sélection bayésienne des bassins plats via le rasoir d'Occam de MacKay (approximation de Laplace / Gauss-Newton), et sobriété mesurée par télémétrie matérielle réelle (**Joules NVML + RAPL par unité de baisse de perte**, en tenant compte du constat mesuré d'`OptimalEnergyAI` selon lequel l'énergie GPU power-capped suit le temps mur et le batching).
3. **Mécanisme régulateur — Hypothèse de Double Échelle (« bol en U ») :** Exploiter la dualité d'échelle UV/IR (certifiée algébriquement en Tier A par `dualScale_ge`) via deux opérateurs d'homotopie explicites : **homotopie spectrale SVD $\sigma(t)$** sur adaptateurs LoRA (WP2) et **homotopie spatiale d'Ewald / $\kappa(t)$** sur potentiels de paires (WP3).
4. **Descente vers l'optimisation frustrée :** Transférer cet outillage vers les instances combinatoires et continues frustrées (Ising, QUBO, Max-Cut, empilements jammed Yukawa/Riesz) via la décomposition de Hodge discrète invariante de jauge $\mathbb{Z}_2$ (`Hodge-PI-GNN`) et la certification d'écart à l'optimalité couplant **`SocrateAI-Numerica` (Veridials `c1_checker` + noyau Lean `I7`)**, **`SocrateAI-Scientific-Agora-LeanFlow` (`leanflow_mcp.lean.certify`)** et **`GWAYA-GwenLayaOpenModel` (`ast_audit.py` + `lean_gate.py`)**.

---

## 2. Socle Existant Vérifié (Public + Privé) vs Travaux à Construire

### 2.1 Briques existantes vérifiées sur les 14 dépôts audités (28 déc. 2026)

| Brique existante | Dépôt exact & Référence Zenodo vérifiée | Statut réel vérifié | Rôle dans DualScale-OptDL |
|---|---|---|---|
| **Plancher auto-dual & Bol en U** (`dualScale_ge` : $\operatorname{tr} G + \operatorname{tr} G^{-1} \ge 2d$, `dualScale_eq_iff`, `circle_effective_scale_ge_two`) | `SocrateAI-Scientific-Agora-LeanMaster` (`DualScaleStream2/DualScale/TraceBound.lean`, `e5d0f8a`) · `10.5281/zenodo.22841095` | **Tier A** (Lean `v4.34.0-rc2`, 0 `sorry`, `{propext, Classical.choice, Quot.sound}`, 886 thms) | Fondation algébrique double-échelle *(remplace `Reff_ge_sqrt` de `Mensura` qui déclare `opaque`/`axiom`)*. |
| **Corollaires $A_2$ & Potentiels de Riesz** (`Riesz.lean`, `RieszFinite.lean`, `AnyDensity.lean`) | `triangular-universal-optimality-lean` (`lean/Triangular/`, `53d8f0f`) · `10.5281/zenodo.23285631`, `23293429` · Manuel `23295142` | **Tier A-cond** (Lean `v4.34.1`, conditionnel à `OAI.AtomicTriangular.universal_energy_minimum` de `openai/math@adc7f124`, non relu ; Yukawa **Tier C**) | Référence énergétique conditionnelle $e_{\text{tri}}$ pour WP3 (avec garde-fou harmonique `10.5281/zenodo.23721616`). |
| **Harnais Frustration & Arithmétique Lean/Arb** (`LeechM1–M5`, 51 zéros M3′, `repro/lean_certify.sh`) | `SocrateAI-Scientific-FrustratedOptimality` (`v3.17.0`, `2959e0e`) · `10.5281/zenodo.25485659` (concept `25205382`) + `FrustratedMatter` (`25293463`) | **Tier A** (`leanchecker`) / **Tier B** (Arb) | Dépôt hôte WP1a, protocole mutants/rejeu et pont physique matière frustrée WP3. |
| **Vérificateur d'Encadrements ODE Rust/Arb & Noyau Lean I7** (`phase3/c1_checker`, `phase4/second_system`, `phase5/i7_verified_kernel`) | `SocrateAI-Numerica` *(privé — nom public **Veridials**, `c8175d3`)* · `10.5281/zenodo.24216837`, `24534472`, `24539567` *(brouillons non publiés `24929802`, `24929879`)* | **Tier B / C** (2,84M pas Robertson + 781 729 pas MM ACCEPTED à 1,96 ms/pas, 35 tests ; 44 thms Lean `robertson_multistep` + `I7.stepRun` en Tier C faute de relecteur humain ; 2/4 mutants à renforcer) | Socle réel de certification d'encadrements ODE pour WP4b (remplace la supposition qu'aucun code d'encadrement n'existait). |
| **Générateur Fail-Closed de Certificats de Données Lean 4** (`leanflow_mcp.lean.certify`) | `SocrateAI-Scientific-Agora-LeanFlow` *(privé, `a9afbe1`)* · MHD continu : `10.5281/zenodo.22161523` · Brevet CFD INPI `BRV000273298` (`DualScale-Solver-Enterprise/brevet/`) | **Tier A (portée arithmétique)** / **Fail-closed** (double oracle Lean + `Fraction`, ~1,7 s/certificat, CI bloquante `axiom-rule.yml`) | Pont prêt à l'emploi `interval claim → Lean 4` pour WP4b *(distinct du brevet CFD Navier-Stokes `no_std`)*. |
| **Solveur Rust CVODE, Ketcheson RRK & Banc `YUK-TRI-1` (288 particules)** | `rusty-SUNDIALS` (Cargo `v6.4.0`, release `v11.7.1`, `afb986f`) · `10.5281/zenodo.24216837` & `24539567` | **Tier B / X** (344 tests Rust ; `YUK-TRI-1` : 15/20 défectueux, 20/20 non parfaits, 0/20 cols sur `hf_oc20/quench`). **Non Tier A en Lean** (17 `sorry`, 33 `axiom`). | Moteur Rust, Ketcheson RRK (`arkode/rrk.rs`) et banc Yukawa 288 particules pour WP3. |
| **Harnais NVML Calibré, Décodeurs $A_2$/$E_8$ & Preuves Lean Attention/VQ** (`oai_ml.core`, `poc_energy_*`, `lean/OptimalEnergyAI/`) | `OptimalEnergyAI` *(privé, `6de8415`)* + `HiveMind` (`lattice_quantizer.py`, `81a57d3`) · `10.5281/zenodo.24682681` (HiveMind v4.5.1), `25570822` (Ledger v3.9.0) | **Tier A** (`attn_eq_gaussian_kernel`, `gain_bounds`, `gauss_admissible`) / **Tier X** (NVML Williams A/A 0,36 %, MDE 0,29 % ; $E_8$ 0 écart / $3\times 10^6$ ; note honnête : codec seul 1,497× Joules/pass ; chaîne BOINC mixte dégradée le 2026-11-05) | Harnais de mesure physique NVML + quantificateur $E_8$ + banc DiLoCo-QLoRA ≤ 8 Go VRAM pour WP2. |
| **Porte Fail-Closed AST + Lean 4** (`gwaya/ast_audit.py`, `gwaya/lean_gate.py`) | `GWAYA-GwenLayaOpenModel` (`4cbaa98`) · `10.5281/zenodo.25570824` (v3.2.0), `23123923` (v3.1.1) | **Tier B / X** (MBPP $n=257$ : +7,78 pt, $p < 0{,}001$, porte +8,0 pt rapportée `FAIL`) | Porte fail-closed de rejet de certificats corrompus ($E = 10^6$) pour WP4b. |

### 2.2 Brouillons Drive et briques restant à construire (WP1–WP4)

| Brique à construire | État réel au 28 déc. 2026 | Lot cible |
|---|---|---|
| `FrustratedCycle.lean`, `FrustratedCycleReal.lean`, `BornCHSH.lean` (Parties 1–5) + `SeriesResistanceNecessity.lean` | Brouillons sur Google Drive (`1eLQb18...`) — **absents de GitHub** (`FrustratedCycle.lean` compilé localement Lean 4.26.0 ; les autres **Tier C non compilés Mathlib**) | **WP1a** |
| `HodgeFrustration/Statements.lean` + preuve `hodge_decomposition_exists_unique` | Brouillon sur Google Drive (`1SFqbPS...`) — **absent de GitHub [Tier C]** | **WP1b** |
| Homotopie spectrale SVD $\sigma(t)$ sur QLoRA, estimateur **GGN-SLQ (MacKay)**, extension **RAPL CPU** du harnais NVML, allocation locale **Shapley $\eta_i = \phi_i / E_i$** | Spécifiés dans mémos Drive — **0 match de code** dans `HiveMind` et `OptimalEnergyAI` | **WP2** |
| Homotopie spatiale d'Ewald / $\kappa(t)$ sur `qf-yukawa-crystal`, **sommation compensée** (Neumaier/double-double), **sonde Hessienne matrix-free Lanczos + Occam** | Spécifiés dans mémos Drive — **0 match de code** dans `rusty-SUNDIALS` et `SocrateAI-Numerica` | **WP3** |
| **`Hodge-PI-GNN` ($\mathbb{Z}_2$)** en PyTorch + **Boltzmann Generator certifié** relié à `c1_checker` / `leanflow_mcp.lean.certify` / `GWAYA` + **producteur natif `sundials-enclose`** (ou couplage affine algébrique) | Spécifiés en **[Tier C]** ; le vérificateur `c1_checker` existe déjà pour EDO quadratiques 2D, pas encore pour flots neuronaux | **WP4a / WP4b** |

---

## 3. Architecture Scientifique en 4 Couches (Précisions Mathématiques & Empiriques)

### Couche 1 — Algorithmes de Deep Learning : Dynamique et Paysage de Perte [Tier L + X]
- **Paysages non convexes :** Kac–Rice sur verres $p$-spin sphériques (Auffinger, Ben Arous & Černý, 2013) ; analogie heuristique ReLU/$p$-spin de Choromanska et al. (2015, *nuancée par Kawaguchi 2016* — analogie [Tier L/C], non équivalence exacte).
- **Jamming, double descente & connectivité :** Spigler et al. (2019), Belkin et al. (2019), Garipov/Draxler (2018), biais entropique SGD vers minima plats (Chaudhari et al., 2017).
- **Ancre empirique honnête :** dans `HiveMind` (DiLoCo, Douillard 2023 ; QLoRA, Dettmers 2023), la chaîne BOINC mixte a dégradé la perte de validation le 2026-11-05, et dans `OptimalEnergyAI` (`poc1b_jepa_codec`), un terme JEPA a rendu le KV-cache plus difficile à quantifier. WP2 s'attaque à un vrai verrou mesuré, non à un problème synthétique.

### Couche 2 — Moindre Effort et Énergie Libre comme Algorithme Physique [Tier L + C + X]
- **Fondement [Tier L] :** Moindre action, MaxEnt (Jaynes, 1957), borne de Landauer ($k_B T \ln 2$, 1961), flot de gradient $W_2$ de l'énergie libre (Jordan–Kinderlehrer–Otto, 1998), **MacKay (2003, Ch. 27–28, 30–33)** (facteur d'Occam $\det(A)^{-1/2}$), Friston (2010).
- **Formulation bien posée sous ≤ 8 Go VRAM :** Remplacer $\log\det(\nabla^2 \mathcal{L} + \epsilon I)$ (indéfini aux cols, $O(N^3)$) par la matrice de **Gauss-Newton généralisée / Fisher empirique** $G_{\text{GGN}}(\theta) \succeq 0$ sur le sous-espace LoRA, estimée sans matérialisation par **Stochastic Lanczos Quadrature (SLQ)** :
  $$\mathcal{F}_{\text{eff}}(\theta) = \mathcal{L}(\theta) + \frac{\lambda}{2}\,\log\det\!\big(G_{\text{GGN}}(\theta) + \epsilon I\big), \qquad \eta_{\text{phys}} = \frac{\Delta\mathcal{L}_{\text{val}}}{E_{\text{NVML+RAPL}}\,(\text{J})}, \qquad \eta_i = \frac{\phi_i}{E_i}$$
- **Leçon empirique d'`OptimalEnergyAI` (`poc_energy_kernels`) :** sur carte GPU plafonnée en puissance (*power-capped*), la puissance reste quasi constante (`0,998×`), donc les Joules suivent le temps mur — tout surcoût de calcul de l'homotopie ou de SLQ doit être mesuré en **Joules réels totaux (GPU NVML + CPU RAPL)** sous protocole de Williams avec contrôle A/A $\le 3\,\%$.

### Couche 3 — Hypothèse de Double Échelle comme Régulateur Algorithmique [Tier A algébrique + Tier C physique]
- **Fondement algébrique [Tier A] :** `dualScale_ge` ($\operatorname{tr} G + \operatorname{tr} G^{-1} \ge 2d$, égalité ssi $G = I$ par `dualScale_eq_iff`) et `circle_effective_scale_ge_two` ($R + 1/R \ge 2$) dans `DualScaleStream2/DualScale/TraceBound.lean` (appuyés sur Buscher / géométrie de Born : Freidel–Leigh–Minic 2014–2021 ; renormalisation : Wilson 1971 ; Poisson/Ewald 1921). Complément formel identifié dans `LeanFlow/docs/RAPPORT_CLAUDE_CODE_2026-12.md` : règle « qu'est-ce qui se condense ? » (`forced_transition_at_geometric_mean`).
- **Optimalité universelle [Tier L + Tier A-cond] :** CKMRV (2022) prouve $E_8$ (8D) et $\Lambda_{24}$ (24D). En 2D ($A_2$) : Montgomery (1988) parmi les réseaux ; prépublication IA non relue `openai/math` (sept. 2026) et corollaires `Tier A-cond` (`triangular-universal-optimality-lean`).
- **Séparation de deux homotopies distinctes :**
  1. **Homotopie spectrale SVD (WP2) :** filtrage passe-bas des valeurs singulières de chaque adaptateur QLoRA $\Delta W = B A = \sum_k s_k u_k v_k^\top$ selon $\sigma(t)$ décroissant avant fusion DiLoCo et quantification $E_8$ (`lattice_quantizer.py`, Conway & Sloane 1982).
  2. **Homotopie spatiale d'Ewald / $\kappa(t)$ (WP3) :** rampe d'écrantage $\kappa(t)$ sur les 288 particules de Yukawa pour lisser les barrières entre minima locaux vitreux avant trempe finale CVODE.

### Couche 4 — Descente vers l'Optimisation Frustrée [Tier A + B + X]
1. **`Hodge-PI-GNN` invariant de jauge $\mathbb{Z}_2$ (WP4a) :** Couche de projection de Hodge discrète ($C^1(K) = \operatorname{Im}(\operatorname{grad}) \oplus \operatorname{Im}(\operatorname{curl}^*) \oplus \mathcal{H}^1(K)$, Lim 2020 ; Schaub 2020 ; Abramsky–Brandenburger 2011 ; CSW 2014 ; certifiée en WP1b) placée en amont d'un PI-GNN (Schuetz et al., 2022), évaluée face aux baselines obligatoires **PI-GNN + Greedy + Recuit Simulé / Parallel Tempering** (Angelini & Ricci-Tersenghi, 2023).
2. **Boltzmann Generator certifié & Boucle duale fail-closed (WP4b) :** Échantillonnage génératif (Noé 2019 ; Hibat-Allah 2021 ; Sun & Yang 2023) couplé aux briques réelles **`SocrateAI-Numerica` (`phase3/c1_checker` Rust/Arb 256-bit + `phase5/i7_verified_kernel`)**, **`SocrateAI-Scientific-Agora-LeanFlow` (`leanflow_mcp.lean.certify`)** et **`GWAYA-GwenLayaOpenModel` (`ast_audit.py` + `lean_gate.py`)** pour produire un triplet certifié `(candidat, borne sup F [Tier B], borne inf duale [Tier A])`.

---

## 4. Spécification des 4 Lots de Travail (WP1–WP4)

| Lot | Contenu technique précis | Dépôts cibles existants (0 nouveau dépôt) | Contrôle négatif obligatoire | Kill Criterion |
|---|---|---|---|---|
| **WP1 — Noyaux Formels Cycles & Hodge** *(Mois 1 — WIP = 2)* | **WP1a :** Committer & compiler `FrustratedCycle.lean`, `FrustratedCycleReal.lean`, `BornCHSH.lean` (1–5) + `SeriesResistanceNecessity.lean`.\ **WP1b :** Committer & compiler `HodgeFrustration/Statements.lean` + prouver `hodge_decomposition_exists_unique`. Audit `{propext, Classical.choice, Quot.sound}` + `leanchecker`. | `SocrateAI-Scientific-FrustratedOptimality` (`lean/FrustratedCycles/`) + `SocrateAI-Scientific-Agora-LeanMaster` (`HodgeFrustration/`) | Cycle $\Phi = 0$, arbre `treeP3` ($\mathcal{H}^1 = \{0\}$), **11/11 mutants** (6 WP1a + 5 WP1b). | Tout `sorryAx`, `native_decide`, `opaque`/`axiom` utilisateur, ou mutant survivant bloque Tier A. |
| **WP2 — Optimiseur DL Moindre Énergie & Double Échelle** *(Mois 2–3)* | Homotopie SVD $\sigma(t)$ QLoRA + quantification $E_8$ (`lattice_quantizer.py`) + estimateur **GGN-SLQ (MacKay)** + **portage du harnais NVML Williams d'`OptimalEnergyAI` + extension RAPL CPU** + Shapley local $\eta_i = \phi_i / E_i$. | `HiveMind` + `OptimalEnergyAI` | DiLoCo-QLoRA standard (`Arm-0`, $\sigma = 0$, sans GGN-SLQ) + ablations `E8 seul` / `SVD seul`, ≥ 5 graines appariées à **budget Joules total égal** + contrôle A/A NVML ≤ 3 %. | Pas d'amélioration significative de la perte de val. (IC 95 %) ni d'aplatissement GGN-SLQ à Joules égaux, ou échec contrôle A/A NVML. |
| **WP3 — Banc Jamming Yukawa, Homotopie d'Ewald & Sonde Hessienne Rust** *(Mois 2–3)* | Étendre `qf-yukawa-crystal` (`YUK-TRI-1`, 288 particules) : homotopie $\kappa(t)$ / Ewald (pour sortir des **15/20 défectueux / 20/20 non parfaits** qui sont des minima locaux positifs) + sommation compensée Neumaier/double-double + sonde Hessienne Lanczos/Occam (rejet de cols sur `ctl_neg_square_saddle`). Ancrage `Tier A-cond` ($A_2$). | `rusty-SUNDIALS` + `triangular-universal-optimality-lean` | `YUK-TRI-1` trempe directe ($\kappa$ fixe) sur **40 paires appariées** (`20 hf_oc20 + 20 uniform`, puissance ≥ 80 %) à `rhs_evals` égal + `ctl_neg_square_saddle` + boîte $N=289$. | McNemar $p \ge 0{,}05$ sur taux de défauts/piégeage à budget `rhs_evals` égal, ou col non détecté sur `ctl_neg_square_saddle`. |
| **WP4 — Hodge-PI-GNN ($\mathbb{Z}_2$) & Certification Génératif** *(Mois 3–5)* | **WP4a :** `Hodge-PI-GNN` invariant $\mathbb{Z}_2$ en PyTorch (≤ 8 Go VRAM) sur Max-Cut $d$-régulier & EA 2D/3D.\ **WP4b :** Boltzmann Generator (Ising $n \in \{12..24\}$) couplé à **`SocrateAI-Numerica/phase3/c1_checker`** (ou flux affine algébrique certifié par intervalles Arb) + **`SocrateAI-Scientific-Agora-LeanFlow` (`leanflow_mcp.lean.certify`)** + **`GWAYA`** (`ast_audit.py` + `lean_gate.py`). | `SocrateAI-Scientific-FrustratedOptimality` (ou `DualScale-Solver`) + `SocrateAI-Numerica` + `SocrateAI-Scientific-Agora-LeanFlow` + `GWAYA-GwenLayaOpenModel` | **WP4a :** PI-GNN standard + **Greedy + Recuit Simulé / PT** à budget égal + test invariance jauge ($< 10^{-6}$).\ **WP4b :** **10/10 certificats duaux corrompus rejetés** + mutants de barrière `c1_checker` corrigés. | Échec invariance jauge, Hodge-PI-GNN inférieur au PI-GNN standard, divergence d'intervalles empêchant de borner $F$, ou acceptation d'un certificat corrompu. |

---

## 5. Limites Explicites, Quarantaine & Garde-fous Elenchus (« Ce que ce projet n'établit pas »)

1. **Pas de « Théorie du Tout » ontologique :** Le moindre effort, l'énergie libre et la double échelle forment un **cadre heuristique [Tier C]** générateur d'architectures falsifiables — jamais une preuve ontologique.
2. **Pas de contournement de $\mathrm{P}$ vs $\mathrm{NP}$ :** Les solveurs neuronaux restent soumis aux obstructions asymptotiques (Overlap Gap Property, Gamarnik 2021) sur les pires instances NP-difficiles.
3. **Conditionnalité de $A_2$ (`Tier A-cond`) :** Aucune clôture inconditionnelle de la conjecture de Cohn–Kumar en 2D ; garde-fou quantique harmonique `10.5281/zenodo.23721616`.
4. **Étanchéité des paliers (`X < C < L < B < A`) & Quarantaine :** Un théorème Lean [Tier A] ne prouve jamais un gain empirique DL [Tier X]. Les éléments placés en **quarantaine officielle** (`LeanFlow/docs/RAPPORT_CLAUDE_CODE_2026-12.md` §0 : $\alpha' = \ell_P c / H_0$, énergie noire holographique $L = c/H$, identification fluide $\leftrightarrow$ K3, $M_{24}$ sélecteur, verrou 27720, « première formalisation ») sont strictement exclus de DualScale-OptDL.
5. **Publication obligatoire des résultats négatifs :** Toute inversion ou échec de porte (à l'exemple de `GWAYA` +7,78 vs +8,0, `OptimalEnergyAI` H23.1 `1,497×` Joules/pass, `HiveMind` BOINC 2026-11-05, ou `SocrateAI-Numerica` MM arrêté à $t=7{,}92$) figure en tête de tableau sans ajustement post-hoc.
