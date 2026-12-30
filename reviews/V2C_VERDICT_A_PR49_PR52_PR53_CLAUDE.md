# Verdict V2C, consigne A : correctifs des PR #49, #52 et #53

- **Relecteur :** Claude Code, modèle `claude-opus-5-6`, session distincte de celles des PR #51 et #54. Le producteur est `agy`.
- **Machine :** conteneur infonuagique Linux, 4 cœurs Intel Xeon à 2,10 GHz, sans GPU, sans pilote NVIDIA, sans RAPL. `CUDA_VISIBLE_DEVICES=""`.
- **Date :** 30 décembre 2026.
- **Commits relus :** #49 `0ce6301`, #52 `fba344c`, #53 `9ff56f1`. État « avant » : `0ee3f13` (`v0.2.0-exploratory`), et `78cc3ed` pour `WP14`.
- Aucun palier n'est promu. La décision revient à `T0`.

## Avis

| lot | PR | défaut reproduit avant | disparu après | verdict |
|---|---|---|---|---|
| `WP2` | #53 | oui (NVML simulé) | oui, mais le reçu ne nomme pas le compteur | `Accept with corrections` |
| `WP3` | #52 | oui | oui | `Accept` |
| `WP4` | #53 | oui | oui pour F2 ; d'autres entrées lèvent encore une exception | `Accept with corrections` |
| `WP7`, `WP9` | #53 | non rejoué (voir plus bas) | oui, limites sorties du test | `Accept with corrections` |
| `WP11` | #53 | non rejoué (voir plus bas) | oui, mais la lecture de H2 change sans que ce soit écrit | `Accept with corrections` |
| `WP12` | #53 | oui | **non** : un reçu inventé passe encore | `Reject` (ce correctif seulement) |
| `WP14` | #49 | oui | oui pour la version de Lean ; reçu ambigu sans Lean | `Accept with corrections` |

**Les trois PR peuvent-elles être fusionnées ensemble ?** Techniquement oui : aucun conflit, et sur l'arbre fusionné les suites relancées passent, ainsi que la porte `--strict` et les empreintes `SHA256SUMS.txt`. Le code Rust fusionné est identique à celui de #52.
Sur le fond, je recommande de fusionner #52 maintenant, et #49 et #53 après les corrections ci-dessous. Pour #53, `WP12` et `WP11` sont les deux points bloquants à mes yeux.

**Rapport avec la première passe.** Pas de contradiction avec la PR #51 : ses défauts rejoués ici se reproduisent. Deux constats s'y ajoutent, sur du code antérieur aux correctifs : la borne haute de `WP4` et les mutants textuels de `WP14`.

## Ce que j'avais vu avant de calculer

La consigne A ne se fait pas à l'aveugle : j'ai lu la PR #51 et les descriptions des trois PR d'abord, donc il n'y a pas de phase 1 et de phase 2 séparées.
Une note de mémoire du projet, affichée sans que je la demande, m'a aussi montré des constats sur `WP13`. Ils sont sans effet ici, mais **cette session ne doit pas mener la consigne B**.
Le producteur a lu les consignes : le commit `fba344c` cite « V2C Consigne A.2 ». Son test couvre donc exactement les 15 arrondis que la consigne demandait de retirer.

## `WP2` (#53)

Sans pilote NVIDIA ici, j'ai placé un faux module `pynvml` dont le compteur avance, sans RAPL.

- Avant : `NC3_headless_status` vaut `MEASURED`, et 2 tests sur 7 échouent, les deux mêmes que dans la PR #51.
- Après : `UNMEASURED`, et 7 tests sur 7 passent.
- **Le reçu dit-il quel compteur a mesuré ? Non.** `EnergyReceipt` garde les champs `status`, `joules`, `wall_seconds`, `note`. La propriété `active_backends` existe, mais seuls les tests la lisent.

Correction : écrire `active_backends` dans `EnergyReceipt`. Reste à rejouer sur une vraie machine NVIDIA.

## `WP3` (#52)

J'ai retiré un par un les 15 arrondis sortants, chaque fois avec toute la suite `cargo test --release`.

- Avant : 14 mutants sur 15 survivent, dont R2. Seul `mul.hi` est tué.
- Après : 15 sur 15 sont tués, dont R2. Sans mutation, la suite passe.
- Mutants propres : `mul` sans le produit `p2`, `div` sans le quotient `q3` et `from_i64` sans élargissement sont tués, avant comme après. `Iv::width` sans `next_up` survit, avant comme après.

