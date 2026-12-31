# Seconde passe, consigne B : `WP13`

- Relecteur : Claude Code, modèle `claude-opus-5-6`, session neuve ; producteur : `agy`.
- Machine : conteneur Linux dans le cloud, CPU seul, un cœur, `nice -n 19`, `CUDA_VISIBLE_DEVICES=""`. Date : 31 décembre 2026.
- Commit relu : tag `v0.2.0-exploratory`, arbre dépouillé selon le §4 des consignes.
- Aucun palier n'est promu ; la décision revient à `T0`.

# Phase 1, sans les résultats

## 1.1 Ce que j'ai vu avant de calculer

- Les consignes, qui orientent vers les départs de H1/H2, le mot « spontaneously », les mutants de NC4 et le travailleur 0 de H3. Leur tableau dit que le lot a été accepté sur simple rejeu.
- Dans le code, la chaîne `PARTIAL_REFUTED_COHERENT_ELASTIC_STRAIN` et le champ `n35_coherent_strained_zero_defect_rate`. Ils annoncent que H2 a échoué parce que N = 35 atteint zéro défaut.
- La mémoire du projet, chargée d'office : aucun chiffre sur `WP13`. L'existence d'une note de constats sur `WP13` m'est apparue dans une liste de fichiers ; je ne l'ai pas ouverte.
- Je n'ai ouvert ni les PR #51, #60 et #66, ni les rapports, ni les tests, ni les journaux.

## 1.2 Lecture du code et prédictions, écrites avant toute exécution

**H1 et H2, départs.** `_run_variable_cell_protocol` donne deux départs à chaque bras. Le bras à cellule variable reçoit la boîte cisaillée, puis `_loeschian_seed_cell` : pour N = 36 et N = 37, c'est la cellule A2 exacte, peuplée du cristal A2 exact, bruité de ±0,055 en coordonnées fractionnaires. Le bras à cellule fixe reçoit la boîte cisaillée et sa transposée. Un seul bras reçoit donc la réponse.
- Si l'énoncé est vrai : le bras variable réussit encore quand on lui retire ce second départ.
- S'il est faux : le bras variable réussit quand même, car le second départ suffit. Je prédis que le taux d'échec de H1 montera nettement sans lui.

**H1, bras de référence.** Une cellule fixe cisaillée ne contient en général aucun cristal A2 non déformé. Le critère d'excès d'énergie de 1,5e-3 peut alors être dépassé quelle que soit la qualité de l'optimiseur. Je prédis un taux d'échec proche de 1, sans rapport avec un piégeage.

**H2, N = 37.** « Spontaneously » n'est pas permis par le code, puisque la cellule (3,4) est fournie. Je prédis une forte baisse du taux sans ce départ.

**H2, N = 35.** Le départ construit prend le couple le plus proche de 35 ; à égalité entre 36 et 37, il retient (3,4), donc la forme de cellule de N = 37, avec une grille 7 × 5. Le critère compte des voisins dans la fenêtre 0,55–1,32 ; un cristal déformé peut avoir six voisins partout. Je prédis des cas à zéro défaut, donc le déclenchement du critère d'arrêt.

**H3.** Le bras `consensus` reçoit les poids de Shapley, calculés sur les données de validation qui servent aussi à la note finale, et la compression E8. `anchor0` et `unaligned` ont des poids uniformes. Je prédis que `anchor0` avec les poids de Shapley réussira presque aussi bien, et que `consensus` à poids uniformes échouera souvent : l'effet viendrait des poids, pas de l'ancre médoïde.

**NC1.** `U_DS >= 4` est une identité (moyennes arithmétique et géométrique) ; le contrôle ne peut pas échouer. La conservation de l'énergie, elle, teste bien la réduction.

**NC2.** Le code ajoute lui-même un cisaillement de 1,45 à la base avant la descente. Je prédis que la valeur dépasse 5,5 dès l'état initial, donc sans dérive.

**NC3.** Le rapport « homogène » compare deux normes, ce n'est pas un rapport de barrière. La dérive par permutation teste bien le code.

**NC4.** Quatre des six mutants comparent des constantes écrites sur place (`abs(1.01 - 1.0) > 1e-6`, `3.95 < 4.0`, `651 > CELL_BUDGET`, `2I` contre `I`). Deux passent par une fonction du lot : le déterminant négatif et le compteur à zéro joule. Le résultat 6/6 est acquis d'avance pour quatre d'entre eux.

