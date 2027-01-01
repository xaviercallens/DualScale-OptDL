# Convergence : ce que les travaux partagent, et ce qu'ils ne partagent pas

**Statut (30 déc. 2026) : proposition, rédigée par une IA (Claude Code), non relue.** Aucun palier n'est posé ni modifié.
Les paliers cités gardent le sens de leur dépôt (voir [PALIERS_CORRESPONDANCE.md](PALIERS_CORRESPONDANCE.md)).

## La vision, en trois phrases

Un problème est frustré quand ses exigences se contredisent et qu'aucune solution ne les satisfait toutes. Les travaux
posent la même question sur des objets différents : comment prouver qu'un compromis est le meilleur ? Ils se rejoignent
sur **deux objets**, pas sur un seul : un certificat et une famille de réseaux.

| Travail | Dépôt | Objet « certificat » | Objet « réseaux » |
|---|---|---|---|
| Optimisation frustrée | FrustratedOptimality | critère du cycle, côté dual (Lean) | Leech, E8, m.c.c. ; série de Leech (Lean) |
| Physique | FrustratedMatter | critère du cycle, côté vecteurs (Lean) | cristaux à deux échelles, empilements |
| Mathématiques, Ramanujan | Ramanujan | aucun | fonction tau, réseau de Leech, 23 réseaux de Niemeier (Lean) |
| IA | DualScale-OptDL, Kepa | bornes et certificat de plan | E8 et Leech pour quantifier |

FrustratedOptimality est le seul dépôt de mathématiques présent des deux côtés. Kepa est le seul endroit où l'IA a besoin
des deux objets à la fois : le certificat pour savoir si un plan est le meilleur, les réseaux pour ranger les états.

**Il n'y a pas de théorème reliant les deux objets.** Le mot « frustration » ne suffit pas à faire un lien.

## Ce qui est réutilisé, et comment le vérifier

Le registre [`convergence/liens.json`](convergence/liens.json) donne pour chaque lien les fichiers et les commits. Le script
les relit dans des clones des dépôts :

```bash
python3 scripts/check_convergence_links.py --root DOSSIER_DES_CLONES
```

| Lien | De | Vers | Ce qui passe | Forme |
|---|---|---|---|---|
| L1 | FrustratedOptimality | Ramanujan | série de Leech, borne de Hecke, zéro certifié | paquet Lean importé |
| L2 | Ramanujan | FrustratedOptimality | six scripts exacts qui contrôlent F32, F41 et F47 | fichiers identiques |
| L3 | Ramanujan | FrustratedOptimality | énoncé sur la somme chargée de Z⁶, testé dans F49 | énoncé et preuve transcrits |
| L4 | Ramanujan | FrustratedMatter | énoncé sur les empilements, testé dans la piste K | énoncé et preuve transcrits |
| L5 | FrustratedMatter | Ramanujan | résultat de la piste K, cité en retour | citation |
| L6 | FrustratedOptimality | FrustratedMatter | théorèmes T1 à T9, bibliothèque `frustopt` | base du dépôt, code appelé |
| L7 | FrustratedMatter | DualScale-OptDL | théorèmes sur CHSH pondéré | réécrits sur les rationnels |
| L8 | FrustratedOptimality | Ramanujan | zéros des zêtas de Niemeier (H1, NIEMEIER_SUP) | renvoi réciproque |
| L9 | FrustratedOptimality | FrustratedMatter | critère du certificat dual, relié aux vecteurs de Born par un théorème Lean | fichier identique, théorème |

Le script contrôle que la réutilisation existe, pas que les résultats sont justes. Trois faiblesses sont visibles :

- **L6** appelle `frustopt` par un chemin propre à une machine. Un clone neuf ne compile pas `p1scan` sans le modifier.
- **L7** n'est pas un import. Les deux versions portent les mêmes noms, et aucun théorème ne les relie.
- **Aucun lien trouvé** de l'IA vers les mathématiques ou la physique (recherche des noms de dépôts dans les fichiers).

**L9 est le lien le plus fort entre optimisation et physique.** Un théorème Lean unique dit que le certificat dual existe si et
seulement si aucun vecteur ne bat les signes, sur un cycle de toute longueur :
[PR 51 de FrustratedMatter](https://github.com/xaviercallens/SocrateAI-Scientific-FrustratedMatter/pull/51), relue par agy
(« accept with notes »). Le critère était déjà connu, et le théorème ne dit rien des graphes généraux.

Un lien de plus ne compte pas ici :

- **Les quatre travaux dans Kepa.** Ce dépôt est privé ; ses résultats ne sont pas repris ici.

## Ce qui reste dehors

- **Les zéros des fonctions zêta de Leech et de Niemeier.** Ils relient Ramanujan et FrustratedOptimality entre eux, mais
  pas au certificat : il n'y a ni relaxation ni matrice duale. Le renvoi est inscrit (L8) ; il ne relie pas les deux objets.
- **Les shtukas absolues.** Aucun lien prouvé avec les autres dépôts.
- **Les lots de ce dépôt qui n'ont pas de verdict favorable.** Ils n'entrent dans le tableau qu'après relecture.

## Règle pour ajouter un lien

1. Un lien porte un artefact : un théorème importé, un fichier identique, un énoncé transcrit ou un code appelé.
2. Il est inscrit dans `liens.json` avec un contrôle que le script peut faire échouer.
3. Une ressemblance de vocabulaire n'est pas un lien.
4. Un lien proposé dans une PR ouverte ne compte pas avant sa fusion.
