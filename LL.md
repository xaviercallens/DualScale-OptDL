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

## `LL-07` (2026-12-29) — Robustifier la sélection de pivot de Jacobi symétrique sur matrices dégénérées (`PR #9`)

- **Constat :** Sur des matrices de Gram présentant des valeurs propres exactement nulles ou fortement dégénérées, un balayage cyclique de Jacobi sans seuil de pivot hors-diagonal relatif peut accumuler des rotations numériquement superflues.
- **Règle adoptée :** Sélectionner à chaque étape le pivot hors-diagonal maximal $|A_{pq}|$ avec critère d'arrêt relatif $\max_{p<q} |A_{pq}| \le 10^{-14} \|A\|_F$ et vérifier systématiquement $Q^T Q = I$ ainsi que la reconstruction $Q \Lambda Q^T = A$.

## `LL-08` (2026-12-29) — Non-monotonicité du travail dissipatif sous rampe linéaire $\sigma(t)$ à temps fini (`DSDL-PHYS-FRONTIER-01`, `H2-B FAIL`)

- **Constat :** Dans `WP6` (`PR #15`), l'hypothèse `H2-B` postulait qu'une rampe linéaire $\sigma(t)$ réduirait de façon monotone le travail irréversible mesuré à budget fini $\tau$. L'expérience l'a réfutée (`H2-B = FAIL`, publiée et rétractée sans retouche) : une rampe continue sans sauts optimaux aux bords injecte un coût de transport proportionnel à $\Delta\sigma^2 / \tau$.
- **Règle adoptée :** Utiliser le protocole géodésique optimal en distance de Wasserstein $W_2$ de Schmiedl & Seifert (2007) avec sauts aux instants $t = 0^+$ et $t = \tau^-$ (`WP8`, `PR #24`), pour lequel $W_{\text{irr}}(\tau) = \Delta\sigma^2 / (\tau + 2)$ décroît strictement avec $\tau$.

## `LL-09` (2026-12-29) — Limite topologique de `Hodge-PI-GNN` sur verres de spins complets sans cohomologie (`SK_24`, `WP6 H4-B`)

- **Constat :** Sur le modèle complet de Sherrington–Kirkpatrick `SK_24` muni de son complexe triangulaire 2D complet, le premier groupe de cohomologie s'annule ($\dim \mathcal{H}^1 = 0$) et toute la frustration réside dans les $O(N^3)$ triangles locaux ; l'avantage topologique de `Hodge-PI-GNN` disparaît alors au profit des heuristiques locales de retournement de spins.
- **Règle adoptée :** Borner explicitement le domaine d'avantage de `Hodge-PI-GNN` aux graphes creux, toriques ou à cycles frustrés macroscopiques ($\mathcal{H}^1 \ne 0$ ou frustration de plaquettes structurée), et conserver `SK_N` comme contrôle limite obligatoire.

## `LL-10` (2026-12-29) — Écart d'intégralité de Shor niveau 1 sur cycles impairs frustrés (`WP4b` $\to$ `WP7`)

- **Constat :** Dans `WP4b` (`PR #18`), la relaxation SDP-SOS de Shor de degré 2 certifie $-4/3$ au lieu de $-1$ sur le triangle antiferromagnétique $K_3$, laissant un écart dual non nul sur tout graphe contenant des triangles frustrés.
- **Règle adoptée :** Injecter les inégalités métriques triangulaires de Lasserre niveau 2 (degré 4) vérifiées par réflexion polynomiale constructive dans `Lean 4.26.0` (`WP7`, `PR #23`, fusionnée sur `main` @ `68b082b`), ce qui referme l'écart à `0,0000` sur les graphes sans mineur $K_5$ frustré.

## `LL-11` (2026-12-29) — Barrière pentagonale de $K_5$ au niveau 2 de Lasserre (`WP7` $\to$ `WP9`)

- **Constat :** Les inégalités triangulaires de niveau 2 ne voient pas l'obstruction hypermétrique à 5 points $\sum_{1 \le i < j \le 5} s_i s_j \ge -1$ sur $K_5$ antiferromagnétique (où le niveau 2 plafonne à $-5/3$, écart `0,5049` dans `WP7`).
- **Règle adoptée :** Monter à l'identité SOS pentagonale de degré 5 (`WP9`, `PR #29`) vérifiée sous `[propext]` seul dans `Lean 4.26.0` jusqu'à $N = 32$, qui referme $K_5$ et ses recollements d'arêtes à `0,0000`.