## 1.3 Valeurs obtenues

Scripts et sorties : `reviews/V2C_B_WP13/`. Le rejeu donne la somme `summary_sha256 = 336db4e2…dc1a6` (`replay_v0.2.0.json`).

### H1 et H2, départs par bras

| Bras | Départ 1 | Départ 2 | Budget |
|---|---|---|---|
| Cellule fixe | boîte cisaillée, grille 6 × 6 décalée bruitée | même boîte, coordonnées échangées | 650 |
| Cellule variable, N = 36 et 37 | le même, base réduite | **cellule A2 exacte et cristal exact**, bruit ±0,055 | 650 |
| Cellule variable, N = 35 | le même, base réduite | cellule de forme (3,4) et grille 7 × 5 bruitée | 650 |

« Départs identiques » veut dire ci-dessous : les deux départs de la cellule fixe, donnés aussi à la cellule variable, base réduite. Vingt essais par case, graines du lot.

| Mesure | Seuil du préenregistrement | Départs du lot | Départs identiques, tirage du code | Départs identiques, tirage préenregistré | Idem, positions uniformes |
|---|---|---|---|---|---|
| H1, échec cellule fixe | ≥ 0,85 | 1,00 | 1,00 | 1,00 | 0,90 |
| H1, échec cellule variable | ≤ 0,15 | 0,00 | 0,05 | 0,00 | **0,35** |
| H2, N = 37 sans défaut | ≥ 0,80 | 1,00 | **0,65** | **0,50** | **0,15** |
| H2, N = 35 avec ≥ 2 défauts | 1,00 | **0,10** | **0,85** | **0,80** | **0,50** |
| H2, écart d'énergie 35 − 37 | ≥ 0,0025 | **0,000293** | **0,0018** | **0,0012** | **−0,0008** |

En gras : seuil manqué. Le préenregistrement ne dit rien des positions initiales ; la dernière colonne est donc un essai de sensibilité, pas une exigence.

- **H1, ma prédiction était fausse pour l'essentiel.** Je prévoyais une nette hausse des échecs sans le départ cristallin. Avec la grille du lot, il n'y en a presque pas. L'effet « cellule variable contre cellule fixe » survit à des départs identiques. Il dépend cependant de la grille 6 × 6 décalée, qui a déjà la topologie d'un cristal pour N = 36 : avec des positions uniformes, l'échec atteint 0,35, valeur où le critère d'arrêt (« below 0.35 ») se déclenche.
- **H1, le bras de référence ne mesure pas un piégeage.** Parmi tous les réseaux de 36 points contenus dans la boîte fixe, le meilleur dépasse déjà l'énergie A2 de plus de 1,5e-3 dans 20 boîtes sur 20 (tirage du code, excès minimal 0,064) et 19 sur 20 (tirage préenregistré). Cette borne ne couvre que les réseaux. Dans le lot, 65 % des essais à cellule fixe n'ont aucun défaut et sont pourtant comptés comme piégés. Le taux de 1,00 vient surtout de la géométrie de la boîte.
- **H2, « spontaneously » n'est pas soutenu.** Sans la cellule (3,4) fournie, N = 37 passe sous le seuil de 0,80 dans les trois tirages.
- **H2, le critère d'arrêt est déclenché.** N = 35 atteint zéro défaut dans 18 essais sur 20, avec `U_DS` ≤ 4,62.
- **H2, l'explication par une « déformation élastique cohérente » est fausse.** La cellule 5e₁ × 7e₂ contient exactement 35 points du réseau A2 non déformé, avec `U_DS` = 4,2229, zéro défaut et un excès d'énergie de l'ordre de 1e-14 (`extra.json`). Les 18 essais sans défaut ont un excès nul ou très légèrement négatif : ce sont des cristaux A2 sans déformation. L'absence de solution de a² + ab + b² = 35 interdit seulement une supercellule équilatérale. L'écart moyen de 0,000293 vient des deux essais restés avec 4 et 6 défauts.

### Un défaut de l'énergie, absent de mes prédictions

