# Verdict V2C, troisième tour : PR #70 et PR #58, relues après fusion

- **Relecteur :** Claude Code, modèle `claude-opus-5-6`. Le producteur est `agy`. Rédigé avec assistance IA.
- **Machine :** conteneur Linux, 4 cœurs, sans GPU, Lean 4.26.0. **Date :** 2 janvier 2027.
- **Commit relu :** `main` `2c86684` (tag `v0.3.0-exploratory`). État « avant » : `7032d1f`.
- Relecture non aveugle : les verdicts précédents étaient connus. Aucun palier n'est promu. Les deux PR ont été fusionnées avant cette relecture.

## Avis

| PR | objet | avis |
|---|---|---|
| #70 | WP7, WP9, WP11, WP12, WP13 | `Accept` ; petites réserves au §2 |
| #70 | WP4, WP4b | `Accept with corrections` : deux énergies déclarées ne sont pas recalculées, le texte dit le contraire |
| #58 | `Iv::width`, portes, préenregistrements | `Accept` |
| #58 | brief externe, synthèse G4, `ROADMAP.md` | **à corriger avant tout envoi externe ou dépôt Zenodo** (§3) |

## 1. Ce qui tient

- **Tests.** Empreintes, porte `--strict`, porte G4, suites Rust, Python et Lean : aucun échec. WP5 reste partiel ici : 24 tests demandent des téléchargements bloqués dans ce conteneur.
- **Préenregistrements.** Les 17 fichiers sont identiques à leur version taguée ; les 17 tags sont des ancêtres de `main`.
- **Anciens mutants.** Les faux certificats de WP4, la source Lean `evalIsing := 0` (WP7 et WP16, avec noyau), le rejeu du reçu WP12 et le bail sans bornes sont refusés. Les mutants M1 à M5 de WP13 font échouer les tests ; M4 (compteur toujours nul) échoue aussi quand on retire la comparaison d'empreinte.
- **WP13, auto-interaction.** Le gradient de cellule avec images propres suit les différences finies à 1e-9 près. Les taux à départs identiques publiés viennent de ma relecture précédente, faite **sans** auto-interaction. Je les ai refaits avec : 0,05 et 0,00 pour H1, 0,65 et 0,50 pour N = 37. Ils sont inchangés.
- **`Iv::width`.** Retirer l'arrondi sortant fait échouer le nouveau test.
- **WP15.** Le résumé `4aea72fb…` est retrouvé.

## 2. Réserves sur le code (PR #70)

1. **WP4 : `e_best_spin` n'est jamais recalculé**, et `e_gs_exact` ne l'est que pour N ≤ 20. Une valeur fausse placée dans l'encadrement sort `VERIFIED` : `e_best_spin` à N = 12 et 24, `e_gs_exact` à N = 24. H3 va jusqu'à N = 24. Le dossier de clôture dit « N ≤ 20 » ; `README.md` et `RESULTS_LOG.md` disent « recalcul exact » sans cette limite.
2. **WP4b : `e_gs_exact` n'est pas contrôlé.** La valeur de la borne duale, ou la vraie plus 0,5, sort `ok`. L'encadrement lui-même reste juste.
3. **WP13 : `verify_wp13_receipt` accepte des valeurs non finies** (`NaN` dans `b_mat`, `target_area`, `u_ds`, `gauge_q`, `joules`) et un `u_ds` annoncé qui ne correspond pas à `b_mat`. Les six reçus de NC4 sont bien refusés.
4. **WP12 : l'usage unique vaut en mémoire seulement.** `consumed` est écrit dans le dictionnaire de l'appelant ; si l'appelant ne l'enregistre pas, un autre processus accepte le même reçu. À écrire dans la docstring. Un `exec_utc` inférieur à 86 400 échappe au contrôle de l'heure.
5. **WP13, rapport §2.2 :** le taux de 0,35 à positions uniformes date du code sans auto-interaction. Avec elle, il vaut 0,40.

## 3. Textes de clôture (PR #58)

### 3.1 Le plus important : quatre défaites contre le recuit ne sont pas publiées

Le brief, la synthèse, la feuille de route et `RESULTS_LOG.md` annoncent que WP15 dépasse 110 balayages de recuit de +6,06 à maille 8. C'est exact. Mais l'étude compare cinq familles de graphes, et **le recuit gagne sur les quatre autres**. Seule celle de degré 8 est publiée. Moyennes sur 16 instances (`wp15_recuit.py`) ; un écart positif est favorable à WP15 :

