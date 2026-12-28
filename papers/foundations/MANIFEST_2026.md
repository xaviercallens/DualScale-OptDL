# Manifeste des Sources Fondamentales `[Tier L]` — `MANIFEST_2026.md`

> **Statut actuel (`v0.1.0-exploratory`) :** registre bibliographique audité (`TO_PIN_LOCALLY`). Avant toute soumission externe d'un article ou rapport issu de `DualScale-OptDL`, chaque référence `[Tier L]` citée à l'appui d'un argument doit avoir son PDF/texte vérifié localement et son empreinte SHA-256 renseignée dans ce tableau (sans déposer de PDF sous droit d'auteur dans ce dépôt public : seuls les métadonnées, identifiants DOI/arXiv et empreintes SHA-256 des copies d'archive privées du laboratoire sont versionnés ici).

## 1. Paysages de Perte, Verres de Spins & Jamming (Couche 1)

| Clé | Référence complète | Identifiant (DOI / arXiv) | Rôle & Nuance critique issue de l'audit | Statut SHA-256 local |
|---|---|---|---|---|
| `ABAC2013` | Auffinger, A., Ben Arous, G., & Černý, J. (2013). *Random matrices and complexity of spin glasses*. Comm. Pure Appl. Math., 66(2), 165–201. | `arXiv:1003.1129` | Formule de Kac–Rice sur verres $p$-spin sphériques. | `TO_PIN` |
| `CHMAL2015` | Choromanska, A., Henaff, M., Mathieu, M., Ben Arous, G., & LeCun, Y. (2015). *The Loss Surfaces of Multilayer Networks*. AISTATS 2015. | `arXiv:1412.0233` | Analogie heuristique ReLU / $p$-spin (**à citer conjointement avec `KAW2016`**). | `TO_PIN` |
| `KAW2016` | Kawaguchi, K. (2016). *Deep Learning without Poor Local Minima*. NeurIPS 2016. | `arXiv:1605.07110` | Nuance critique sur les hypothèses d'indépendance de `CHMAL2015`. | `TO_PIN` |
| `SGFWY2019` | Spigler, S., Geiger, M., d'Ascoli, S., Sagun, L., Biroli, G., & Wyart, M. (2019). *A jamming transition from under- to over-parametrization affects generalization in deep learning*. J. Phys. A, 52(47), 474001. | `arXiv:1810.09665` | Transition de jamming par surparamétrisation. | `TO_PIN` |
| `BHMM2019` | Belkin, M., Hsu, D., Ma, S., & Mandal, S. (2019). *Reconciling modern machine-learning practice and the classical bias–variance trade-off*. PNAS, 116(32), 15849–15854. | `10.1073/pnas.1903070116` | Double descente au seuil d'interpolation. | `TO_PIN` |
| `GIPVW2018` | Garipov, T., Izmailov, P., Podoprikhin, D., Vetrov, D. P., & Wilson, A. G. (2018). *Loss Surfaces, Mode Connectivity, and Fast Ensembling of DNNs*. NeurIPS 2018. | `arXiv:1802.10026` | Connectivité des modes en régime surparamétré. | `TO_PIN` |
| `CSL2017` | Chaudhari, P., Choromanska, A., Soatto, S., LeCun, Y., Baldassi, C., Borgs, C., Chayes, J., Sagun, L., & Zecchina, R. (2017). *Entropy-SGD: Biasing Gradient Descent Into Wide Valleys*. ICLR 2017. | `arXiv:1611.01838` | Entropie locale et biais vers les vallées plates. | `TO_PIN` |
| `DILOCO2023` | Douillard, A., Feng, Q., Rusu, A. A., Chhaparia, R., Donchev, Y., Kuncoro, A., Ranzato, M., Szlam, A., & Shen, J. (2023). *DiLoCo: Distributed Low-Communication Training of Language Models*. | `arXiv:2311.08105` | Algorithme d'optimisation externe à faible communication (WP2). | `TO_PIN` |
| `QLORA2023` | Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023). *QLoRA: Efficient Finetuning of Quantized LLMs*. NeurIPS 2023. | `arXiv:2305.14314` | Adaptation de rang faible sur poids quantifiés NF4 ≤ 8 Go VRAM (WP2). | `TO_PIN` |