`yukawa_cell_energy_grad` ne somme que les paires i < j. L'interaction d'une particule avec ses propres images manque dès qu'un vecteur de la cellule est plus court que la coupure de 4,8. Pour le même cristal A2, la cellule 4 × 9 donne ainsi −2,3e-5 par particule, et la cellule 1 × 35, hors garde, −0,146. L'effet est petit sur les résultats du lot, mais il favorise les cellules allongées et explique les excès négatifs.

### H3

Taux d'échec (MSE > 0,25) sur les vingt essais attaqués. Ancre et poids sont séparés.

| Attaque | médoïde + Shapley (lot, avec E8) | ancre 0 + Shapley (avec E8) | médoïde + uniforme | ancre 0 + uniforme (lot) |
|---|---|---|---|---|
| Signe, travailleur 0 (lot) | 0/20 | 4/20 | 12/20 | 20/20 |
| Signe, travailleur 5, énergie 3,2 ou 1,0 | 0/20 | 0/20 | 10/20 | 10/20 |
| Bruit pur, travailleur 5 | 0/20 | 0/20 | 4/20 | 4/20 |
| Échelle × 3, travailleur 5 | 0/20 | 0/20 | 0/20 | 0/20 |
| Autre cible, travailleur 5 | 0/20 | 0/20 | 1/20 | 1/20 |
| Cible × 0,6, travailleur 5 | 0/20 | 0/20 | 0/20 | 0/20 |
| Trois complices, signe | 0/20 | 0/20 | 20/20 | 20/20 |
| Cinq complices, même fausse cible | 0/20 | 0/20 | 20/20 | 20/20 |

- Les seuils préenregistrés de H3 sont atteints : barrière 7,64, échec d'ancre 0 à 1,00, échec du consensus à 0,00, poids ≤ 0,02 dans 20 essais sur 20, dérive 8,7e-16.
- Ma prédiction se confirme en grande partie : les poids de Shapley font l'essentiel. L'ancre médoïde n'apporte un gain que si le travailleur corrompu est l'ancre (4/20 contre 0/20). Le lot ne sépare pas ces deux effets.
- Les poids sont calculés sur le jeu qui sert à la note. Sur un jeu neuf de 2 000 points, les erreurs moyennes sont presque identiques (0,109 contre 0,109) : pas de surapprentissage visible. Mais `consensus` reçoit des données propres que `anchor0` ne reçoit pas.
- Attaque discrète (cible × 0,6) : le poids du travailleur corrompu ne descend sous 0,02 que dans 5 essais sur 20. L'erreur finale reste basse.

### Contrôles négatifs

- **NC1** : conforme. La borne à 4 est une identité ; la conservation de l'énergie est un vrai contrôle, il a détecté mon mutant M2.
- **NC2** : la moyenne de `U_DS` vaut 5,56 au tirage, 13,42 après le cisaillement de 1,45 ajouté par le code, puis 10,94 après la descente. Sans cet ajout, la descente sans réduction finit à 4,64, sous le seuil de 5,5. La descente réduit donc le cisaillement au lieu de le créer : le contrôle ne montre pas la dérive annoncée.
- **NC3** : dérive conforme. Le « rapport de barrière » de l'essaim homogène est un rapport de normes.
- **NC4** : quatre mutants sur six comparent des constantes. Le lot n'a aucun vérificateur d'aire, de budget ou de transformation orthogonale. Le 6/6 ne contrôle que le déterminant négatif et le compteur nul.

## 1.4 Mutants propres (`mutants.py`)

| Mutant | NC4 | Trace dans le résumé |
|---|---|---|
| M1 : aire non conservée | 6/6 | `max_area_drift` 0,064, H1 variable à 1,00 |
| M2 : réduction sans suivi des positions | 6/6 | NC1 énergie 12,4, N = 37 à 0,25 |
| M3 : budget dépassé de 200 | 6/6 | `max_evals_used` 850 |
| M4 : compteur de défauts toujours nul | 6/6 | N = 35 passe à 1,00 sans défaut |
| M5 : départ construit sans bruit, réponse exacte | 6/6 | **aucune alerte** ; H1 et N = 37 inchangés |

NC4 répond 6/6 aux cinq, y compris quand l'aire dérive et quand le budget est dépassé, deux cas qu'il dit couvrir. La phase 2 dira si les tests du producteur les arrêtent.

