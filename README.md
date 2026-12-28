# DualScale-OptDL — Exploratory Research Specification & Roadmap

> [!WARNING]
> **Statut : Dépôt Exploratoire — Spécification & Planification Pré-enregistrable (`Proposed Tier C`, non relu par des pairs).**
>
> Ce dépôt regroupe **uniquement** la spécification scientifique révisée après audit des sources, la feuille de route opérationnelle (22 semaines, Q1–Q2 2027), le plan d'implémentation technique détaillé, le catalogue des briques logicielles réutilisables et le premier manifeste de pré-enregistrement (`DSDL-WP1-01`). **Aucun nouveau théorème Lean 4 ni aucun nouveau benchmark expérimental n'a encore été exécuté ou promu dans ce dépôt.**

[![Status: Exploratory Tier C](https://img.shields.io/badge/Status-Exploratory_Specification_(Tier_C)-yellow.svg)](docs/SPECIFICATION.md)
[![Governance: Elenchus v2.0](https://img.shields.io/badge/Governance-Elenchus_v2.0_(X%3CC%3CL%3CB%3CA)-blue.svg)](AGENTS.md)
[![Hardware Budget: <= 8 GB VRAM](https://img.shields.io/badge/Hardware_Cap-%E2%89%A4_8_GB_VRAM_Local-22c55e.svg)](docs/IMPLEMENTATION_PLAN.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey.svg)](LICENSE)

---

## 1. Objet du Programme Exploratoire

**Apprentissage Profond, Principe de Moindre Énergie et Descente Double-Échelle vers l'Optimisation Frustrée**

*Direction scientifique (T0) :* **Xavier Callens** — SocrateAI Lab (Association Loi 1901)  
*Devise méthodologique :* « Ingénierie de la vérifiabilité scientifique assistée par IA : le générateur explore, l'expérience mesure, le noyau formel (Lean 4) décide. »

Plutôt que d'aborder l'optimisation combinatoire frustrée uniquement par la physique asymptotique des verres de spins, **DualScale-OptDL** explore une chaîne falsifiable en quatre maillons prenant le **Deep Learning** comme laboratoire opérationnel central :

1. **Couche 1 — Paysages de perte en Deep Learning `[Tier L + X]` :** instrumenter la dynamique de SGD, Adam, DiLoCo-QLoRA, des GNN et des modèles génératifs face au piégeage métastable et aux transitions de jamming.
2. **Couche 2 — Moindre effort & énergie libre effective `[Tier L + C + X]` :** pénaliser la courbure locale par un terme d'Occam bayésien bien posé reposant sur la matrice de Gauss-Newton généralisée $G_{\text{GGN}}(\theta) \succeq 0$ (estimée par quadrature stochastique de Lanczos sur le sous-espace LoRA) et mesurer le rendement physique réel en **Joules (NVML + RAPL) par baisse de perte de validation**.
3. **Couche 3 — Régularisation Double-Échelle (« bol en U ») `[Tier A algébrique + Tier C physique]` :** s'appuyer sur l'identité algébrique $\operatorname{tr} G + \operatorname{tr} G^{-1} \ge 2d$ (`dualScale_ge`, qui dépend uniquement de `propext, Classical.choice, Quot.sound` dans `SocrateAI-Scientific-Agora-LeanMaster`) pour tester deux homotopies distinctes : **homotopie spectrale SVD $\sigma(t)$** sur adaptateurs QLoRA avant quantification $E_8$ (WP2) et **homotopie spatiale d'Ewald / $\kappa(t)$** sur particules de Yukawa (WP3).
4. **Couche 4 — Descente vers l'optimisation frustrée `[Tier A + B + X visés]` :** projeter la décomposition de Hodge discrète invariante de jauge $\mathbb{Z}_2$ en amont d'un GNN (`Hodge-PI-GNN`, WP4a) et coupler un modèle génératif léger (RealNVP / Boltzmann Generator, WP4b) à un encadrement par intervalles `[Tier B]` et une borne inférieure duale vérifiée par le noyau Lean 4 `[Tier A]`.

---

## 2. Navigation Rapide — Contenu du Dépôt

| Document / Dossier | Rôle | Statut actuel |
|---|---|---|
| **[`docs/SPECIFICATION.md`](docs/SPECIFICATION.md)** | **Spécification de Projet (v1.2)** — thèse directrice, socle existant vérifié (14/14 dépôts) vs briques à construire, architecture en 4 couches, lots WP1–WP4 et limites explicites | `Tier C` (sources auditées) |
| **[`docs/ROADMAP.md`](docs/ROADMAP.md)** | **Feuille de Route Opérationnelle (v1.3)** — séquencement sur 22 semaines (Q1–Q2 2027), plafond `WIP <= 2`, calculs de puissance statistique, contrôles négatifs, portes G1–G4 et plans de repli | `Tier C` (planification) |
| **[`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md)** | **Plan d'Implémentation Technique** — architecture fichier par fichier, signatures Lean/Rust/Python, budgets mémoire `<= 8 Go VRAM`, intégration des 29 briques existantes, contrats de test et commandes de vérification | `Tier C` (blueprint d'exécution) |
| **[`docs/SOURCE_AUDIT.md`](docs/SOURCE_AUDIT.md)** | **Rapport d'Audit des Sources (v1.2)** — audit indépendant des 6 DOI Zenodo cités (2 erreurs corrigées), des 14 dépôts publics/privés, des mémos Google Drive et de la littérature `[Tier L]` | Audit documentaire |
| **[`docs/REUSABLE_BRICKS_CATALOG.md`](docs/REUSABLE_BRICKS_CATALOG.md)** | **Catalogue des Briques Réutilisables (v1.3)** — 29 briques de code (`DROP-IN` / `ADAPT`) et 11 documents Drive recensés sur 64 projets locaux et 436 dépôts GitHub (~65 % de l'infrastructure déjà codée) | Inventaire vérifié |
| **[`prereg/DSDL-WP1-01.json`](prereg/DSDL-WP1-01.json)** | **Pré-enregistrement du Lot WP1** — hypothèses chiffrées, 4 familles de contrôles négatifs (dont 11 mutants Lean contre-factuels) et *Kill Criterion* avant toute écriture de preuve | Prêt pour gel T0 |
| **[`RESULTS_LOG.md`](RESULTS_LOG.md)** & **[`LL.md`](LL.md)** | **Registre Épistémique & Leçons Apprises** — journal daté des résultats (vide à `v0.1.0-exploratory`) et leçons `LL-01` à `LL-04` issues de l'audit initial des sources | Actif (append-only) |
| **[`AGENTS.md`](AGENTS.md)** & **[`scripts/gate_exploratory.py`](scripts/gate_exploratory.py)** | **Règles d'Engagement & Porte d'Hygiène Automatique** — séparation Producteur ≠ Vérificateur, lint strict des pré-enregistrements, détection anti-vacuité (*Wind-Egg*), vocabulaire interdit et intégrité `SHA256SUMS.txt` | Testé en CI |

---

## 3. Architecture du Dépôt et Articulation avec les Dépôts Hôtes

Afin d'éviter toute duplication des moteurs lourds existants (conformément au Guide Anti-Dispersion 2026–2027), `DualScale-OptDL` joue le rôle de **dépôt exploratoire d'orchestration, de pré-enregistrement, de spécification et de bancs prototypes légers**, articulé avec les dépôts spécialisés :

```text
DualScale-OptDL/
├── README.md                         # Vue d'ensemble exploratoire, statut et limites explicites
├── AGENTS.md                         # Règles Elenchus v2.0 (Producteur != Vérificateur, axiomes, hygiène shell/PR)
├── RESULTS_LOG.md                    # Journal daté des résultats et décisions T0 (aucune promotion implicite)
├── LL.md                             # Leçons apprises (erreurs de conception, audits, résultats négatifs)
├── SHA256SUMS.txt                    # Empreintes SHA-256 vérifiées par scripts/gate_exploratory.py
├── docs/
│   ├── SPECIFICATION.md              # Spécification scientifique v1.2
│   ├── ROADMAP.md                    # Roadmap 22 semaines v1.3 (WIP <= 2)
│   ├── IMPLEMENTATION_PLAN.md        # Plan d'implémentation technique détaillé (WP0 -> WP4b)
│   ├── SOURCE_AUDIT.md               # Audit factuel des sources GitHub, Zenodo, Drive et Tier L
│   └── REUSABLE_BRICKS_CATALOG.md    # Catalogue des 29 briques réutilisables et règles de licences
├── prereg/
│   ├── README.md                     # Protocole de pré-enregistrement avant code
│   └── DSDL-WP1-01.json              # Pré-enregistrement WP1 (FrustratedCycles + HodgeFrustration)
├── papers/
│   └── foundations/
│       └── MANIFEST_2026.md          # Liste des sources [Tier L] à épingler (PDF + TXT + SHA-256)
├── experiments/
│   └── README.md                     # Structure d'accueil des prototypes exploratoires légers (<= 8 Go VRAM)
├── scripts/
│   ├── gate_exploratory.py           # Porte d'hygiène stdlib (JSON prereg, Wind-Egg, mots interdits, SHA-256)
│   └── test_gate_exploratory.py      # Suite d'autotests incluant des contrôles négatifs plantés
└── .github/workflows/
    └── exploratory-gate.yml          # Vérification automatique à chaque commit / Pull Request
```

**Dépôts amont mobilisés par lot :**
- **WP1 (Lean 4) :** [`SocrateAI-Scientific-FrustratedOptimality`](https://github.com/xaviercallens/SocrateAI-Scientific-FrustratedOptimality) (`lean/FrustratedCycles/`) et [`SocrateAI-Scientific-Agora-LeanMaster`](https://github.com/xaviercallens/SocrateAI-Scientific-Agora-LeanMaster) (`HodgeFrustration/`), avec réutilisation de `A2TriangleBracket.lean` ([`SocrateAI-Scientific-QuantumComputing`](https://github.com/xaviercallens/SocrateAI-Scientific-QuantumComputing)).
- **WP2 (Deep Learning ≤ 8 Go VRAM) :** [`HiveMind`](https://github.com/xaviercallens/HiveMind) + `OptimalEnergyAI` (privé : harnais NVML Williams & `oai_ml.core`).
- **WP3 (Jamming Yukawa & Sondes Rust) :** [`rusty-SUNDIALS`](https://github.com/xaviercallens/rusty-SUNDIALS) (`crates/qf-yukawa-crystal/`, `crates/sundials-core/`) + [`triangular-universal-optimality-lean`](https://github.com/xaviercallens/triangular-universal-optimality-lean) (`Tier A-cond`).
- **WP4 (Hodge-PI-GNN & Certification Duale) :** prototypes PyTorch + `FrustratedOptimality/rust/frustopt` (`interval.rs`, `cert.rs`) + `SocrateAI-Numerica` (privé : `c1_checker`, `I7`) + `SocrateAI-Scientific-Agora-LeanFlow` (privé : `leanflow_mcp.lean.certify`) + [`GWAYA-GwenLayaOpenModel`](https://github.com/xaviercallens/GWAYA-GwenLayaOpenModel) + `WassersteinCertificate.lean` ([`SocrateAI-Scientific-QuantumFluids`](https://github.com/xaviercallens/SocrateAI-Scientific-QuantumFluids)).

---

## 4. Ce que ce Dépôt N'Établit Pas (Limites Explicites & Quarantaine)

1. **Aucun résultat expérimental ou théorème nouveau à ce stade (`v0.1.0-exploratory`) :** ce dépôt expose un programme de recherche falsifiable (`Tier C`) et son architecture d'exécution ; toute promotion vers `Tier X`, `Tier B` ou `Tier A` exigera des preuves/reçus dédiés, un rejeu par un agent d'une autre famille de modèles (`Producteur != Vérificateur`) et une validation humaine `T0`.
2. **Pas de « Théorie du Tout » ontologique :** relier moindre effort, énergie libre et double échelle constitue un cadre heuristique générateur d'algorithmes testables `[Tier C]`, non une affirmation ontologique sur la physique fondamentale.
3. **Pas de contournement de $\mathrm{P}$ vs $\mathrm{NP}$ :** les solveurs neuronaux (`Hodge-PI-GNN`, modèles génératifs) restent soumis aux barrières asymptotiques telles que l'*Overlap Gap Property* (Gamarnik, 2021) sur les pires cas NP-difficiles, ainsi qu'aux critiques empiriques d'Angelini & Ricci-Tersenghi (2023) imposant des comparaisons systématiques aux heuristiques classiques (Greedy, Recuit Simulé / Parallel Tempering).
4. **Conditionnalité stricte en dimension 2 (`Tier A-cond`) :** Cohn, Kumar, Miller, Radchenko & Viazovska (2022) établissent l'optimalité universelle de $E_8$ (8D) et $\Lambda_{24}$ (24D), **pas** celle du réseau triangulaire $A_2$ en 2D (prouvée parmi les réseaux par Montgomery, 1988). Les corollaires Lean de `triangular-universal-optimality-lean` utilisés en WP3 sont conditionnels au théorème amont généré par IA et non relu par des pairs `OAI.AtomicTriangular.universal_energy_minimum` (`openai/math@adc7f124`).
5. **Étanchéité des paliers & Quarantaine :** un théorème Lean 4 (dont la trace `#print axioms` dépend uniquement de `propext, Classical.choice, Quot.sound`) ne démontre jamais à lui seul un gain empirique en Deep Learning `[Tier X]`. Les pistes cosmologiques ou numérologiques mises en quarantaine dans le programme SocrateAI ($\alpha' = \ell_P c / H_0$, énergie noire holographique $L = c/H$, identification fluide $\leftrightarrow$ K3, sélecteur $M_{24}$, facteur 27720) sont exclues de ce projet.
6. **Publication systématique des résultats négatifs :** tout échec de porte ou inversion observée lors de l'exécution des lots WP1–WP4 sera publié dans le tableau principal de [`RESULTS_LOG.md`](RESULTS_LOG.md) et documenté dans [`LL.md`](LL.md).

---

## 5. Vérification Locale de la Porte d'Hygiène

Exécuter la suite d'autotests (incluant les contrôles négatifs) et la porte documentaire/pré-enregistrement :

```bash
python3 -m unittest scripts/test_gate_exploratory.py -v
python3 scripts/gate_exploratory.py --strict
```

---

## 6. Transparence IA & Licence

- **Transparence IA :** la structuration de ce dépôt exploratoire, l'audit croisé des sources et le plan d'implémentation ont été réalisés avec l'assistance d'agents IA (Gemini / Antigravity et Claude) sous la direction scientifique et la responsabilité finale (`T0`) de Xavier Callens. Aucun agent IA n'est autorisé à promouvoir un palier épistémique.
- **Licence :** code et documentation originale de ce dépôt distribués sous licence **[MIT](LICENSE)**. Lors d'interactions ou de portages avec d'autres dépôts de l'écosystème (`HiveMind` / `AEGIS-JEPA-X` sous AGPL-3.0, `LeanMaster` sous Apache-2.0, `rusty-SUNDIALS` sous BSD-3-Clause), respecter strictement les règles d'isolation et de double licence détaillées en §4 de [`docs/REUSABLE_BRICKS_CATALOG.md`](docs/REUSABLE_BRICKS_CATALOG.md).
