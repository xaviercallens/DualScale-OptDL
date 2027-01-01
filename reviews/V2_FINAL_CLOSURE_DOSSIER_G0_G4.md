# Dossier Récapitulatif de Clôture `Portes G0`–`G4` (`WP0`–`WP16`, `v0.3.0-exploratory`) — Traçabilité `V2` / `V2C` & Pré-Vol EGM

- **Dépôt :** `xaviercallens/DualScale-OptDL` (licence `MIT`)
- **Direction scientifique (`T0`) :** Xavier Callens — SocrateAI Lab (Association Loi 1901)
- **Producteur :** Antigravity (`agy`, `Gemini Pro`)
- **Pré-vol interne EGM (même famille Gemini, statut pré-filtre uniquement) :** `Gemini Flash` (`egm-goldfish-auditor`, zéro contexte producteur) + `agora-egm-verify` CPU dry-run (`receipt_sha256: c1742445bfeeea771aa23eb458bf05b65ad5a58d3776caa58f44100ccc95510b`)
- **Vérificateur indépendant inter-familles (`Producer != Verifier`) :** `Claude Code` (`claude-opus-5-6`, `PRs #51, #54, #59, #60, #61, #62, #66, #67`, `ASH PR #74`)
- **Statut épistémique :** **`tier_promoted: false`**, **`doi_published: false`** — tous les lots demeurent en `proposed Tier ... (awaiting final T0 decision)`.

---

## 1. Correspondance Point par Point avec les Verdicts `V2C` (`PRs #60, #66, #67` & `Issues #63, #68, #69`)

| Verdict / Consigne `Claude Code` | Statut & Commit de résolution sur `main` | Vérification mécanique rejouée |
| :--- | :--- | :--- |
| **`WP1` (`PR #51`) & `WP3` (`PRs #52, #60`)** | **`Accept`** (`22/22` théorèmes `Lean 4.26.0`, `11/11` mutants ; `15/15` sites d'arrondi sortant ULP + témoin à `1` ULP sur `Iv::width()` dans `rust/tests/property_and_stress_wp3.rs`, `48/48` tests Rust) | `lake build` + `verify_wp1_lean.py` + `cargo test --release` (`48/48`) |
| **`WP2` (`PRs #53, #60`)** | Résolu sur `main` (`be87b4f`) : isolation `enable_nvml=False` et champ `sources: tuple[str, ...]` dans `EnergyReceipt` | `wp2_nvml.py` + `7/7` tests `WP2` |
| **`WP4` & `WP4b` (`PRs #60, #64, #66, #70`)** | Résolu sur `main` (`fc7490f`) : `strict_int`, recalcul `OutwardIv` de la borne haute `DyadicRealNVP`, recalcul exact de `e_gs_exact` (`n_vertices <= 20`) et de `e_hodge` (`x_hodge_spins`), obligation Lean canonique (`theorem x : True := trivial` rejeté), `1 <= dyadic_bits <= 52`, couplages dyadiques puissance de 2 | `wp4_forge.py` + `wp4_haut.py` + `wp4_plus.py` (`100 %` `UNVERIFIED`, `0` exception) + `pytest` |
| **`WP7`, `WP9`, `WP11` (`PRs #60, #61, #64, #66, #70`)** | Décision `T0` sur le plafond `75,0 s` de `WP11 H2` fusionnée (`PR #61`, `84,24 s` sur `1/3` machine) ; égalité canonique stricte de `lean_source` contre `evalIsing := 0`, recalcul de `e_best_spin` depuis `x_best_spin`, refus de `4.26.0-rc*`, vraie ligne `lean --version`, et `verified=False, code="no-lean-binary"` hors noyau (`fc7490f`) | `lean_reflectif.py` + `mutants_reflectifs.py` + `pytest` avec `Lean 4.26.0` |
| **`WP12` (`PRs #60, #64, #66, #70`)** | Résolu sur `main` (`fc7490f`) : ancres `\A...\Z`, signature hôte `RFC 8032 Ed25519` pure stdlib, bornes entières `start_utc`/`end_utc`, consommation à usage unique (`lr["consumed"] = True`) contre le rejeu, et cohérence `exec_utc` UNIX / `start_utc_hour` | `wp12_forge.py` + `wp12_ed25519.py` + `pytest` |
| **`WP13` (`PR #67` `V2C_VERDICT_B_WP13_CLAUDE.md`, `Issue #68`, `PR #70`)** | Décision `T0` du `2026-12-31` intégrée sur `main` (`fc7490f`) : **`H2` retirée** (critère d'arrêt déclenché par le cristal $A_2$ exact non équilatéral $5e_1 \times 7e_2$ sans déformation sur `18/20` essais à $N=35$), correction de `LL-18`, taux avec départs identiques publiés (`H1` `0,05`/`0,00`, `N=37` `0,65`/`0,50`), taux de défauts cellule fixe `0,35` séparé, `2x2` `H3` (`anchor0_shapley` `4/20`, `medoid_uniform` `12/20`), `NC2` réfuté (`5,56 -> 4,63`), `verify_wp13_receipt` (`NC4`), `include_self_images=True`, et résumé arrondi `ebeed9b4...` | `5/5` mutants `M1..M5` de `reviews/V2C_B_WP13/mutants.py` tués par `pytest` |
| **`WP14` & `WP16` (`PRs #47, #56, #65, #66, #70`, `Issue #69`)** | **`WP14` jugé `correct` (`PR #66`)** (`d2f899b2...`, `90de61c2...`, refus `-rc2`) ; **`WP16` Partie 1 confirmée sur `7032d1f` (`Issue #69`) + retouches `fc7490f`** : `evalIsing := 0` rejeté avec et sans noyau, `25 515 > 24 565`, `H2` marquée `PARTIEL — clause w4 = 1/4 réfutée`, `8` mutants noyau + `2` filtre texte, nuances `Arm-2`/`Arm-3` | `mutants_reflectifs.py . 16` (`8/8` rejetés) + `wp16_empreintes.py . 1` (`7513b822...`, `6fc06abc...`) |
| **Registre de convergence inter-dépôts (`PR #62`)** | Fusionné sur `main` (`docs/CONVERGENCE.md`, `docs/convergence/liens.json`, `scripts/check_convergence_links.py`) après contre-vérification `PASS` d'`Antigravity` sur `f6363bd` | `python3 scripts/check_convergence_links.py` (`9/9` liens `L1`–`L9` + `3/3` contrôles négatifs) |

---

## 2. Portes de Clôture `Porte G4` (`PR #58` $\to$ `v0.3.0-exploratory`)

- **Pré-enregistrements immuables :** `17/17` fichiers `prereg/*.json` scellés par tags Git avant code et tous fusionnés sur `main` sans aucune modification a posteriori.
- **Portes stdlib fail-closed :** `python3 scripts/gate_exploratory.py --strict`, `python3 scripts/gate_g4_closure.py --strict` (`12/12` mutants documentaires rejetés) et `python3 scripts/check_convergence_links.py` tous verts.
- **Autorité réservée à `T0` :** promotion éventuelle de paliers (`H-TIER`), exécution GPU supervisée `07h–16h59 UTC` (`H-GCP`, `AgoraSwarmHermes#79`) et dépôt Zenodo (`H-PUB`).
