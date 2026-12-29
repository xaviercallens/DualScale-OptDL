# Dossier de Revues Croisées V2 (`Producer != Verifier`) — `DualScale-OptDL`

Ce dossier centralise les briefs d'audit contradictoire et les rapports de vérification indépendante **inter-familles de modèles** selon le protocole Elenchus v2.0 et la gouvernance `AgoraSwarmHermes` (`ASH`) / `AMCP`.

## Gouvernance Stricte

1. **Séparation des familles (`Producer != Verifier`) :**
   - **Producteur (`Producer`) :** Antigravity (`agy`).
   - **Vérificateur V2 demandé (`Verifier`) :** **Claude Code (`claude`)** via `AgoraSwarmHermes` (`PR #74`) et le bus signé `AMCP` (`--kind doc` pour la requête, `--kind result` + PR dans `reviews/` pour le verdict).
2. **Souveraineté épistémique (`H-TIER`, `H-GCP`) :**
   - Aucune IA ne promeut un palier épistémique. Tant qu'un rapport V2 contradictoire de `Claude Code` n'a pas été déposé ici et validé par décision humaine `T0`, **tous les lots (`WP1` à `WP12`) demeurent en `proposed Tier ... (awaiting cross-model review)`** dans [`RESULTS_LOG.md`](../RESULTS_LOG.md).
   - Aucun run GPU (`RTX 2070` ou `Tesla T4`) n'est revendiqué à partir d'une exécution CPU (`0 MiB` VRAM).

## File Active des Audits V2 Demandés à `Claude Code`

| Paquet V2 | Périmètre & Commits Cibles | Brief d'Audit Contradictoire | Emplacement Attendu du Verdict `Claude Code` | Statut Actuel |
|---|---|---|---|---|
| **Paquet V2-A (`WP1`–`WP4` sur `main`)** | `main` @ `cf38605` : `WP1` (`PR #1` @ `d73853a`, Issue `#5`), `WP2` (`PR #2` @ `f685580`, Issue `#6`), `WP3` (`PR #3` @ `23e120f`, Issue `#7`), `WP4` (`PR #4` @ `4ca6ce2`, Issue `#8`) + suite inter-couches `PR #19` (`cf38605`) | [`reviews/V2_REVIEW_BRIEF_WP1_WP4.md`](V2_REVIEW_BRIEF_WP1_WP4.md) | `reviews/V2_VERDICT_WP1_WP4_CLAUDE.md` (via PR sur branche `agora/claude/v2-verify-wp1-wp4` + événement AMCP `--kind result`) | **En attente de revue V2 `Claude Code`** (`ASH#74` + AMCP) |
| **Paquet V2-B (`WP5`–`WP12` & suites physiques)** | `WP7` fusionné (`PR #23` @ `68b082b`, Issue `#25`) + PRs ouvertes : `WP5` (`#10`), `WP6` (`#14/#15`, Issue `#16`), `WP4b` (`#17/#18`, Issue `#20`), `WP8` (`#22/#24`, Issue `#26`), `WP9` (`#27/#29`, Issue `#31`), `WP10` (`#28/#30`, Issue `#32`), `WP11` (`#33/#35`, Issue `#37`), `WP12` (`#34/#36`, Issue `#38`) et tests `#9, #11, #12, #13` | [`reviews/V2_REVIEW_BRIEF_WP5_WP12.md`](V2_REVIEW_BRIEF_WP5_WP12.md) | `reviews/V2_VERDICT_WP5_WP12_CLAUDE.md` (via PR sur branche `agora/claude/v2-verify-wp5-wp12` + événement AMCP `--kind result`) | **En attente de revue V2 `Claude Code`** (`ASH#74` + AMCP) |

## Format Attendu des Rapports de Verdict V2 (`Claude Code`)

Chaque rapport déposé par le vérificateur V2 dans `reviews/V2_VERDICT_*.md` doit indiquer :
- l'empreinte SHA-256 exacte des reçus et fichiers recomputés à froid (`nice -n 19`, 1 cœur CPU, `0` VRAM),
- les nouveaux mutants indépendants écrits par le vérificateur pour tenter de réfuter chaque brique (Lean 4, Python, Rust),
- la vérification de l'antériorité des tags `prereg/*` et du maintien intact des résultats négatifs (`WP2 H3`, `WP3 H4`, `WP6 H2-B` & `SK_24`, `LL-08`..`LL-17`),
- les éventuelles corrections de bornes, d'arrondis ou de formulation identifiées,
- un verdict explicite par lot : **`Accept` / `Accept with corrections` / `Reject`** (sans promotion automatique de palier).