## 1.5 Écarts au préenregistrement

1. `alpha` tiré dans [1,26 ; 1,52] au lieu de [1,18 ; 1,48].
2. `gamma` tiré dans [0,35 ; 0,65] avec signe aléatoire au lieu de [0,28 ; 0,62].
3. Coupure de 4,8 (`TORUS_RC` de `WP10`) au lieu de 4,6.
4. `U_DS` initial annoncé dans [5,4 ; 9,5] : 13 boîtes sur 20 seulement y sont (étendue 4,72 à 5,98). Avec le tirage préenregistré, 7 sur 20 : le préenregistrement se contredit.
5. Second départ cristallin du bras variable : non déclaré.
6. Grille initiale et bruit de ±0,06 : non déclarés.
7. NC2 : cisaillement ajouté de 1,45 non déclaré.
8. NC3 : essaim homogène mesuré par un rapport de normes.

Antériorité : le tag est un ancêtre de `v0.2.0-exploratory` et le fichier n'a pas changé. Le tag est léger, sans date propre. Le commit scellé (21 h 53 UTC) précède de 19 minutes celui du code ; le champ `declared` indique 21 h 55, après le commit qui le contient.

# Phase 2, avec les résultats

Ouverts après le commit de la phase 1 (`b17a800`) : le rapport du lot, ses tests, `README.md`, `RESULTS_LOG.md`, `LL.md`, le verdict de la PR #51, le code de `WP14`, et la note de constats. Les valeurs de la phase 1 n'ont pas été modifiées. `gagnant.py` et l'essai des tests du producteur sur les mutants ont été ajoutés en phase 2.

## 2.1 Verdict

**La seconde passe contredit la première.** La PR #51 donne `Accept` à `WP13`, sur rejeu des tests et sans mutant.

| Objet | Avis | Raison |
|---|---|---|
| H1 | `Accept with corrections` | Les seuils tiennent avec des départs identiques ; le bras de référence est mal interprété |
| H2 | `Reject` | Critère d'arrêt déclenché et non signalé, explication fausse, « spontaneously » non soutenu |
| H3 | `Accept with corrections` | Les seuils tiennent ; l'effet est attribué à la mauvaise cause |
| NC2, NC4 | `Reject` comme contrôles | NC2 ajoute le cisaillement qu'il mesure ; NC4 compare surtout des constantes |
| **Lot `WP13`** | **`Reject`** dans sa rédaction actuelle | Le critère d'arrêt préenregistré dit « Kill WP13 claim » si N = 35 atteint zéro défaut |

Le critère d'arrêt vise le lot entier, pas seulement H2. `T0` peut décider de garder H1 et H3 malgré cette clause ; ce serait un écart au préenregistrement, à écrire comme tel. Aucun palier n'est promu.

## 2.2 Comparaison avec le rapport

1. **Nombres reproduits.** Toutes les valeurs du tableau du rapport se retrouvent à l'arrondi près.
2. **Empreinte non reproduite.** J'obtiens `336db4e2…`, le rapport annonce `97bd92e3…`. Le résumé haché contient des résidus non arrondis (`max_area_drift` : 4,26e-14 ici, 2,49e-14 dans le rapport). L'empreinte dépend donc de la machine. Le test vérifie seulement qu'elle compte 64 caractères.
3. **Critère d'arrêt passé sous silence.** Le rapport écrit `PARTIAL / REFUTED` et ne dit pas que la clause d'arrêt du préenregistrement est remplie.
4. **Second départ non déclaré.** Le rapport ne dit pas que le bras variable reçoit le cristal cible. Ce départ gagne 4 essais sur 20 pour N = 36, 19 pour N = 37 et 19 pour N = 35 (`gagnant.json`). Le « finds on 20/20 trials » de N = 37 décrit donc surtout la conservation d'un cristal fourni.
5. **`LL-18` est faux.** Le rapport et `LL.md` attribuent 0,000293 à une déformation homogène d'un cristal 5 × 7, avec `U_DS` ≈ 4,4703. Les 18 cristaux sans défaut ont une énergie de déformation nulle. L'écart vient en entier des deux essais défectueux. `WP14` utilise d'ailleurs un sous-réseau de déterminant 35 et compte séparément la cellule équilatérale : il contient déjà la bonne lecture, mais `LL-18`, `README.md` et `RESULTS_LOG.md` n'ont pas été corrigés.
6. **Seuil modifié dans le rapport.** La dérive de H3 est annoncée avec un seuil de 1e-11 ; le préenregistrement de H3 dit 1e-12. La valeur mesurée respecte les deux.
7. **Écarts de tirage et de coupure** (§1.5, points 1 à 3) : absents du rapport, qui n'en déclare aucun.
8. **`WP14` importe `yukawa_cell_energy_grad` et `_relax_cell`.** L'auto-interaction manquante le concerne donc aussi. Son code suit un écart nommé `n29_selfwrap_exact_diff` : le problème y semble connu pour N = 29. Je n'ai pas relu `WP14`.

