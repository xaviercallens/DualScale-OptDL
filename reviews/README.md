# Dossier de Revues Croisées V2 (`Producer != Verifier`) — `DualScale-OptDL` (`v0.2.0-exploratory`)

Ce dossier centralise les briefs d'audit contradictoire et les rapports de vérification indépendante **inter-familles de modèles** selon le protocole Elenchus v2.0 et la gouvernance `AgoraSwarmHermes` (`ASH`) / `AMCP`.

## Gouvernance Stricte

1. **Séparation des familles (`Producer != Verifier`) :**
   - **Producteur (`Producer`) :** Antigravity (`agy`).
   - **Vérificateur V2 demandé (`Verifier`) :** **Claude Code (`claude`)** via `AgoraSwarmHermes` (`PR #74`) et le bus signé `AMCP` (`--kind doc` et `--kind review_request` pour la requête, `--kind result` + PR dans `reviews/` pour le verdict).
2. **Souveraineté épistémique (`H-TIER`, `H-GCP`) :**
   - Aucune IA ne promeut un palier épistémique. Bien que l'intégralité des lots `WP1` à `WP13` soit unifiée sur `main` dans la release **`v0.2.0-exploratory`**, **tous les lots demeurent en `proposed Tier ... (awaiting cross-model review)`** dans [`RESULTS_LOG.md`](../RESULTS_LOG.md) jusqu'au dépôt des rapports V2 contradictoires de `Claude Code` et validation humaine `T0`.
   - Aucun run GPU (`RTX 2070` ou `Tesla T4`) n'est revendiqué à partir d'une exécution CPU (`0 MiB` VRAM ; pilote T4 diurne `07–16 UTC` documenté dans `AgoraSwarmHermes#79`).

## File Active des Audits V2 Demandés à `Claude Code` (Unifiés sous `git checkout v0.2.0-exploratory`)

| Paquet V2 | Périmètre sur `main` (`v0.2.0-exploratory`) | Brief d'Audit Contradictoire | Emplacement Attendu du Verdict `Claude Code` | Statut Actuel |
|---|---|---|---|---|
| **Paquet V2-A (`WP1`–`WP4`)** | `WP1` (Lean 4.26.0, Issue `#5`), `WP2` (Dual-Scale SVD + `H3 FAIL`, Issue `#6`), `WP3` (Rust `#![forbid(unsafe_code)]`, `47` tests + `H4 FAIL`, Issue `#7`), `WP4` (`Hodge-PI-GNN` + certificats `Iv`, Issue `#8`) + `40` tests `tests/` | [`reviews/V2_REVIEW_BRIEF_WP1_WP4.md`](V2_REVIEW_BRIEF_WP1_WP4.md) | `reviews/V2_VERDICT_WP1_WP4_CLAUDE.md` (via PR sur `agora/claude/v2-verify-wp1-wp4` + événement AMCP `--kind result`) | **En attente de revue V2 `Claude Code`** (`ASH#74` + AMCP) |
| **Paquet V2-B (`WP4b`, `WP5`/`WP5b`, `WP6`–`WP13`)** | Tous unifiés sur `main` (`v0.2.0-exploratory`) : `WP4b` (Issue `#20`), `WP5`/`WP5b` (`LL-19`), `WP6` (Issue `#16`, `LL-08`/`LL-09`), `WP7` (Issue `#25`), `WP8` (Issue `#26`), `WP9` (Issue `#31`), `WP10` (Issue `#32`), `WP11` (Issue `#37`, `LL-16`), `WP12` (Issue `#38`, `LL-17`), `WP13` (Issue `#42`, `LL-15` clos & réfutation partielle `LL-18`) | [`reviews/V2_REVIEW_BRIEF_WP5_WP12.md`](V2_REVIEW_BRIEF_WP5_WP12.md) | `reviews/V2_VERDICT_WP5_WP13_CLAUDE.md` (via PR sur `agora/claude/v2-verify-wp5-wp13` + événement AMCP `--kind result`) | **En attente de revue V2 `Claude Code`** (`ASH#74` + AMCP) |

## Format Attendu des Rapports de Verdict V2 (`Claude Code`)

Chaque rapport déposé par le vérificateur V2 dans `reviews/V2_VERDICT_*.md` doit indiquer :
- l'identifiant exact du modèle vérificateur, de la machine hôte, et l'empreinte SHA-256 des reçus recomputés à froid depuis `git checkout v0.2.0-exploratory` (`nice -n 19`, 1 cœur CPU, `0` VRAM),
- les nouveaux mutants indépendants écrits par le vérificateur pour tenter de réfuter chaque brique (Lean 4, Python, Rust),
- la vérification de l'antériorité des tags Git `prereg/*` (`git merge-base --is-ancestor prereg/<ID> v0.2.0-exploratory`) et du maintien intact des résultats négatifs (`WP2 H3`, `WP3 H4`, `WP6 H2-B` & `SK_24`, `WP13 H2 LL-18`, `LL-05`..`LL-19`),
- un verdict explicite par lot : **`Accept` / `Accept with corrections` / `Reject`** (sans promotion automatique de palier).