## 2. Énergie Libre, Rasoir d'Occam Bayésien & Intégration Préservant la Structure (Couche 2)

| Clé | Référence complète | Identifiant (DOI / arXiv) | Rôle & Nuance critique | Statut SHA-256 local |
|---|---|---|---|---|
| `MACKAY2003` | MacKay, D. J. C. (2003). *Information Theory, Inference, and Learning Algorithms*. Cambridge University Press (Ch. 27–28, 30–33). | ISBN `978-0521642989` | Facteur d'Occam $\det(A)^{-1/2}$, HMC, Ising, CFTP, méthodes variationnelles. | `TO_PIN` |
| `JKO1998` | Jordan, R., Kinderlehrer, D., & Otto, F. (1998). *The variational formulation of the Fokker–Planck equation*. SIAM J. Math. Anal., 29(1), 1–17. | `10.1137/S0036141096303359` | Fokker–Planck comme flot de gradient Wasserstein-2 de l'énergie libre. | `TO_PIN` |
| `JAYNES1957` | Jaynes, E. T. (1957). *Information Theory and Statistical Mechanics*. Phys. Rev., 106(4), 620–630. | `10.1103/PhysRev.106.620` | Principe d'entropie maximale. | `TO_PIN` |
| `LAND1961` | Landauer, R. (1961). *Irreversibility and Heat Generation in the Computing Process*. IBM J. Res. Dev., 5(3), 183–191. | `10.1147/rd.53.0183` | Borne thermodynamique $k_B T \ln 2$ par effacement irréversible. | `TO_PIN` |
| `FRIST2010` | Friston, K. (2010). *The free-energy principle: a unified brain theory?* Nat. Rev. Neurosci., 11(2), 127–138. | `10.1038/nrn2787` | Cadre heuristique d'énergie libre variationnelle (cité comme inspiration `[Tier C]`). | `TO_PIN` |
| `KETCH2019` | Ketcheson, D. I. (2019). *Relaxation Runge–Kutta Methods: Conservation and Stability for Inner-Product Norms*. SIAM J. Numer. Anal., 57(6), 2850–2870. | `arXiv:1905.09847` | Relaxation Runge–Kutta (`sundials-core/src/arkode/rrk.rs`). | `TO_PIN` |

## 3. Dualité d'Échelle, Réseaux Optimaux & Quantification $E_8$ (Couche 3)

| Clé | Référence complète | Identifiant (DOI / arXiv) | Rôle & Nuance critique | Statut SHA-256 local |
|---|---|---|---|---|
| `CKMRV2022` | Cohn, H., Kumar, A., Miller, S. D., Radchenko, D., & Viazovska, M. (2022). *Universal optimality of the $E_8$ and Leech lattices and interpolation formulas*. Ann. of Math., 196(3), 983–1082. | `arXiv:1902.05438` | **Prouve $E_8$ (8D) et $\Lambda_{24}$ (24D) uniquement — NE prouve PAS $A_2$ en 2D.** | `TO_PIN` |
| `MONT1988` | Montgomery, H. L. (1988). *Minimal theta functions*. Glasgow Math. J., 30(1), 75–85. | `10.1017/S0017089500007047` | Optimalité du réseau triangulaire $A_2$ parmi les **réseaux** 2D à toutes les échelles. | `TO_PIN` |
| `CS1982` | Conway, J. H., & Sloane, N. J. A. (1982). *Fast quantizing and decoding algorithms for lattice quantizers and codes*. IEEE Trans. Inf. Theory, 28(2), 227–232. | `10.1109/TIT.1982.1056484` | Décodeurs exacts rapides pour $D_n$ et $E_8$ (`lattice_quantizer.py`). | `TO_PIN` |
| `FLM2014` | Freidel, L., Leigh, R. G., & Minic, D. (2014). *Born Reciprocity in String Theory and the Nature of Spacetime*. Phys. Lett. B, 730, 302–306. | `arXiv:1307.7080` | Géométrie de Born $(\omega, \eta, H)$ et T-dualité (WP1a). | `TO_PIN` |
| `LLP2010` | Lawson, T., Linden, N., & Popescu, S. (2010). *Biased nonlocal quantum games*. | `arXiv:1011.6245` | Critère des résistances en série sur CHSH pondéré à $\Phi = \pi$ (priorité bibliographique WP1a). | `TO_PIN` |

