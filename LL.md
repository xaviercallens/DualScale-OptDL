# Leçons Apprises (`LL.md`) — DualScale-OptDL

Ce registre consigne immédiatement toute erreur factuelle, faille méthodologique, divergence de référence ou résultat négatif rencontré dès la phase de spécification.

---

## `LL-01` (2026-12-28) — Vérifier systématiquement les DOI Zenodo par appel API direct avant citation

- **Constat :** Deux des six DOI Zenodo cités dans le brouillon initial de spécification pointaient vers de mauvais enregistrements :
  1. `10.5281/zenodo.20068724` (attribué à `rusty-SUNDIALS v2.0`) appartient en réalité à **Junhwan Kwon & Yong-il Shin (mai 2026)** (*Dynamic similarity of vortex shedding in a superfluid...*, jeu de données tiers utilisé comme cas de reproduction en `v11.6.0`).
  2. `10.5281/zenodo.23095224` (attribué à `GWAYA`) correspond à *Laya-LoRA Coding Companion v3*, tandis que `GWAYA` est archivé sous `10.5281/zenodo.25570824` (v3.2.0) et `10.5281/zenodo.23123923` (v3.1.1).
- **Règle adoptée :** Interroger systématiquement `https://zenodo.org/api/records/<id>` (créateurs, titre, version, fichiers) avant d'inscrire un DOI dans une spécification ou un README, et ne jamais citer un brouillon Zenodo réservé non publié comme s'il était résoluble.

## `LL-02` (2026-12-28) — Distinguer `Tier A` inconditionnel, `Tier A-cond` et axiomes utilisateurs cachés

- **Constat :**
  1. Les corollaires 2D de `triangular-universal-optimality-lean` (`lean/Triangular/`) compilent sans `sorry`, mais dépendent du théorème amont généré par IA et non relu par des pairs `OAI.AtomicTriangular.universal_energy_minimum` (`openai/math@adc7f124`), alors que Cohn–Kumar–Miller–Radchenko–Viazovska (2022) ne couvre que $E_8$ (8D) et $\Lambda_{24}$ (24D).
  2. Le théorème `Reff_ge_sqrt` dans `SocrateAI-Scientific-Mensura/lean/CallensDualScale.lean` reposait sur `opaque alpha_prime` et `axiom alpha_prime_pos`, contrairement à `dualScale_ge` et `circle_effective_scale_ge_two` dans `DualScaleStream2/DualScale/TraceBound.lean` qui dépendent uniquement de `{propext, Classical.choice, Quot.sound}`.
- **Règle adoptée :** Étiqueter tout corollaire d'un résultat amont non relu en `Tier A-cond` en nommant explicitement l'import amont, et rejeter par porte automatique toute déclaration `opaque` ou `axiom` utilisateur.

## `LL-03` (2026-12-28) — Ne pas confondre piégeage dans des minima locaux vitreux et faux arrêts sur points selles (`YUK-TRI-1`)

- **Constat :** Sur le banc primaire `YUK-TRI-1` (`rusty-SUNDIALS/crates/qf-yukawa-crystal/results/summary.json`, `main_kappa2`, `hf_oc20/quench`), 15 trempes sur 20 finissent avec des défauts topologiques (0/20 atteignent le réseau parfait), mais **0 run sur 20 n'a de valeur propre négative du Hessien** (`hess_negative_runs = 0`, $\lambda_3 \ge 6{,}533 \times 10^{-5}$). Ce sont de vrais minima locaux définis positifs, tandis que les points selles (72 modes négatifs) apparaissent sur le contrôle symétrique `ctl_neg_square_saddle`.
- **Règle adoptée :** Séparer dans WP3 le rôle de l'homotopie spatiale $\kappa(t)$ (franchissement des barrières entre minima locaux vitreux) et celui de la sonde Hessienne Lanczos/Occam (échappement des cols symétriques et mesure de largeur de bassin).

## `LL-04` (2026-12-28) — Well-posedness de la pénalité d'Occam et réalité énergétique des GPU plafonnés en puissance

- **Constat :**
  1. Sur un paysage non convexe contenant des points selles, $\log\det(\nabla^2 \mathcal{L}(\theta) + \epsilon I)$ n'est pas défini dans $\mathbb{R}$ dès qu'une valeur propre descend sous $-\epsilon$.
  2. Le reçu `OptimalEnergyAI/results/poc_energy_kernels/results.tsv` (`H23.1 FAIL`) montre que sur une carte GPU *power-capped*, la puissance reste quasi constante (`0,998x`) et les Joules suivent le temps mur (`1,497x` fp16 pour le codec seul).
