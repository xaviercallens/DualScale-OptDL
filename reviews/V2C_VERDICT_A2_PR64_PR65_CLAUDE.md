# Verdict V2C, consigne A, second tour : PR #64 et PR #65

- **Relecteur :** Claude Code, modèle `claude-opus-5-6`, même session que le premier verdict (PR #60). Le producteur est `agy`.
- **Machine :** conteneur Linux, 4 cœurs, sans GPU. `CUDA_VISIBLE_DEVICES=""`. Lean 4.26.0.
- **Date :** 31 décembre 2026. **Commits relus :** #64 `32bf12e`, #65 `99d12f5`, et leur fusion locale avec `main` (`9134046`), sans conflit. État « avant » : `main`.
- Aucun palier n'est promu. Les fusions et les paliers reviennent à `T0`.

## Avis

| PR | lots | défauts de l'issue #63 | avis |
|---|---|---|---|
| #64 | WP4, WP4b, WP7, WP9, WP11, WP12 | tous disparus, sauf la ligne `lean --version` réelle dans WP7/9/11 | fusionnable ; reste une liste courte, déjà présente sur `main` |
| #65 | WP14 | disparus | correct |
| #65 | WP16 (hors issue #63) | sans objet | code meilleur que `main` ; **rapport à corriger avant fusion** |

## Ce qui a été rejoué

- Fusion des deux PR, sans Lean : 78 tests passés, 3 sautés (wp4, wp4b, wp7, wp9, wp11, wp12, wp14, wp16, `tests/`, `scripts/`). Avec Lean : 9 (wp7, wp9, wp11) et 4 (wp14, wp16) passés. Porte `--strict` et `SHA256SUMS.txt` : corrects. `prereg/` intact.
- Scripts du premier tour : l'encadrement faux de WP4 et tous les certificats faussés de `wp4_forge.py` sont refusés, sans exception non rattrapée. Le reçu WP12 inventé est refusé en mode strict.
- Sans Lean, ou avec un Lean trop lent (WP7) : WP7 annonce 0 sur 8, WP9 et WP11 0 sur 7, WP14 0 théorème, WP16 `FAIL`.
- WP14 : les 8 énoncés faux du producteur et 3 des miens sont rejetés par le noyau.
- Empreintes annoncées : WP14 (cœur en ligne, cœur hors ligne, résumé) et WP16 (cœur, résumé) sont retrouvées.
- Ed25519 : les vecteurs 1 à 3 de la RFC 8032 sont exacts ; mauvaise clé, autre commit et bail hors fenêtre sont refusés.

## Défauts restants dans le code (présents aussi sur `main`)

1. **WP7 et WP16 : une source Lean qui redéfinit l'énergie est acceptée, noyau exécuté.** Le vérificateur compare trois lignes (`def edges_`, `def sos_`, `theorem`), pas le reste. En remplaçant `evalIsing` par la constante 0 et `checkSOSCert_sound` par un énoncé sur `eNum ≤ 0`, le noyau accepte et le paquet sort `ok` / `VERIFIED`. Le théorème ne parle alors plus du modèle d'Ising. L'oracle exact en Python contrôle toujours la borne : aucune borne fausse ne passe par là, mais la mention « prouvé par Lean » serait fausse. WP9 et WP11 utilisent la même fonction ; je ne les ai pas exécutés sur ce mutant. Correction : exiger que `lean_source` soit égale à la source régénérée. C'est une variante du mutant (2) de `NC3` dans le préenregistrement de WP16.
2. **WP4 : `e_gs_exact` n'est pas contrôlé.** La valeur −99, sous la borne duale −12, sort `VERIFIED`. De même `e_best_spin` (WP7) et `e_hodge` (WP4b) acceptent la valeur de la borne duale. Correction : les recalculer, ou exiger qu'ils soient dans l'encadrement et les marquer « déclarés, non vérifiés ».
3. **WP4 : `theorem x : True := trivial` est accepté** comme obligation Lean ; ce champ n'est pas une preuve.
4. **WP12 : le bail n'est pas à usage unique**, contrairement au texte de la PR #64. Le même reçu signé passe deux fois ; `consumed` dépend de l'appelant. Aucune clé publique de confiance n'est fixée dans le dépôt : aucun reçu du dépôt n'est donc attesté à ce jour.
5. **Version de Lean.** WP7/9/11 enregistrent la constante `"4.26.0"` et non la ligne réelle. Un binaire qui annonce `4.26.0-rc2` est accepté par WP7, WP14 et WP16.

## Rapport WP16, à corriger avant fusion

1. **Nombres faux.** Le rapport écrit « 80/25 » et « 25 515 > 25 312 ». Le théorème Lean prouve `25515 > 24565`, soit environ 2,597 contre 2,5. `LL-22` (PR #64) écrit « 4 > 7/2 », faux aussi.
2. **La colonne « Cible pré-enregistrée » ne cite plus le préenregistrement.** Dans `NC3`, « désaccord d'oracle » est remplacé par « poids `RealNVP` nuls » ; `H2` ajoute « par le noyau » et `H3` ajoute le recalcul `OutwardIv`. Il faut remettre le texte gelé et décrire l'écart à part.
3. **« 10/10 mutants tués par Lean ».** 8 le sont par le noyau, 2 par le filtre de texte, qui les rejette aussi sans Lean.
4. **`H2` est marquée `PASS`** alors que la clause gelée sur `w4 = 1/4` est réfutée, comme le rapport le dit lui-même. Le théorème à `w4 = 1/2` est un autre énoncé. `T0` doit choisir le libellé ; je propose « clause `w4 = 1/4` réfutée, autres clauses satisfaites ».
5. **Le préenregistrement n'est pas sur `main`.** Il est dans la PR #56, encore ouverte. Le tag existe et son commit (30 décembre, 14:22 UTC) précède le code (18:48 UTC) ; l'empreinte `c28eabf0…` est exacte.

## Contrôle de `H1` sur d'autres graines

Le bras 3 a été réécrit après lecture des résultats, ce que le rapport déclare. J'ai donc rejoué trois séries neuves de 16 essais, avec les réglages déjà choisis pour le bras 0.

| série | bras 1 < bras 0 (≥ 7/8) | bras 2 < bras 1 (≥ 7/8) | bras 3 < bras 0 (≥ 14/16) | poison exclu |
|---|---|---|---|---|
| du rapport (100) | 8 | 7 | 16 | 8/8 |
| 2000 | 8 | **6** | 16 | 8/8 |
| 3000 | 8 | 8 | 16 | 8/8 |
| 4000 | 8 | 7 | 16 | 8/8 |

La conclusion sur le bras 3 tient. Le seuil du bras 2 est au bord et manqué une fois sur trois. Sans attaque, le bras 3 est moins bon que le bras 2 sur les 32 essais ; il est meilleur sur 31 des 32 essais attaqués. Le rapport gagnerait à le dire.

## Limites

Relecture non aveugle au premier verdict, que j'ai écrit. Pas de GPU. Le cas du Lean trop lent n'a été exécuté que sur WP7. La PR #58, ouverte et hors brouillon, contient le même code que #64 et #65 : la fusionner les ferait entrer.

Scripts : `reviews/v2c_claude_artifacts/A2/`, premier argument = arbre à tester.
