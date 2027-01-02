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

## 1.3 Valeurs obtenues

Script : `reviews/v2c_claude_artifacts/C/wp5_independant.py`, committé avant l'exécution sur les données réelles. Sorties : `resultats_donnees_reelles.jsonl`, même dossier. Données réelles : PC Windows 11, Intel i5-10400F, Python 3.11.9, numpy 2.4.6. Parties sans réseau : aussi dans un conteneur Linux, Python 3.13, numpy 2.5.3. CPU seul.

**Données.** Les 23 fichiers sont en ligne, tailles et empreintes conformes (chargeur du lot, téléchargement séparé et `Get-FileHash`). Aucune source disparue ni modifiée. Téléchargement public, aucun jeton n'était défini.

| Prédiction | Obtenu | |
|---|---|---|
| Byzantin ×3 : la moyenne simple n'apprend rien | 9,90 %, contre 9,87 % sans aucun apprentissage | confirmé |
| Byzantin ×1 : la moyenne simple dépasse 80 % | 94,2 % | confirmé |
| Le cliquet sans filtre fait au moins aussi bien | 96,9 % contre 93,8 % avec filtre | confirmé |
| Fibonacci passe le seuil de 1e-4 | 6,5e-5 | confirmé ; il échoue en revanche au critère de force (3,0e-3) |
| Une secousse suffit à quitter les cols | 20/20, 20/20 et 19/20 ; points aléatoires : 60/60 | confirmé |
| Yukawa : gain de l'homotopie | aucun gain mesurable, signe variable selon la machine et les graines | **infirmé** |
| Le tag accepte une borne duale fausse | oui, 10/10 ; `main` la rejette 10/10 | confirmé |
| Un glouton à une passe dépasse 2758 | minimum 2848 sur 20 essais | confirmé |
| L'homotopie réduit l'écart entre réseaux | BCQS/36 : écart annulé et inversé ; G14 : 2967 → 2976, `Hodge` 2988 | confirmé sur BCQS/36, en partie sur G14 |

**Yukawa, `H2-UC2` partie 2C.** Énergie moyenne, 12 graines, plus bas est mieux :

| Graines | Machine | Trempe directe | Homotopie | Homotopie gagne |
|---|---|---:|---:|---:|
| du code (`+900`) | Linux | 57,913080 | 57,912886 | 4/12 |
| du code (`+900`) | Windows | 57,912965 | 57,915252 | 5/12 |
| du préenregistrement | Linux | 57,914180 | 57,916043 | 7/12 |
| du préenregistrement | Windows | 57,913184 | 57,916043 | 7/12 |
| 120 graines nouvelles | Linux | écart moyen −0,0004 ± 0,0024 | | 65/120 |

# Phase 2, avec les résultats

Limite : le message qui rapportait les sorties du PC contenait aussi l'écart avec le rapport du lot. Les prédictions (§1.2) et le script étaient committés avant ; les valeurs du §1.3 ont été recopiées après.

## 2.1 Avis

**`WP5` : `Accept with corrections`, dont une bloquante : le `PASS` de `H2-UC2` n'est pas reproduit et doit être retiré.**

| Partie | Avis |
|---|---|
| UC1 optdigits | `Accept with corrections` |
| UC2 2A, N = 5000 | `Accept with corrections` (attribution de la formule) |
| UC2 2B, cols | `Accept with corrections` (portée) |
| **UC2 2C, Yukawa** | **`Reject`** |
| UC3 certificats, 16 spins | `Accept with corrections` |
| UC3 BCQS/36 et G14 | `Accept with corrections` (portée) |

Cet avis contredit la première passe (`V2_VERDICT_WP5_WP13_CLAUDE.md`, « Accept, replayed tests pass »). Les consignes de seconde passe notent que les tests de `WP5` n'y avaient pas été rejoués.

## 2.2 Ce qui est confirmé