## 4. Optimisation Frustrée, Hodge Discret, PI-GNN & Modèles Génératifs (Couche 4)

| Clé | Référence complète | Identifiant (DOI / arXiv) | Rôle & Nuance critique | Statut SHA-256 local |
|---|---|---|---|---|
| `GAM2021` | Gamarnik, D. (2021). *The overlap gap property: A topological barrier to optimizing over random structures*. PNAS, 118(41), e2108492118. | `10.1073/pnas.2108492118` | Barrière algorithmique OGP sur GNN locaux et circuits peu profonds. | `TO_PIN` |
| `SBK2022` | Schuetz, M. J. A., Brubaker, J. K., & Katzgraber, H. G. (2022). *Combinatorial optimization with physics-inspired graph neural networks*. Nat. Mach. Intell., 4, 367–377. | `arXiv:2107.01188` | Baseline `PI-GNN` pour QUBO/Max-Cut (**toujours accompagner de `ART2023`**). | `TO_PIN` |
| `ART2023` | Angelini, M. C., & Ricci-Tersenghi, F. (2023). *Modern graph neural networks do worse than classical greedy algorithms in solving combinatorial optimization problems like maximum independent set*. Nat. Mach. Intell., 5, 29–31. | `arXiv:2210.00623` | **Impose Greedy + Recuit Simulé / Parallel Tempering comme baselines obligatoires en WP4a.** | `TO_PIN` |
| `LIM2020` | Lim, L.-H. (2020). *Hodge Laplacians on Graphs*. SIAM Review, 62(3), 685–715. | `arXiv:1507.05379` | Fondement de la décomposition de Hodge discrète (WP1b & WP4a). | `TO_PIN` |
| `SBH2020` | Schaub, M. T., Benson, A. R., Horn, P., Lippner, G., & Jadbabaie, A. (2020). *Random Walks on Simplicial Complexes and the Normalized Hodge 1-Laplacian*. SIAM Review, 62(2), 353–391. | `arXiv:1807.05044` | Opérateurs simpliciaux et Laplacien de Hodge sur arêtes (WP4a). | `TO_PIN` |
| `NOE2019` | Noé, F., Olsson, S., Köhler, J., & Wu, H. (2019). *Boltzmann generators: Sampling equilibrium states of many-body systems with deep learning*. Science, 365(6457), eaaw1147. | `arXiv:1812.01729` | Flux normalisants et rééchantillonnage de Boltzmann (WP4b). | `TO_PIN` |
| `SY2023` | Sun, Z., & Yang, Y. (2023). *DIFUSCO: Graph-based Diffusion Solvers for Combinatorial Optimization*. NeurIPS 2023. | `arXiv:2302.08224` | Solveurs par diffusion discrète sur graphes (référence Couche 4). | `TO_PIN` |
| `AB2011` | Abramsky, S., & Brandenburger, A. (2011). *The sheaf-theoretic structure of non-locality and contextuality*. New J. Phys., 13, 113036. | `arXiv:1102.0264` | Obstructions cohomologiques à la consistance globale (WP1). | `TO_PIN` |