- **Règle adoptée :** Utiliser la matrice positive semi-définie de Gauss-Newton généralisée $G_{\text{GGN}}(\theta) \succeq 0$ (estimée par quadrature stochastique de Lanczos sur le sous-espace LoRA) dans la fonctionnelle d'énergie libre effective, et mesurer systématiquement la somme **Joules GPU (NVML Williams, contrôle A/A $\le 3\,\%$) + Joules CPU (RAPL)** à budget égalisé.

## `LL-05` (2026-12-28) — Vérifier les bornes analytiques asymptotiques avant de fixer un seuil pré-enregistré de quantification sur réseau (`DSDL-WP2-01`, `H3`)

- **Constat :** Dans `DSDL-WP2-01`, le seuil pré-enregistré `H3` exigeait `MSE(E8) / MSE(Z8) <= 0.85` à covolume unitaire égal. L'expérience a mesuré `0.855226` (amélioration stricte `< 1.0`, Kill Criterion non déclenché, mais `H3 = FAIL`), car le rapport exact des seconds moments normalisés de Conway & Sloane (*Sphere Packings, Lattices and Groups*, Table 2.1) vaut $G(E_8) / G(\mathbb{Z}^8) = (929/12960) / (1/12) = 929/1080 \approx 0.860185$. Par ailleurs, un pas `EF21` à échelle statique fixe tombe dans la cellule morte de Voronoï autour de zéro dès le tour 2 (`ratio = 1.0`), alors qu'une mise à l'échelle dynamique par RMS de bloc (isolée sous `exploratory_not_preregistered`) contracte l'erreur de `> 95 %` en 5 tours.
- **Règle adoptée :** Toujours confronter un seuil numérique pré-enregistré aux constantes asymptotiques analytiques connues avant gel du tag `prereg/*`, conserver le verdict négatif `H3 = FAIL` intact sans retouche a posteriori, et séparer explicitement toute variante corrective dynamique hors contrat initial.

## `LL-06` (2026-12-28) — Séparer défauts topologiques locaux de coordinence et secteurs globaux d'enroulement sur le tore périodique (`DSDL-WP3-01`, `H4`)

- **Constat :** Sur le benchmark Yukawa 2D périodique à 36 particules (`900` unités d'évaluation égalisées), l'homotopie déterministe d'Ewald couplée à la sonde de Lanczos (`Arm-D`) élimine **100 % des défauts locaux de coordinence non hexagonale** (`mean_defect_particles : 1.58 -> 0.58 -> 0.00` sur les 24 seeds) et réduit le piégeage combiné de `20/24` (`0.8333`) à `15/24` (`0.6250`, soit `-0.2083`, manquant le seuil pré-enregistré `-0.2500`, `H4 = FAIL` conservé intact). Les `15/24` configurations résiduelles à `E = 17.993044` ont `0` défaut local ($z_i = 6$ partout), mais correspondent à un cristal hexagonal sans défaut verrouillé dans le secteur d'enroulement périodique orthogonal du tore ($\lambda_{\min,\text{proj}} > 0$), que seul le bruit thermique entropique (`Arm-B_ThermalAnneal`, `0/24` piégé, $E = E_{A_2}$) franchit.
- **Règle adoptée :** Distinguer dans les futurs pré-enregistrements cristallins le taux de défauts topologiques locaux ($z_i \ne 6$) et le secteur global d'enroulement périodique, et coupler l'homotopie spatiale $\kappa(t)$ à un terme thermique décroissant ($T(t) > 0$, Couche 2 $F = E - T S$) lorsqu'une réorientation globale du réseau par rapport à la boîte périodique est requise.

## `LL-07` (2026-12-28) — Tester unitairement la reconstruction spectrale complète $V \Lambda V^\top = A$ des solveurs propres internes (`jacobi_symmetric_eigen`)

- **Constat :** Lors de l'ajout de la suite de tests unitaires Rust (`rust/tests/unit_wp3_kernels.rs`, `test_jacobi_symmetric_eigen_spectral_reconstruction_and_orthonormality`), le solveur de Jacobi interne `jacobi_symmetric_eigen` (`rust/src/hessian_probe.rs`) plafonnait à `80` rotations élémentaires de Givens au lieu de `80` balayages complets. Pour $m = 12$ à $16$ ($66$ à $120$ paires hors-diagonale après remplissage), `80` pivots correspondent à environ un seul balayage et laissent un résidu hors-diagonale $\sim 10^{-3}$ au lieu de $< 10^{-15}$.
- **Règle adoptée :** Dimensionner le plafond de rotations de Jacobi en `max(12 * m * m, 80)` (avec sortie anticipée dès `max_off < 1e-15`) et exiger dans les tests unitaires à la fois l'orthonormalité $V^\top V = I_m$ et la reconstruction matricielle $\|V \Lambda V^\top - A\|_{\max} \le 10^{-12}$ sur matrices tridiagonales et denses jusqu'à $m = 16$.
