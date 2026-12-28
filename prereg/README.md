# Protocole de Pré-enregistrement (`prereg/`)

Aucun code expérimental (`experiments/` ou branches WP1–WP4 des dépôts hôtes) ne doit être exécuté avant :

1. La rédaction d'un fichier `prereg/DSDL-WP<N>-<ID>.json` respectant le schéma vérifié par :
   ```bash
   python3 scripts/gate_exploratory.py --strict
   ```
2. La revue humaine `T0` des hypothèses chiffrées, de la justification de taille d'échantillon (`setup.sample_size_justification`), de la distribution d'entrée exécutable (`setup.input_distribution`), des contrôles négatifs (`negative_controls`) et du critère d'arrêt (`kill_criterion`).
3. Un commit dédié suivi d'un tag Git immuable (`git tag prereg/DSDL-WP<N>-<ID>`) poussé avant le début de l'implémentation expérimentale.

## Amendements

- **Avant tout code exécuté :** autorisé uniquement via un nouveau commit ajoutant une entrée dans `amendments` avec `"made_before_any_code": true` et un nouveau tag `prereg/<ID>-a1` (le tag initial n'est jamais déplacé).
- **Après exécution du code :** aucun fichier pré-enregistré n'est modifié a posteriori ; toute nouvelle exploration fait l'objet d'un nouveau pré-enregistrement distinct.
