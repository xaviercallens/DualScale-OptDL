# Seconde passe, consigne C : `WP5`

- Relecteur : Claude Code, modèle `claude-opus-5-6` ; producteur : `agy`.
- Commit relu : tag `v0.2.0-exploratory`, arbre dépouillé selon le §4 des consignes. Le code de `experiments/wp5_public_use_cases/` est identique sur `main` `8146eba` (seuls le rapport et `SHA256SUMS.txt` diffèrent) ; le vérificateur de certificats de `WP4`, utilisé par UC3, a changé depuis le tag.
- Aucun palier n'est promu ; la décision revient à `T0`.

# Phase 1, sans les résultats

## 1.1 Ce que j'ai vu avant de calculer

- L'arbre dépouillé ne cache pas tout. `run_public_use_cases.py` contient en dur le verdict de H1 : exactitude 0,9307, exclusion 1,0000, échec du critère de courbure, 96,87 % pour le bras mono-échelle. `uc1_hf_optdigits_federated.py` contient « h1_uc1_pass=False ». L'aveugle est donc perdu pour UC1.
- L'issue #72 et la mémoire du projet : rien sur les valeurs de `WP5`, sinon 24 tests en échec faute de réseau.
- Je n'ai pas ouvert le rapport, les tests, `results/`, ni les avis antérieurs.

## 1.2 Lecture du code et prédictions, écrites avant toute exécution

**Antériorité.** `prereg/DSDL-UC-PUBLIC-01` est un ancêtre du tag, le JSON n'a pas changé. Préenregistrement à 17:15, résultats à 17:29 le 28 décembre.

**UC1, attaque byzantine.** Le pair 3 envoie −3 fois la moyenne des trois pairs honnêtes. La moyenne simple des quatre vaut donc (3d − 3d)/4 = 0 : le bras de référence n'apprend rien, par construction. Je prédis une exactitude voisine de 10 %, et donc un écart bien supérieur à 0,10 pour n'importe quelle défense. Avec une simple inversion de signe (facteur 1, seul sens de « sign-flip »), la moyenne vaut d/2 et je prédis que la référence dépasse 0,80. Le facteur 3 n'est pas dans le préenregistrement.

**UC1, bras.** Les deux bras byzantins diffèrent par deux choses, le filtre et le cliquet de Shapley. Je prédis que le cliquet sans filtre fait au moins aussi bien : le gain vient du cliquet.

**UC1, données.** Dans les essais sans attaque, le quatrième pair reçoit le même millier d'images que le premier. Le jeu de test ne sert à aucun réglage dans ce code ; les 223 images de validation servent aux poids de Shapley et à la courbure.

**UC2, formule.** Le code attribue à Kuijlaars et Saff (1998) les coefficients −0,55230 et +0,068. À vérifier : il me semble que ce sont des ajustements numériques d'autres auteurs, et que le second vaut 0,0689.

**UC2, seuil de 1e-4.** À N = 5000, il laisse environ 1 230 unités d'énergie. Je prédis qu'une simple spirale de Fibonacci, sans aucune optimisation, le franchit. Le seuil ne distinguerait alors pas un équilibre d'une grille.

**UC2, dérive float32.** À 1,2e7, le pas entre deux float32 vaut 1. Une dérive ≥ 0,1 est acquise d'avance. Le calcul dit « naïf » somme par blocs de 64 ou 256.

**UC2, cols.** La référence part exactement d'un point où la force est nulle : elle ne peut pas bouger, sauf bruit d'arrondi. Je prédis qu'une petite secousse aléatoire suivie de la même descente, sans sonde hessienne, atteint aussi les trois optimums.

**UC2, Yukawa.** Écart au préenregistrement : les graines sont `20261228 + 900 + s`, pas `20261228 + s`. Je prédis un gain de l'homotopie sur la trempe directe, et que le recuit thermique comble une partie de l'écart.

**UC3, certificats à 16 spins.** La borne supérieure est construite à partir de l'état fondamental trouvé par énumération, et `e_best_spin` est calculé sur ce même état. L'égalité `E_gs = E_best` est donc acquise. Seule la borne duale est informative. Dans la version du tag, le vérificateur ne recalcule ni `e_gs_exact`, ni `f_var_upper`, et ne compare pas les sommets des motifs à ceux des arêtes : je prédis qu'un motif fait de boucles fait accepter une borne duale au-dessus du vrai minimum. La version de `main` devrait le rejeter.

**UC3, seuil G14.** 2758 (0,90 × 3064) est comparé à la garantie de Goemans et Williamson, qui est une garantie au pire cas et non leur résultat sur G14. Je prédis qu'un glouton à une passe, sans réseau, dépasse 2758. Le seuil ne montrerait alors rien de propre au réseau.

**UC3, invariance de jauge.** Le contrôle porte sur la perte continue, pas sur la coupe.

**UC3, `Hodge` contre `Standard`.** Le bras `Hodge` reçoit en plus une homotopie et une poussée bistable finale. Je prédis qu'un réseau standard avec la même homotopie réduit nettement l'écart.
