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
