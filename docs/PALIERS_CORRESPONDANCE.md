# Correspondance des paliers entre les dépôts du projet

**Statut (30 déc. 2026) : proposition, rédigée par une IA (Claude Code), non relue.** Ce fichier ne change aucun palier
et ne remplace la règle d'aucun dépôt. Il dit seulement ce que la même lettre veut dire d'un dépôt à l'autre, pour
qu'un résultat cité ailleurs garde son sens. Le lieu de ce fichier et le sens commun des lettres sont des décisions de
Xav.

## Ce que dit chaque lettre, dépôt par dépôt

Lu dans le fichier de règles de chaque dépôt, à la date ci-dessus. « — » : la lettre n'existe pas dans ce dépôt.

| Palier | DualScale-OptDL | FrustratedOptimality | FrustratedMatter | Ramanujan | Kepa | AgoraSwarmHermes |
|---|---|---|---|---|---|---|
| A | Lean, sans `sorry`, axiomes standard | Lean, sans `sorry`, axiomes standard | Lean | Lean, axiomes standard | théorème Lean compilé | Lean, axiomes standard, non-vacuité et accord humain sur l'énoncé |
| A-cond | Lean à partir d'un théorème amont nommé, non relu | — (un énoncé conditionnel garde sa lettre) | — | — | — | — |
| B | calcul exact, par boules ou par intervalles en flottants à arrondi dirigé, avec témoin négatif | calcul exact ou par boules, script archivé | calcul certifié (boules ou intervalles rigoureux) | **littérature publiée, ou accord exact sur 30 termes avec un catalogue** | identité en rationnels exacts, avec témoin négatif | calcul exact ou par boules, avec témoin négatif |
| B* | — | — | intervalles en flottants arrondis vers l'extérieur | — | — | — (même cas classé X) |
| L | littérature lue et épinglée | littérature lue | littérature citée | **théorème externe passé en hypothèse explicite** | littérature citée avec ses hypothèses | — |
| C | conjecture ou plan avec critère d'arrêt | conjecture, avec test de réfutation | **preuve à la main** | conjecture, candidat, transcription non vérifiée | conjecture | — |
| S | — | — | simulation à température finie | — | — | — |
| X | simulation en flottants, préenregistrée | — | calcul en flottants | **réfuté ou mis en quarantaine** (sa feuille de route y range aussi les sorties numériques et de modèle) | exploratoire, toute sortie de modèle | toute sortie de modèle au départ |

Absolute-shtukas n'emploie pas de lettres. Il écrit l'état en mots : prouvé sous hypothèses, conditionnel, obstruction,
ouvert.

## Les cinq pièges

1. **B de Ramanujan.** Il peut s'agir d'un article publié, ou d'un accord sur 30 termes d'une série. Partout ailleurs,
   B demande un calcul exact ou certifié de l'énoncé lui-même. Un B de Ramanujan cité ailleurs se lit L, ou X pour un
   accord sur 30 termes, tant que le calcul n'a pas été refait.
2. **C de FrustratedMatter.** C'est une preuve à la main, pas une conjecture. Cité ailleurs, il doit garder le mot
   « preuve à la main ».
3. **X de Ramanujan.** C'est un énoncé réfuté. Ailleurs, X veut dire « en flottants » ou « sortie de modèle », ce qui
   n'est pas une réfutation.
4. **L de Ramanujan.** C'est un théorème externe entré comme hypothèse d'un énoncé Lean, donc une partie d'un A
   conditionnel. Ailleurs, L est un résultat lu dans un article.
5. **Intervalles en flottants.** Un calcul par intervalles en flottants à arrondi dirigé est B dans DualScale-OptDL,
   B* dans FrustratedMatter et X dans AgoraSwarmHermes. Un B de DualScale-OptDL obtenu ainsi se lit B* ou X ailleurs.

## Une traduction sans perte

Chaque palier se traduit en trois informations séparées. Elles suffisent à citer un résultat d'un dépôt dans un autre
sans changer sa lettre.

| Palier d'origine | Type de preuve | État | Hypothèse importée |
|---|---|---|---|
| A (tous) | Lean | établi | aucune |
| A-cond (DualScale-OptDL), L (Ramanujan) | Lean | conditionnel | le théorème amont, nommé |
| B (sauf Ramanujan, et sauf intervalles en flottants dans DualScale-OptDL) | calcul exact ou certifié | établi | aucune |
| B (DualScale-OptDL, intervalles en flottants) et B* (FrustratedMatter) | flottants à intervalles arrondis | établi pour DualScale-OptDL et FrustratedMatter, non admis par AgoraSwarmHermes | aucune |
| B (Ramanujan, littérature) | littérature | établi ailleurs | aucune |
| B (Ramanujan, 30 termes) | accord numérique exact sur un nombre fini de termes | ouvert | aucune |
| L (sauf Ramanujan) | littérature | établi ailleurs | aucune |
| C (FrustratedMatter) | preuve à la main | établi, non vérifié par machine | aucune |
| C (autres dépôts) | aucun | ouvert | aucune |
| S (FrustratedMatter) | simulation statistique | ouvert | aucune |
| X (Ramanujan) | variable | réfuté ou en quarantaine | aucune |
| X (autres dépôts) | flottants ou sortie de modèle | ouvert | aucune |

Une quatrième information reste à part, la relecture : personne, autre famille de modèles, humain. Aucune lettre ne la
porte de façon uniforme. Seul AgoraSwarmHermes l'inclut dans A (accord humain sur l'énoncé).

## Sources

| Dépôt | Commit lu | Fichier |
|---|---|---|
| DualScale-OptDL | `0ee3f13` | `AGENTS.md`, §1 |
| FrustratedOptimality | `eb6d479` | `AGENTS.md`, « Tiers épistémiques » |
| FrustratedMatter | `7a59f56` | `AGENTS.md`, règle 2 |
| Ramanujan | `0143d80` | `README.md`, tableau des paliers |
| Kepa | `700f6b7` | `AGENTS.md`, « Paliers et portes » |
| AgoraSwarmHermes | `c355424` | `AGENTS.md`, règle 1 |
| Absolute-shtukas | `d430b32` | `research/benchmarks/marked-comparison-atlas.md` |

Une ligne de ce fichier qui contredit le fichier de règles de son dépôt est une erreur de ce fichier : c'est le dépôt
qui fait foi.