La note de constats du projet signalait trois points : le second départ, les tirages, les quatre constantes de NC4. La phase 1 les avait trouvés tous les trois. Elle ajoute l'absence de déformation à N = 35, l'effet des départs, l'inaccessibilité de l'énergie A2 en cellule fixe, NC2, l'auto-interaction et la séparation ancre/poids de H3.

## 2.3 Les tests du producteur face à mes mutants

| Mutant | Tests du producteur |
|---|---|
| M1 aire | refusé (`max_area_drift`) |
| M2 réduction | refusé (NC1 et N = 37) |
| M3 budget | refusé (`max_evals_used`) |
| M4 compteur de défauts toujours nul | **accepté, 2 tests sur 2** |
| M5 départ exact sans bruit | refusé, mais pour une mauvaise raison |

- M4 : aucun contrôle ne vérifie que le compteur sait trouver un défaut. Les taux « sans défaut » de H1 et H2 reposent sur ce compteur.
- M5 : le test exige une énergie de N = 35 strictement supérieure à celle de N = 37. Un optimiseur parfait, qui trouverait le cristal exact aux 20 essais, ferait échouer ce test. Le test fige l'interprétation fausse.

## 2.4 Corrections demandées

1. Écrire dans le rapport que le critère d'arrêt est déclenché, et soumettre la suite à `T0`.
2. Retirer « coherent elastic strain » de `LL-18`, du rapport, de `README.md`, de `RESULTS_LOG.md` et de `experiments/README.md`. Dire que 35 points forment un cristal A2 exact dans une cellule non équilatérale. Laisser le préenregistrement intact.
3. Déclarer le second départ. Donner les taux avec départs identiques. Retirer « spontaneously » et « finds » pour N = 37.
4. H1 : dire que l'énergie A2 est hors d'atteinte pour les réseaux dans la plupart des boîtes fixes, et donner le taux de défauts à part (35 %).
5. H3 : ajouter les bras « ancre 0 + Shapley » et « médoïde + uniforme », ou attribuer l'effet aux poids.
6. NC4 : faire passer les six objets corrompus par un vrai vérificateur. NC2 : retirer le cisaillement ajouté, ou retirer la conclusion.
7. Ajouter un test du compteur sur un cristal où l'on crée une lacune. Remplacer l'inégalité stricte e₃₅ > e₃₇.
8. Ajouter l'auto-interaction, ou refuser les cellules dont un vecteur est plus court que la coupure.
9. Hacher un résumé arrondi, et comparer l'empreinte dans le test.
10. Déclarer les écarts du §1.5.

## 2.5 Non couvert

- `WP14`, hormis la lecture citée plus haut ; ses résultats ne sont pas rejugés ici.
- H1 et H2 avec la coupure préenregistrée de 4,6, et avec des graines neuves hors des trois tirages essayés.
- L'accessibilité de l'énergie A2 en cellule fixe pour des configurations qui ne sont pas des réseaux.
- H3 : au-delà de 20 essais par attaque, d'autres dimensions, d'autres rangs.
- L'antériorité publiée des cellules à 35 points.

# Décision de `T0`, ajoutée après le verdict

Le 31 décembre 2026, Xavier Callens (`T0`) a choisi de **retirer H2 seulement**. H1 et H3 restent proposés, après corrections.
C'est un écart au critère d'arrêt préenregistré, qui vise le lot entier (« Kill WP13 claim »). Le rapport du lot doit l'écrire. Le verdict ci-dessus n'est pas modifié, et aucun palier n'est promu.