| famille | recuit − WP15 | erreur standard | WP15 meilleur |
|---|---|---|---|
| tore 2D, N = 256 | −2,31 | 1,02 | 5/16 |
| tore 3D, N = 512 | −4,34 | 2,31 | 5/16 |
| cubique à plaquettes, N = 256 | −5,34 | 1,15 | 3/16 |
| degré 8, maille 6, N = 512 | −8,91 | 2,89 | 4/16 |
| cubique, maille 8, N = 256 | **+6,06** | 1,41 | 13/16 |

Ces moyennes sont déjà dans la sortie de `run_wp15_ihara_tap_study` ; elles n'ont pas été recopiées. Le préenregistrement ne fixait pas de seuil contre le recuit sur les trois premières familles : ce n'est pas un échec d'hypothèse, c'est une omission.

**L'avantage à maille 8 dépend du budget du recuit.** Avec 220 balayages, l'écart tombe à +0,41 (8/16) ; avec 440, le recuit passe devant (−0,59) ; avec 1 100, il mène de 2,97 (3/16). Sur ce processeur, 110 balayages prennent environ trois fois le temps du réseau (15 ms contre 5 ms). Le gain réel est donc une vitesse à faible budget, pas une meilleure énergie.

À corriger :
- publier le tableau des cinq familles et la sensibilité au budget ;
- brief, question 4 : retirer « graphes clairsemés structurés » des points où le réseau a un intérêt mesuré contre le recuit ;
- brief, §1 : « maille 8 (N ≤ 512) » devient N = 256 ;
- « +36,23 réduit de 73,11 % à +8,91 » mélange deux séries. 73,11 % part de 33,125 (étude WP15), pas de 36,23 (étude WP12). `RESULTS_LOG.md` donne déjà le bon départ.

### 3.2 La feuille de route efface l'écart au plan

La version 2.0 remplace le plan v1.3 et marque les phases « COMPLÉTÉ ». Plusieurs critères du plan n'ont pas été remplis et ne sont plus visibles :

| Plan v1.3 | Réalisé |
|---|---|
| WP2 : quatre bras sur `Qwen2.5-Coder-1.5B`, RTX 2070, Joules mesurés, budget Joules égal | maquette 16 × 16 sur processeur ; aucun Joule GPU mesuré. Le texte écrit pourtant « Fermeture complète des ablations §4.1 » |
| WP3 : 40 configurations appariées, test de McNemar | 24 graines |
| P0.2 : `statement_lock.py` et `leanchecker` dans la porte | absents de `scripts/` |
| Porte G1 : décision `T0`, puis envoi aux relecteurs externes (Porte 1) | non fait, non mentionné |

Demande : une courte section « Écarts au plan v1.3 », et « clôture exploratoire sur maquettes » au lieu de « COMPLÉTÉ » pour la phase 2.

### 3.3 Couverture de la relecture

Le dossier de clôture ne dit pas ce qui reste à relire. Selon `V2C_CONSIGNES_SECONDE_PASSE.md`, seules les consignes A (correctifs) et B (WP13) ont été faites. Restent C à K : WP5, WP1, WP4b, WP7/9/11, WP10, WP8, WP6, WP5b, et les compléments WP2/4/12. WP6, WP8 et WP10 n'ont été acceptés que sur rejeu des tests ; les cas publics de WP5 n'avaient pas été rejoués en première passe.

### 3.4 Petites incohérences

- `ROADMAP.md` §3 : « 14/14 mutants rejetés par le noyau ». Huit le sont par le noyau ; les six autres sont des attaques de forme. `README.md` le dit correctement.
- `ROADMAP.md` §3 : « coquille de prose » pour `w4 = 1/4`. Ailleurs, la clause est dite réfutée. Garder « réfutée ».
- `ROADMAP.md` : la porte G4 est annoncée avec 10 mutants, le reste du dépôt dit 12.
- 929/1080 est appelé « plancher », alors que la mesure (0,855226) est au-dessous. C'est une limite à haute résolution.
- WP14 et WP15 n'ont pas de rapport dans leur dossier : leurs nombres ne se retrouvent qu'en relançant le code.

## 4. Limites

Les mutants Lean n'ont été relancés que sur WP7 et WP16 ; WP9 et WP11 partagent le même vérificateur. Aucun GPU. Les contenus de C à K ne sont pas jugés ici. Le budget de recuit au-delà de 110 balayages est un essai de sensibilité ajouté par le relecteur, hors préenregistrement.

Scripts : `reviews/v2c_claude_artifacts/A3/`, premier argument = arbre à tester.