Correction facultative : un test pour `Iv::width`.

## `WP4` (#53)

| certificat falsifié, empreinte recalculée | avant | après |
|---|---|---|
| F2, dernière arête retirée | exception `IndexError` | rejeté |
| `edge_idx` négatif | **accepté** | rejeté |
| sommet d'arête négatif | **accepté** | rejeté |
| sommet de motif dupliqué | **accepté** | rejeté |
| arête répétée dans un motif | rejeté | rejeté |
| arête globale répétée | accepté | accepté |
| `edge_idx` ou sommet non entier (`+0.9`, `+0.7`) | accepté | accepté, tronqué par `int()` |
| `n_vertices` infini | accepté | **exception `OverflowError`** |
| poids de motif infini | exception `OverflowError` | **exception `OverflowError`** |
| `realnvp_weights` en liste | exception `AttributeError` | **exception `AttributeError`** |

- L'arête globale répétée reste correcte dans les cas essayés : la borne duale ne dépasse pas l'énergie du graphe à arêtes multiples. Il faut seulement dire si ces graphes sont admis.
- Le vérificateur ne se ferme donc pas encore sur toutes les entrées mal formées.

**Mutant propre qui survit, défaut antérieur au correctif.** La borne haute n'est jamais recalculée. J'ai affaibli la borne duale à −14 et déclaré une borne haute de −13,5, alors que l'énergie fondamentale est −12. Le vérificateur répond `VERIFIED` à cet encadrement `[−14 ; −13,5]`, qui ne contient pas la vraie valeur. Il certifie le côté bas, pas les deux.