- Suite `pytest` du lot, sur le PC : 45 passés, 0 échec, 1 sauté (`test_ext28`, Lean absent de cet arbre). `SHA256SUMS.txt` : 13/13.
- Dix énergies fondamentales à 16 spins, refaites par énumération en entiers avec un code neuf : égalité exacte. Les dix bornes duales sont bien sous le minimum.
- Énergie à N = 5000 refaite avec `math.fsum` : 12 304 608,498272, identique.
- Trois énergies de référence : 49,165253058, 223,347074052 et 412,261274651, conformes à la table de [Wikipédia](https://en.wikipedia.org/wiki/Thomson_problem). Je n'ai pas consulté la base de Cambridge elle-même.
- UC1 : toutes les exactitudes du rapport sont retrouvées. L'échec partiel de H1 est bien écrit en tête du rapport et dans le `README`. Le jeu de test ne sert à aucun réglage dans le code ; aucune de ses lignes n'est dans l'entraînement.
- L'ancienneté du préenregistrement est correcte.

## 2.3 Corrections demandées

1. **`H2-UC2`, bloquant.** Remplacer `PASS` par « non reproduit ». L'avance publiée est de 0,0002 pour une erreur type de 0,0064 sur les écarts appariés ; l'homotopie ne gagne que 4 graines sur 12, chiffre présent dans le tableau mais non commenté. Le signe s'inverse sur une autre machine et avec les graines préenregistrées. Sur 120 graines, aucun effet. Textes touchés : rapport (§2C et ligne de tête), `README.md` (« UC2/UC3 & S² PASS »), liste des résultats négatifs de `RESULTS_LOG.md`, `ROADMAP.md`, synthèse et métadonnées Zenodo.
2. **Graines de 2C, écart non déclaré.** Le préenregistrement dit `default_rng(20261228 + s)`, le code utilise `20261228 + 900 + s`.
3. **Test de 2C.** `test_uc2_yukawa_spherical_jamming_live_replay` ne prend que 4 graines sur 12, et `test_sealed_receipt...` lit le verdict dans le reçu enregistré. La suite reste donc verte quand H2 échoue au rejeu. Recalculer les 12 graines.
4. **UC1, nom de l'attaque.** « sign-flip » désigne ici −3 fois la moyenne des trois pairs honnêtes, ce qui annule exactement la moyenne des quatre. Écrire le facteur 3, absent du préenregistrement, et dire que la référence à 9,9 % équivaut à ne pas apprendre. Avec un facteur 1, la moyenne simple obtient 94,2 %, mieux que filtre et cliquet (92,8 %), et l'exclusion tombe à 87 %, sous le seuil de 95 %.
5. **UC1, origine du gain.** Il vient du cliquet, pas du filtre : 96,9 % sans filtre, 93,8 % avec. Une médiane par coordonnée, sans cliquet ni validation, donne 95,6 %. Ajouter ces bras ou retirer le mérite attribué au filtre.
6. **Formule du §2A.** Les coefficients −0,55230 et +0,068 ne sont pas la valeur de Kuijlaars et Saff. Leur constante conjecturée est −0,553051 ([arXiv:1307.0409](https://arxiv.org/pdf/1307.0409)) ; 0,5523 correspond à un ajustement numérique pour N ≤ 200 (1,1046/2, [cond-mat/0509501](https://arxiv.org/pdf/cond-mat/0509501)). Je n'ai pas trouvé la source de +0,068. Avec la constante conjecturée, l'écart est de 1,15e-5 et le critère passe aussi. Ajouter que ce seuil est franchi par une spirale de Fibonacci : c'est le critère de force qui atteste l'équilibre.
7. **§2B, mots.** L'optimalité n'est démontrée que pour N = 12 parmi les trois ; écrire « meilleure énergie connue » pour 24 et 32. Dire aussi qu'une petite secousse aléatoire atteint les mêmes optimums : le test montre qu'il faut rompre la symétrie, pas que la sonde hessienne est nécessaire.
8. **Certificats.** Le reçu de `v0.2.0` a été produit avec un vérificateur qui accepte une borne duale au-dessus du vrai minimum, une borne supérieure au-dessous, et une énergie fondamentale fausse (10/10). `main` les rejette. Il accepte encore un `e_best_spin` inventé : point déjà ouvert dans l'issue #72. Ajouter au rapport que la borne supérieure est construite à partir de l'état fondamental énuméré.
9. **G14.** Retirer l'idée que 0,90 ou 0,878 mesure une performance : un glouton à une passe fait mieux (2848 à 2887), et la même relaxation partie de bruit, sans réseau, donne 2990 en moyenne contre 2988 pour `Hodge`. Sur BCQS/36, le réseau standard avec la même homotopie dépasse `Hodge` (−25,82 contre −25,64) : l'avantage annoncé vient surtout de l'homotopie. L'invariance de jauge, elle, tient.
10. **Limite n° 1 du rapport.** Elle dit que le glouton obtient de meilleures coupes que le réseau sur G14. Le tableau montre l'inverse (2954 contre 2988) ; seul le recuit parallèle fait mieux (3019).
11. **Reproduction.** Le « hash déterministe » dépend de la présence des jetons (`auth_env_present`) et de la machine ; il vaut `308c2587…` sur le PC, pas `61c08f25…`. Retirer ce champ du hash et dire que le hash n'est valable que sur la machine d'origine. Le générateur de `main` ne produit plus le texte du rapport de `main`.

## 2.4 Écarts au préenregistrement

- Graines de Yukawa (point 2).
- Facteur 3 de l'attaque (point 4), non annoncé.
- Cols : « stacked antiprisms » annoncés, anneaux équatoriaux utilisés pour N = 24 et 32.
- Somme float32 dite « naïve », faite par blocs de 64 ou 256. La dérive ≥ 0,1 est acquise à cette échelle, où deux float32 voisins sont distants de 1.
- Essais sans attaque : le quatrième pair a les mêmes 1 000 images que le premier. Le préenregistrement annonce trois lots pour quatre pairs, sans dire ce que reçoit le quatrième.

Le critère d'arrêt ne cite pas la partie Yukawa ; l'échec de 2C ne le déclenche pas, mais fait échouer la cible chiffrée de H2.

## 2.5 Mutants propres

Motif en boucle gonflant la borne duale, incohérent (M1) ou rendu cohérent (M2), borne supérieure sous le minimum (M3), `e_best_spin` inventé (M4), énergie fondamentale fausse (M5). Tag : seul M1 est rejeté. `main` : seul M4 est accepté. Pour l'instance 8, M5 est identique à l'original et ne compte pas.

Dans le contrôle NC4 du lot, l'attaque 4 est rejetée parce que la borne duale n'a pas été recalculée, pas parce que le plancher −3 est faux : un plancher trop bas est sans danger.

## 2.6 Non couvert

- `test_ext28` (pont Lean) n'a pas été lancé sur les données réelles.
- Pas de rejeu sur les données réelles dans le cloud : Hugging Face, Zenodo et Stanford y sont bloqués. Le rejeu complet est celui du PC.
- La cause exacte de l'écart entre machines pour 2C n'est pas isolée (arrondi probable).
- `WP5b` relève de la consigne J.
- L'article de Kuijlaars et Saff n'a pas été lu en entier ; la constante est citée de seconde main.
