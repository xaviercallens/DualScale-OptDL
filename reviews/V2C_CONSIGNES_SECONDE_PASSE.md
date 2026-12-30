# Consignes de relecture, seconde passe, lots `WP1` à `WP15`

Rédigé avec assistance IA (Claude Code), à la demande de Xavier Callens (`T0`), le 30 décembre 2026.
Ce document prépare la relecture. Il ne contient aucun verdict et ne promeut aucun palier.

## 1. Qui relit

Le producteur de ces lots est Antigravity (`agy`), d'après `RESULTS_LOG.md` et `reviews/README.md`.
Le relecteur doit donc venir d'une autre famille de modèles : **Claude Code, dans une session neuve**. `agy` ne peut pas relire ces lots.

Deux textes disent l'inverse et peuvent induire en erreur : l'exemple du §2 de `AGENTS.md`, et `setup.producer_role` / `setup.verifier_role` dans `prereg/DSDL-WP1-01.json`. Le préenregistrement est scellé et ne se corrige pas ; l'exemple d'`AGENTS.md` relève de `T0`.

La session qui a écrit la PR #51 et celle qui a écrit ces consignes ont vu les résultats. Elles ne doivent pas mener cette relecture.

## 2. Ce que la première passe a couvert

La première passe (PR #51) porte sur le tag `v0.2.0-exploratory` (`0ee3f13`) et sur les PR #49 et #50. Couverture relevée dans ses fichiers, sans reprendre ses verdicts :

| Lot | Tests rejoués | Mutant propre au relecteur | Reste à faire |
|---|---|---|---|
| `WP1` | oui | 2 (Lean) | conformité au préenregistrement |
| `WP2` | oui | 1 | correctif ; égalité des bras |
| `WP3` | oui | 2 (Rust) | correctif |
| `WP4` | oui | 3 | correctif ; fuite de jauge par l'ordre des arêtes |
| `WP4b` LeanFlow | oui | aucun | relecture de fond |
| `WP5` cas publics | **non** | aucun | tout |
| `WP5b` | oui | aucun | relecture de fond |
| `WP6` | oui | aucun | relecture de fond |
| `WP7`, `WP9`, `WP11` | oui | aucun | correctif ; mutants SOS demandés par le brief V2-B, non faits |
| `WP8` | oui | aucun | relecture de fond |
| `WP10` | oui | aucun | relecture de fond |
| `WP12` | oui | 2 | correctif |
| `WP13` | oui | aucun | relecture de fond |
| `WP14` (PR #49) | oui | 2 (Lean) | correctif |
| `WP15` (PR #50) | oui | 2 | rien d'urgent |

Pièges de lecture :
- Les certificats falsifiés F1 et F2 de la PR #51, étiquetés « WP4b », visent `experiments/wp4_frustrated_ising/certified_ising_dual.py`. Le lot `WP4b` LeanFlow (`experiments/wp4b_leanflow_bridge/`) n'a donc reçu aucun mutant.
- `experiments/wp5_public_use_cases/` ne figure ni dans la liste `pytest` du brief V2-B, ni dans le journal de rejeu de la PR #51.

## 3. Ordre de passage

| Rang | Consigne | Raison du rang |
|---|---|---|
| 1 | A. Correctifs des PR #49, #52, #53 | Petit travail, qui conditionne la clôture de huit lots |
| 2 | B. `WP13` | Accepté sur simple rejeu ; `WP14` le prolonge |
| 3 | C. `WP5` | Aucun test rejoué |
| 4 | D. `WP1` | Palier proposé le plus haut (`Tier A`) |
| 5 | E. `WP4b` LeanFlow | `Tier A-arith` proposé, aucun mutant |
| 6 | F. `WP7`, `WP9`, `WP11` | `Tier A-arith` proposé, mutants SOS manquants |
| 7 | G. `WP10` | Comparaison de bras, accepté sur simple rejeu |
| 8 | H. `WP8` | Encadrement par intervalles, accepté sur simple rejeu |
| 9 | I. `WP6` | Accepté sur simple rejeu |
| 10 | J. `WP5b` | Portée étroite |
| 11 | K. Compléments `WP2`, `WP4`, `WP12` | Déjà attaqués une fois |

Une session par consigne. Si le temps manque, s'arrêter après le rang 6.

## 4. Protocole à l'aveugle

**Phase 1, sans les résultats.** Construire un arbre dépouillé, sans historique Git :

```bash
git clone https://github.com/xaviercallens/DualScale-OptDL.git source
mkdir aveugle && git -C source archive v0.2.0-exploratory | tar -x -C aveugle
cd aveugle
rm -rf README.md RESULTS_LOG.md LL.md SHA256SUMS.txt docs papers reviews tests .github \
  lean/receipts lean/README.md experiments/README.md
find . \( -name 'REPORT*' -o -name results -o -name SHA256SUMS.txt -o -name 'test_*.py' \) \
  -prune -exec rm -rf {} +
```

Lire `prereg/<ID>.json`, puis le code. Avant de lancer quoi que ce soit, écrire dans le rapport ce que le code devrait donner si l'énoncé est vrai, et comment il pourrait le donner si l'énoncé est faux. Lancer ensuite, puis noter les valeurs obtenues. Committer cette partie.

**Phase 2, avec les résultats.** Ouvrir les rapports, les tests, `RESULTS_LOG.md`, `LL.md` et la PR #51. Comparer. Ne plus modifier la phase 1.

**Limite.** L'aveugle est partiel. Certains titres de préenregistrement, chaînes du code et sources Rust (`rust/src/bin/run_wp3_benchmark.rs`) laissent voir une issue. Le relecteur note ce qu'il a vu avant d'avoir calculé. La consigne A ne se fait pas à l'aveugle.

## 5. Contrôles communs à tous les lots

1. **Fidélité au préenregistrement.** Comparer un à un `setup.input_distribution`, les graines, les budgets et les effectifs avec le code. Lister tout écart, même favorable au producteur.
2. **Départ de chaque bras.** Écrire, bras par bras, l'état initial, l'information reçue et le budget consommé. Un bras reçoit-il quelque chose que l'autre n'a pas ?
3. **Contrôles négatifs réels.** Pour chaque mutant du producteur, vérifier que l'objet corrompu passe bien par le vérificateur du lot. Un test qui compare deux constantes écrites sur place ne contrôle rien.
4. **Énoncé contre nom.** L'énoncé prouvé ou mesuré est-il aussi fort que son nom et que la phrase du rapport ?
5. **Seuils.** Le seuil sépare-t-il vraiment les deux hypothèses, ou serait-il franchi par un modèle trivial ?
6. **Mutants propres.** Au moins deux par lot, absents des listes du producteur et de la PR #51.
7. **Antériorité.** `git merge-base --is-ancestor prereg/<ID> v0.2.0-exploratory`, puis `git diff prereg/<ID> v0.2.0-exploratory -- prereg/<ID>.json`, qui doit être vide.

Conditions : un cœur, `nice -n 19`, `CUDA_VISIBLE_DEVICES=""`, aucune revendication GPU.

## 6. Consignes par lot

### A. Correctifs des PR #49, #52 et #53

Lire d'abord les corrections demandées dans la PR #51, puis les trois diffs. Pour chacune : le défaut d'origine est-il reproduit avant le correctif, et disparaît-il après ?

- `WP2` (#53) : vérifier sur une machine avec pilote NVIDIA et sans RAPL. Le reçu dit-il quel compteur a mesuré ?
- `WP3` (#52) : reposer le mutant R2. Retirer aussi, un par un, chaque arrondi sortant de `add`, `sub`, `mul`, `div`, `sqr` et `sqrt`, borne basse et borne haute.
- `WP4` (#53) : rejouer F2, puis essayer des indices négatifs, des sommets dupliqués et des arêtes répétées.
- `WP7`, `WP9`, `WP11` (#53) : les limites de temps sont-elles sorties des tests de verdict ? Le préenregistrement de `WP11` fixe `total_lean_kernel_sec` dans H2 : le nouveau test change-t-il la lecture de H2, et est-ce écrit ?
- `WP12` (#53) : fabriquer sur une machine sans GPU un reçu dont les champs d'attestation ont la bonne forme mais un contenu inventé. Que répond `validate_gpu_campaign_receipt(..., require_external_attestation=True)` ? Que faudrait-il pour que cette réponse prouve une exécution ?
- `WP14` (#49) : la version de Lean est-elle bien 4.26.0 quand la chaîne par défaut de la machine est différente ? Que dit le reçu quand Lean est absent ?

Rendre un avis par lot, puis dire si les trois PR peuvent être fusionnées ensemble.

### B. `WP13`, `prereg/DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01.json`

Code : `experiments/wp13_parrinello_rahman_swarm/parrinello_rahman_swarm.py`.

- H1 et H2 : appliquer les contrôles communs 1 et 2 avec un soin particulier. Suivre chaque configuration initiale depuis `run_wp13_study` jusqu'à la relaxation, pour le bras à cellule fixe et pour le bras à cellule variable.
- Refaire H1 et H2 avec des départs strictement identiques entre les bras, tirés de la seule distribution préenregistrée. Donner les taux avec et sans cette contrainte.
- H2 emploie le mot « spontaneously ». Ce que fait le code le permet-il ?
- NC4 : appliquer le contrôle commun 3 aux six mutants.
- H3 : le relecteur choisit d'autres attaques qu'un signe inversé, et un autre travailleur que le numéro 0.

### C. `WP5`, `prereg/DSDL-UC-PUBLIC-01.json`

Code : `experiments/wp5_public_use_cases/`. Accès réseau requis vers Hugging Face, Zenodo et Stanford.

- Télécharger les 23 fichiers et vérifier les empreintes. Signaler toute source disparue ou modifiée.
- Lancer la suite `pytest` du dossier, jamais rejouée par un relecteur.
- UC1 : évaluer chaque sous-critère de H1 séparément. Un échec partiel est-il visible dans la phrase de tête du rapport ? Le jeu de test sert-il à un réglage ?
- UC2 : recalculer l'énergie à N = 5000 avec un code écrit à neuf. Vérifier la formule de Kuijlaars et Saff et les trois énergies de référence dans leur source.
- UC3 : refaire les énergies fondamentales des dix instances à 16 spins par énumération, sans le code du dépôt. Comparer la coupe G14 à un algorithme glouton simple.

### D. `WP1`, `prereg/DSDL-WP1-01.json`

Code : `lean/`.

- Dresser la table de correspondance entre les fichiers, théorèmes, outils, mutants et version de Lean nommés dans le préenregistrement et ce qui est livré. Pour chaque écart : est-il déclaré quelque part ? Le critère d'arrêt s'applique-t-il ?
- `leanchecker` figure dans H1, dans H3 et dans la définition du `Tier A` d'`AGENTS.md`. A-t-il été lancé ? Sinon, le lancer.
- Le script contrôle un sous-ensemble des théorèmes des trois fichiers. Lister ceux qui restent hors contrôle et dire si l'un d'eux porte une affirmation du rapport.
- Pour `hodge_decomposition_exists_unique`, `series_resistance_necessity_rat` et `born_symplectic_floor_raises_threshold`, réécrire l'énoncé en français à partir du seul code Lean. Comparer avec la phrase du rapport en phase 2.
- Les énoncés sont sur `Rat`. Le rapport en tire-t-il une conclusion sur les réels ?

### E. `WP4b` LeanFlow, `prereg/DSDL-WP4B-LEANFLOW-01.json`

Code : `experiments/wp4b_leanflow_bridge/leanflow_sdp_sos_bridge.py`.

- Le théorème Lean porte-t-il sur la même instance que le graphe d'origine ? Suivre l'arrondi des couplages, puis leur écriture dans le source Lean.
- `find_lean_binary` : quelle version de Lean tourne vraiment ?
- Écrire un certificat valide pour une autre instance, et un source Lean dont le théorème du même nom prouve un énoncé plus faible. Sont-ils rejetés ?
- Refaire les énergies fondamentales par énumération, avec un code neuf.

### F. `WP7`, `WP9` et `WP11`

Préenregistrements : `DSDL-WP7-LASSERRE-REFLECT-01`, `DSDL-WP9-HYPERMETRIC-L3-01`, `DSDL-WP11-HEPTAGONAL-L4-01`.
Code : `experiments/wp7_lasserre_reflective_sos/`, `experiments/wp9_hypermetric_l3_sos/`, `experiments/wp11_heptagonal_l4_sos/`.

- Relire les trois noyaux `reflective_kernel*.txt`. Le théorème de correction couvre-t-il tout ce que le vérificateur booléen accepte ?
- Écrire au moins deux mutants SOS par lot : un poids modifié et compensé ailleurs, un monôme de haut degré qui s'annule presque.
- Redémontrer à la main, ou avec un autre outil de calcul formel, les identités de degré 5 et 7 et le caractère semi-défini positif des matrices témoins de K7 et K9.
- Que renvoie l'audit quand Lean est absent ? Un reçu ou un test peut-il alors passer pour une vérification par le noyau ?
- Chercher si ces inégalités de clique et leurs certificats sont déjà publiés. Commencer par Deza et Laurent, *Geometry of Cuts and Metrics*. Donner les références exactes.

### G. `WP10`, `prereg/DSDL-WP10-DILOCO-REBASIN-JAMMING-01.json`

Code : `experiments/wp10_diloco_jamming_capstone/diloco_jamming_capstone.py`.

- Pour les trois modes de `_run_diloco_trial`, écrire sur une ligne par tour : ce qui est compressé, à quelle échelle, comment les poids sont choisis, et ce que les travailleurs reçoivent en retour. Les trois modes ne diffèrent-ils que par le facteur annoncé ?
- Refaire la comparaison de la strate 4 avec un protocole de synchronisation identique pour tous les modes.
- H1 : séparer l'effet du filtre, celui de l'échelle dynamique et celui des poids de Shapley.
- H3 : la température et le calendrier ont-ils été réglés sur les graines de l'étude ? Refaire sur des graines nouvelles.

### H. `WP8`, `prereg/DSDL-WP8-DEBORAH-C1FLOW-01.json`

Code : `experiments/wp8_deborah_c1_flow/deborah_c1_flow_study.py`.

- Retrouver le protocole optimal de Schmiedl et Seifert (2007) dans le texte d'origine et comparer la formule, sauts compris, à `build_protocol_sequence`.
- `verify_c1_liouville_flow` : chaque borne est-elle calculée avec arrondi sortant, ou certaines passent-elles par des flottants ordinaires ou par un échantillonnage ?
- Comparer les tubes certifiés à une intégration indépendante à 50 chiffres (`mpmath`), sur des points que le producteur n'a pas choisis.
- Écrire deux certificats faux qui restent cohérents entre eux.

### I. `WP6`, `prereg/DSDL-PHYS-FRONTIER-01.json`

Code : `experiments/wp6_frontier_physics/frontier_physics_study.py`.

- Évaluer séparément chaque terme des cibles de H1 à H4, puis comparer avec le critère d'arrêt. Une affirmation qu'il retire apparaît-elle encore ailleurs dans le dépôt ?
- H1-B : le paysage préenregistré favorise-t-il par construction le lissage ? Essayer un paysage dont l'échelle grossière trompe.
- H2 : refaire l'estimation de Crooks et Bennett avec un code neuf.
- H3 : vérifier les trois énergies du tore 6 × 6 par une méthode exacte indépendante.

### J. `WP5b`

Code : `experiments/wp5b_thomson_curved_jamming/thomson_curved_jamming.py`.

- Ce lot s'appuie sur le tag `prereg/DSDL-UC-PUBLIC-01`. Lister ce qui, dans le lot, n'y est pas préenregistré.
- La somme des charges vaut 12 pour toute triangulation de la sphère. Dire ce que le calcul apporte en plus de ce théorème, et ce qui est vraiment mesuré.
- L'amplitude de la perturbation est-elle réglée pour ces trois valeurs de N ? Essayer deux autres valeurs de N.
- Comparaison `Delta-LoRA` : refaire avec un autre bruit et d'autres graines.

### K. Compléments `WP2`, `WP4` et `WP12`

- `WP2`, H2 : lister tout ce qui diffère entre les deux bras, y compris la décroissance des poids. Donner au bras de référence une décroissance réglée avec le même soin, puis refaire la comparaison.
- `WP4` : permuter l'ordre des arêtes et des sommets. L'énergie finale change-t-elle après une transformation de jauge suivie d'une permutation ?
- `WP12` : dans les strates S1 à S3, comparer aussi au recuit simulé, pas seulement au réseau de référence. Le rapport le dit-il ?

## 7. Rapport attendu

Un fichier par consigne : `reviews/V2C_VERDICT_<lettre>_<lots>_CLAUDE.md`, sur une branche dédiée, avec :

- modèle exact, machine, date, commit relu ;
- phase 1, puis phase 2, dans cet ordre et sans retouche ;
- écarts au préenregistrement, sous forme de liste, même vide ;
- mutants propres, avec script et sortie ;
- ce qui n'a pas été couvert ;
- un verdict par lot : `Accept`, `Accept with corrections` ou `Reject`.

Si la seconde passe contredit la première, l'écrire en tête. Aucun palier n'est promu : la décision revient à `T0`.