Corrections : refuser les valeurs non entières, attraper `OverflowError` et `AttributeError`, puis soit vérifier la borne haute (par exemple avec l'énergie recalculée de `e_best_spin`), soit dire que seule la borne basse est vérifiée.

## `WP7`, `WP9`, `WP11` (#53)

- **Les limites de temps sont sorties des tests de verdict.** Elles ne s'appliquent plus qu'avec `DSDL_ASSERT_HOST_TIMING=1`. Sur l'arbre fusionné, les 3 suites passent avec Lean 4.26.0, alors que la chaîne par défaut est 4.34.0-rc2.
- Je n'ai pas rejoué les dépassements de temps d'origine : ils dépendent de la machine de la PR #51.

**H2 de `WP11` : oui, la lecture change, et non, ce n'est pas écrit.**

- Le préenregistrement met `total_lean_kernel_sec <= 75.0` dans H2, et le critère d'arrêt (3) demande de retirer l'énoncé si la compilation dépasse 75,0 s au total. Il ne nomme aucune machine.
- Mesures connues : 62,71 s chez le producteur, 84,24 s dans la PR #51, 61,80 s ici.
- Pris à la lettre, H2 échoue donc sur la machine de la PR #51. Le nouveau test ne le voit plus, et ni la description de #53, ni `LL-20`, ni le rapport `WP11` ne le disent.
- `T0` doit trancher, et la décision doit être écrite sans modifier le préenregistrement : soit H2 est jugé sur une machine nommée, soit H2 est noté non reproduit sur une machine sur trois.
- Pour `WP7` et `WP9`, H2 ne contient pas de temps : la question ne se pose pas.

**Autres constats.**

- Sans Lean 4.26.0, H2 répond quand même 8/8 pour `WP7`, 7/7 pour `WP9` et 7/7 pour `WP11`, avec 0 s de noyau. Les tests de `WP9` et `WP11` passent ; celui de `WP7` est sauté. Ce comportement est ancien, mais #53 l'étend : une machine qui n'a qu'une autre version de Lean lançait le noyau, et passe maintenant sans lui.
- `find_lean_binary()` n'attrape que `OSError`. Si `lean --version` dépasse 5 s, ce qui peut arriver quand `elan` télécharge une chaîne, `TimeoutExpired` arrête le programme. Reproduit avec un `lean` lent.
- `LL-20` demande de consigner `lean_version` dans les reçus Lean. Ces trois lots ne le font pas.

Corrections : ne pas compter comme vérifié un module que le noyau n'a pas lu, attraper `TimeoutExpired`, consigner `lean_version`.

## `WP12` (#53)

Sur cette machine sans GPU, un reçu inventé avec `amcp_host_event_id = "amcp-deadbeefdeadbeef"` et `gpu_lease_sha256` fait de 64 zéros donne, avec `require_external_attestation=True` :

```text
{'verified': True, 'problems': [], 'attestation_tier': 'externally_attested'}
```

- Le contrôle porte seulement sur la forme des deux champs. Le nom `externally_attested` affirme plus que ce qui est vérifié.
- Le test ajouté par le producteur affirme lui-même qu'un identifiant inventé et 64 lettres `a` valent une attestation externe.
- Le défaut de la PR #51 demeure donc : il suffit de deux champs de plus.

**Que faudrait-il pour que la réponse prouve une exécution ?** Une preuve que le producteur ne peut pas écrire :

1. une signature de l'hôte qui détient le GPU, vérifiée avec une clé publique épinglée dans le dépôt ;
2. une signature qui couvre l'empreinte du reçu, le commit et l'identifiant du bail ;
3. un bail retrouvé dans le journal de l'hôte, avec des heures qui contiennent l'exécution, et utilisable une seule fois.

Même ainsi, on prouve que l'hôte atteste l'exécution, pas que le calcul est juste.

Correction minimale : renommer l'étiquette en `attestation_fields_present_unverified`, et faire échouer le mode strict tant qu'aucune signature n'est vérifiée.

## `WP14` (#49)

- **Version de Lean :** avec 4.34.0-rc2 par défaut, l'ancien code prend le `lean` par défaut. Le nouveau lance bien **4.26.0** (`d8204c9f`), et le reçu le dit. 14 théorèmes sont vérifiés, et `summary_sha256` est identique à celui de la PR (`4fab2d02…2d17`).
- **Sans Lean :** le reçu écrit `lean_kernel_executed: false` et `lean_version: offline-static-only`, ce qui est correct. Mais il garde `base_verified: true`, `theorems_checked: 14` et `mutants_rejected: 14`, alors que rien n'a été vérifié.
- **`core_sha256` est identique avec et sans Lean** (`1ba54a83…977a`). Cette empreinte ne montre donc pas que le noyau a tourné ; `summary_sha256`, lui, change.

**Les 8 mutants d'énoncé ne sont pas jugés par le noyau.** `audit_lean_source` les compare d'abord à une liste de textes et les rejette avant de lancer Lean, même quand Lean est présent. Les deux mutants de la PR #51 ont été ajoutés à cette liste.
En vidant la liste, le noyau rejette bien les 8 : les énoncés tiennent, c'est le contrôle qui est mal construit. Sans Lean et sans la liste, les 8 sont acceptés, comme deux de mes mutants propres (`% 3 ≠ 0` et `det = 34`), que le noyau rejette.

La description de #49 dit encore que `status_tag` distingue les deux cas ; ce champ a été supprimé.

Corrections : retirer la liste textuelle, mettre `base_verified` à faux et `theorems_checked` à 0 sans noyau, et inclure `lean_kernel_executed` dans `core_sha256`.

## Écarts au préenregistrement

- `WP11` : le seuil de temps de H2 n'est plus contrôlé par défaut (voir plus haut).
- Aucun fichier `prereg/` n'est modifié par les trois PR.

## Intégration continue

Les contrôles GitHub des trois PR sont verts. Le test Python du flux commun couvre `WP2`, `WP4` et `tests/` : il ne lance ni `WP7`, ni `WP9`, ni `WP11`, ni `WP12`, ni `WP14`. Un contrôle vert ne dit donc rien de ces lots.

## Ce qui n'a pas été couvert

- Une vraie machine NVIDIA pour `WP2` : le pilote est simulé.
- Les dépassements de temps d'origine de `WP7`, `WP9` et `WP11`.
- Le reste du contenu scientifique de `WP14` : ses tests passent, mais je n'ai pas relu les énoncés un à un ni comparé le lot à son préenregistrement.
- La PR #50 (`WP15`), hors consigne A.
- Plusieurs suites ont tourné en parallèle, une par cœur, et non sur un seul cœur en tout. Les mutants Rust et la mesure de 61,80 s étaient sous `nice -n 19`.

Scripts et sorties : `reviews/v2c_claude_artifacts/A/`.