## `LL-12` (2026-12-29) — Saturation adiabatique du nombre de Deborah à très grand horizon $\tau$ (`WP8`)

- **Constat :** Dans `WP8` (`PR #24`), lorsque le temps de protocole dépasse largement le temps de relaxation intrinsèque ($\mathrm{De} = \tau_{\text{relax}} / \tau \ll 1$), le gain marginal en travail dissipatif $O(1/\tau^2)$ devient inférieur au coût de pas d'intégration supplémentaires à budget de calcul total fixé.
- **Règle adoptée :** Choisir un horizon d'homotopie à nombre de Deborah intermédiaire ($\mathrm{De} \sim 0{,}2\text{--}0{,}5$) plutôt qu'un régime quasi-statique asymptotique.

## `LL-13` (2026-12-29) — Barrière heptagonale de $K_7$ au niveau 3 pentagonal (`WP9` $\to$ `WP11`)

- **Constat :** Les coupes pentagonales de degré 5 (`WP9`) laissent sur $K_7$ antiferromagnétique un écart dual exact (`0,506836`) gouverné par la matrice de Gram de niveau 3 $X_7$.
- **Règle adoptée :** Étendre le noyau réflectif `Lean 4.26.0` aux identités hypermétriques heptagonales de degré 7 avec fusion $O(K \log K)$ `mergeTree` currifiée en WHNF (`WP11`, `PR #35`, `62,71 s <= 75,0 s` jusqu'à $N = 40$), refermant $K_7$ à `0,0000`.

## `LL-14` (2026-12-29) — Barrière antipodale de symétrie de jauge lors de la moyenne naïve des facteurs LoRA (`DiLoCo`, `WP10`)

- **Constat :** Deux travailleurs `DiLoCo-LoRA` convergeant vers le même produit $B A$ dans des jauges orthogonales opposées ($B_2 \approx -B_1, A_2 \approx -A_1$) subissent une catastrophe de perte (`18,28x`) sous moyenne linéaire directe des facteurs $(B_1+B_2)/2, (A_1+A_2)/2$.
- **Règle adoptée :** Aligner systématiquement l'espace latent de rang $r$ par Procuste orthogonal / SVD `Re-Basin` en $O(r^3)$ avant fusion et quantification $E_8$-EF21 à RMS dynamique (`0,53x` dans `WP10`, `PR #30`).

## `LL-15` (2026-12-29) — Obstruction géométrique intrinsèque sur tore périodique cisaillé incommensurable (`WP10`)

- **Constat :** Autant le couplage Thermal-Ewald ($\kappa(t), T(t)$) élimine le piégeage orthogonal sur un tore périodique commensurable avec le réseau triangulaire $A_2$ (`0/60` piégé dans `WP10`, fermant `LL-06`), autant un tore fortement cisaillé et géométriquement incommensurable impose une frustration de bord irréductible (`20/20` au-dessus de l'énergie $A_2$ infinie).
- **Règle adoptée :** Séparer dans toute campagne de cristallisation périodique la frustration cinétique (résolue par recuit Thermal-Ewald) de l'incompatibilité métrique de la cellule périodique (qui requiert une relaxation variable de la boîte de Parrinello–Rahman).

## `LL-16` (2026-12-29) — Escalier hypermétrique impair infini : barrière de $K_9$ au niveau 4 (`WP11`)

- **Constat :** Conformément à la dualité hypermétrique de Laurent–Poljak sur les cliques impaires $K_{2k+1}$, le témoin PSD explicite $X_9 = \frac{9}{8} I_9 - \frac{1}{8} \tau \tau^T \succeq 0$ ($\tau \in \{\pm 1\}^9, \sum \tau_i = 1$) aveugle toutes les coupes de cardinal $\le 7$, laissant un écart exact `0,508789` sur $K_9$ dans `WP11` (`PR #35`).
- **Règle adoptée :** Ne jamais présenter un niveau borné $k$ de SOS hypermétrique comme universel sur graphes denses arbitraires ; borner l'exactitude aux graphes à largeur d'arbre en blocs / mineurs cliques impairs $\le 2k-1$ et utiliser le certificat comme borne inférieure rigoureuse ailleurs.

## `LL-17` (2026-12-29) — Obstruction d'Angelini & Ricci-Tersenghi sur graphes réguliers aléatoires à grande maille (`WP12`)

- **Constat :** Sur des graphes réguliers aléatoires de degré $d = 8$ à maille $\ge 6$ ($N = 256$, sans triangles ni 4-cycles, de sorte que le complexe 2D de plaquettes locales est vide), les GNN équivariants à profondeur bornée subissent une myopie locale face au recuit simulé séquentiel de Metropolis (`SA` dépasse `SparseHodgePIGNN` de `+36,225` unités de coupe dans `WP12`, `PR #36`), conformément à Angelini & Ricci-Tersenghi (*Nature Machine Intelligence*, 2023). Par ailleurs, dans les sandboxes dont `HOME` est nettoyé sans `~/.elan/bin/lean`, tout test de mutant `Classical.choice` (`M12`) doit inclure un scan statique hors commentaires en sus de `#print axioms`.
- **Règle adoptée :** Toujours étalonner `Hodge-PI-GNN` contre un recuit simulé séquentiel à champ incrémental exact sur graphes à grande maille sans plaquettes courtes, exiger `--require-gpu` fail-closed avant toute revendication matérielle GPU, et doubler les portes d'axiomes Lean d'un filtre syntaxique hors commentaires pour les environnements de vérification hors-ligne.

## `LL-18` (2026-12-29) — Déformation élastique cohérente vs disclinations topologiques pour $N = 35 = 5 \times 7$ non-loeschien sur $T^2$ (`DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01`, `H2 PARTIAL / REFUTED`)

- **Constat :** Dans `WP13` (`PR #40` $\to$ `PR #41`), l'hypothèse `H2` prédisait qu'en relaxant la métrique cellulaire par Parrinello–Rahman + $SL(2,\mathbb{Z})$ sous garde U-Bowl ($\mathcal{U}_{\text{DS}}(G) \le 6{,}5$), le premier loeschien chiral $N = 37 = 3^2 + 3\cdot 4 + 4^2$ cristalliserait sans défaut tandis que le composé non-loeschien $N = 35 = 5 \times 7$ ($a^2 + ab + b^2 \ne 35$) conserverait obligatoirement $\ge 2$ défauts topologiques de coordinence sur `20/20` essais. L'expérience a validé $N = 37$ (`20/20` sans défaut à énergie nulle de contrainte $e_{37} = 0{,}496463 = e_{A_2}$), mais **a réfuté la sous-hypothèse de défauts obligatoires sur $N = 35$** (`defects >= 2` sur `2/20` seulement ; `18/20` essais convergent vers un réseau $5 \times 7$ uniformément déformé à $z_i = 6$ partout, $\mathcal{U}_{\text{DS}} \approx 4{,}4703 \le 6{,}5$, payant une énergie de déformation élastique homogène $e_{35} = 0{,}496756 > e_{37}$ inférieure au coût de nucléation d'un dipôle 5–7). En revanche, sur la sphère courbe $S^2$ (`WP5b`, `PR #43`), la caractéristique d'Euler $\chi(S^2) = 2$ impose topologiquement $\sum_i (6 - z_i) = 12$ (`12` pentagones exacts sur $N \in \{12, 24, 32\}$).
- **Règle adoptée :** Conserver le verdict `PARTIAL_REFUTED_COHERENT_ELASTIC_STRAIN` intact sans modifier `prereg/DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01.json`, et distinguer désormais l'incommensurabilité arithmétique sur variété plate ($\chi = 0$, résoluble par déformation épitaxiale cohérente tant que $\mathcal{U}_{\text{DS}}$ de la factorisation $p \times q = N$ reste modéré) de la frustration topologique de courbure de Gauss–Bonnet ($\chi \ne 0$).

## `LL-19` (2026-12-29) — Sur-amortissement cumulatif multi-tours de `dualscale_filter_lora` vs filtrage incrémental `Delta-LoRA` (`WP5 UC1` $\to$ `WP5b`)

- **Constat :** Appliquer multiplicativement le filtre spectral gaussien `dualscale_filter_lora(B, A, sigma)` à l'adaptateur cumulé $W_r = B_r A_r$ lors de `20` rondes de synchronisation fédérées successives contracte les modes singuliers intermédiaires par $\prod_{r} \exp(-\sigma_r^2 (k/R)^2)$, provoquant un biais de sous-ajustement stationnaire (`0,3525` d'erreur relative vs `0,0463` sans filtre dans `WP5b`).
- **Règle adoptée :** Dans les régimes fédérés multi-rondes à petits pas locaux, appliquer l'atténuation UV uniquement à l'incrément de ronde $\Delta W_r = W_r - W_{r-1}$ et à la queue de bruit hors-rang (`Delta-LoRA`, réduisant l'erreur relative à `0,0107` dans `WP5b`, `PR #43`), sans jamais contracter l'énergie singulière déjà consolidée lors des rondes précédentes.

## `LL-20` (2026-12-30) — Six leçons de la revue croisée V2 inter-familles (`Claude Code`, `PR #51` / `amcp-fb13232cf90d41c9`)

- **Constat :** Lors de l'audit indépendant à froid de `v0.2.0-exploratory` + `PR #49`–`#50` (`5 Accept`, `6 Accept with corrections`, `0 Reject`), `Claude Code` (`claude-opus-5-5`) a identifié six angles morts précis que nos tests producteurs n'avaient pas interceptés :
  1. **`WP2` (`NVML` sans `RAPL`) :** sur un hôte cloud doté d'un pilote NVIDIA actif mais sans `/sys/class/powercap/intel-rapl`, `pynvml` interroge directement le pilote noyau même sous `CUDA_VISIBLE_DEVICES=""`, si bien qu'un test « zéro compteur » qui ne désactive pas explicitement `NVML` retourne `MEASURED` au lieu de `UNMEASURED`.
  2. **`WP3` (mutant `R2` à `1` ULP sur `Iv::add`) :** des tests aléatoires sur intervalles larges (`0,05..1,5`) laissent survivre la suppression de `.next_up()` dans `Iv::add` ; seules des entrées non représentables dont l'arrondi IEEE-754 au plus proche pair tombe vers l'intérieur (`1.0 + 2^-54 == 1.0`, `(1 + 2^-27)^2`, `1/3`, `sqrt(1 + 2^-52)`) tuent déterministement les mutants d'arrondi dirigé.
  3. **`WP4` (mutant `F2` de troncature d'arête dans `verify_dual_certificate`) :** tronquer le dernier élément de `edges`/`couplings`/`residuals` et recalculer le SHA-256 déclenchait `IndexError` sur `recon[int(me["edge_idx"])]`, exception absente du bloc `except (KeyError, ValueError, TypeError, ZeroDivisionError)`.
  4. **`WP7` / `WP9` / `WP11` (plafonds de temps horloge dans les tests de verdict) :** sous `1` cœur `nice -n 19` partagé, les noyaux réflectifs `Lean 4` passent `100 %` des vérifications logiques et d'axiomes (`0 Classical.choice`) mais dépassent les plafonds horloge calibrés sur machine dédiée (`32,0 s > 25 s`, `41,4 s > 28 s`, `84,2 s > 75 s`).
  5. **`WP12` (auto-scellement syntaxique vs attestation matérielle externe) :** un hachage `self_seal_sha256` protège contre l'altération accidentelle ou les retombées CPU implicites, mais ne constitue pas une preuve cryptographique d'exécution GPU face à un script forgeant un JSON sur CPU sans attestation externe (`amcp_host_event_id` + `gpu_lease_sha256` du runner hôte).
  6. **`WP14` (`Lean` non épinglé dans `find_lean_binary`) :** invoquer `lean` sans `+leanprover/lean4:v4.26.0` utilisait la chaîne par défaut de l'hôte (`4.34.0-rc2`) et partageait le même `status_tag` qu'une exécution statique hors-ligne sans enregistrer `lean_kernel_executed`.
- **Règle adoptée :** (1) Isoler explicitement chaque canal matériel (`enable_nvml=False`) dans les contrôles négatifs « sans compteur » et exposer `EnergyReceipt.sources` (`('nvml',)`, `('rapl',)`, `()`) ; (2) tester chaque opérateur d'intervalle sur les `15/15` sites d'arrondi dirigé à `1` ULP contre `DdReal` (`106` bits) ; (3) borner tous les indices, extrémités et doublons d'arêtes avant indexation, capturer `IndexError` en mode fail-closed (`UNVERIFIED`), et lier tout certificat `WP4b` à l'instance cible ainsi qu'à l'énoncé exact du théorème Lean ; (4) réserver les plafonds horloge à `DSDL_ASSERT_HOST_TIMING=1`, consigner `verification_mode` (`lean_kernel_4.26.0` vs `static_oracle_only_no_lean_kernel`) et tester les mutants SOS à somme compensée `+2/-2` et hors degré ; (5) séparer `syntactic_self_seal_only`, `unverified_external_refs` et `externally_attested` via un registre `trusted_host_leases` dans les portes de reçus GPU ; (6) toujours épingler `Lean 4.26.0` et consigner `lean_kernel_executed` et `lean_version` dans les reçus Lean.
