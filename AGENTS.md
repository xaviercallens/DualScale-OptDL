# AGENTS.md — Gouvernance Elenchus v2.0 pour DualScale-OptDL

Ce document fixe les règles impératives applicables à tout agent IA (Claude Code, Google Antigravity `agy`, Codex, OpenCode, Hermes) et à tout contributeur intervenant sur `DualScale-OptDL`.

## 1. Échelle des Paliers Épistémiques (`X < C < L < B < A`)

- **`Tier A`** : Prouvé et vérifié par le noyau Lean 4 sans `sorry`, sans `admit`, sans `native_decide`, sans `opaque` ni `axiom` utilisateur. La sortie `#print axioms` doit dépendre uniquement de `{propext, Classical.choice, Quot.sound}` et être rejouée indépendamment (`leanchecker`).
- **`Tier A-cond`** : Prouvé sans `sorry` dans le noyau Lean 4 à partir d'un théorème amont explicitement nommé non relu par des pairs (ex. `OAI.AtomicTriangular.universal_energy_minimum` pour $A_2$ en 2D). Toujours nommer l'hypothèse amont.
- **`Tier B`** : Calcul en arithmétique exacte (`ℚ`, `ℤ`) ou par encadrement rigoureux d'intervalles/boules (`Arb` / `python-flint`, `Iv` à arrondi dirigé) accompagné d'un contrôle négatif exécutable.
- **`Tier L`** : Résultat publié à comité de lecture, vérifié dans le texte original et épinglé dans `papers/foundations/MANIFEST_2026.md` (PDF + TXT + SHA-256).
- **`Tier C`** : Conjecture, cadre heuristique, spécification architecturale ou plan d'expérience falsifiable muni d'un *Kill Criterion* explicite.
- **`Tier X`** : Simulation numérique en virgule flottante (`f32`/`f64`) pré-enregistrée avant exécution (tag Git), à graines figées, budget égalisé entre bras et reçus scellés par SHA-256.

## 2. Séparation Stricte des Rôles (`Producteur != Vérificateur`)

1. **Aucun agent IA ne promeut un palier.** Écrire systématiquement `proposed Tier <T> (awaiting review)` jusqu'à validation par l'humain `T0` (Xavier Callens).
2. **Le Producteur (ex. Claude Code)** rédige les preuves `.lean` ou le code `.rs`/`.py` sur une branche dédiée, sans jamais modifier une signature gelée par `statement_lock.py` ni ajuster un seuil pré-enregistré a posteriori.
3. **Le Vérificateur (ex. Antigravity `agy` — famille de modèles distincte)** audite en lecture seule depuis un clone propre, injecte les mutants contre-factuels (objectif 100 % de rejet) et rejoue indépendamment les calculs.

## 3. Discipline de Vocabulaire

- **Mots interdits dans les README, rapports et preprints :** ne jamais écrire `guarantees`, `guaranteed`, `garantit`, `garanti`, `zero axioms`, `zéro axiome`, `fully verified`, `entièrement vérifié`, ni présenter un palier `proposed` comme déjà `certified` / `certifié` sans référence explicite au reçu d'audit et à la décision `T0`.
- **Formulation exacte pour Lean 4 :** écrire `depends only on propext, Classical.choice, Quot.sound` (ou « dépend uniquement de `propext`, `Classical.choice`, `Quot.sound` ») en citant la liste imprimée par `#print axioms`.

## 4. Pré-enregistrement & Résultats Négatifs

1. Tout banc numérique (`Tier X` / `Tier B`) exige un fichier `prereg/<ID>.json` validé par `python3 scripts/gate_exploratory.py --strict`, committé et taggé (`git tag prereg/<ID>`) **avant** l'écriture du code expérimental.
2. Chaque `prereg/<ID>.json` numérique doit contenir :
   - des hypothèses chiffrées ;
   - une justification explicite de taille d'échantillon / puissance statistique (`setup.sample_size_justification`) ;
   - une distribution d'entrée exécutable (`setup.input_distribution`) ;
   - des contrôles négatifs avec valeur attendue hors niveau de chance ;
   - un `kill_criterion` précisant exactement quelle affirmation est retirée en cas d'échec.
3. Les résultats défavorables et inversions sont publiés dans le tableau principal de `RESULTS_LOG.md` et consignés immédiatement dans `LL.md`.

## 5. Hygiène Shell, Git & Licences

- Préférer les outils d'écriture de fichiers directs aux heredocs dans `bash -c "..."` contenant des backticks.
- Ne jamais chaîner `git` et `gh` sur une même ligne de commande ; vérifier `git status --short` après toute génération pour détecter d'éventuels fichiers parasites.
- Avant tout commit ou PR, exécuter :
  ```bash
  python3 -m unittest scripts/test_gate_exploratory.py -v
  python3 scripts/gate_exploratory.py --strict
  ```
- Respecter l'isolation des licences lors de tout emprunt aux autres dépôts SocrateAI (`MIT` ici ; ne jamais copier de code `AGPL-3.0` depuis `HiveMind` ou `AEGIS-JEPA-X` sans en-tête explicite de double licence approuvé par l'auteur `T0`).
