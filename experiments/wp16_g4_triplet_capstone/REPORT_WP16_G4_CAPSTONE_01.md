# Rapport Expérimental `WP16` — Jalon Final `Porte G4` (`DSDL-WP16-G4-TRIPLET-CAPSTONE-01`)

- **Pré-enregistrement gelé avant implémentation :** `prereg/DSDL-WP16-G4-TRIPLET-CAPSTONE-01.json` (tag Git `prereg/DSDL-WP16-G4-TRIPLET-CAPSTONE-01`, `PR #56`, `Issue #55`, `SHA-256: c28eabf0e00cecd65d1bc654c1d50c5a0c6e6c934f174a00eac78a9a79c620d1`)
- **Statut épistémique :** `Proposed Tier A-arith / B / X (awaiting cross-model Claude Code V2 review and T0 decision)` (`tier_promoted: false`)
- **Empreintes reproductibles :**
  - `core_sha256` (identique en mode noyau `Lean 4.26.0` actif et hors-ligne) : `9ff4fb1215ebda6db5d90662d4f92bb8b836a1d5d193789f21937d36a1f0776b`
  - `summary_sha256` (noyau `+leanprover/lean4:v4.26.0` exécuté) : `947ee7ac82de035fb028f9a874df493d8faf63fcc70b22dd7bea2e0b9e1b8956`

---

## 1. Résultats Chiffrés par Hypothèse et Contrôle Négatif

| ID | Cible pré-enregistrée (`DSDL-WP16-G4-TRIPLET-CAPSTONE-01`) | Mesure obtenue (`seed = 20261242`) | Verdict |
| :--- | :--- | :--- | :--- |
| **`H1`** | Ablation `DiLoCo-Delta-LoRA` à `4` bras appariés (`72` évaluations/bras, `Arm-0` réglé sur grille `3x3`), `Arm-1 > Arm-0` `>= 7/8` propres (`écart rotations <= 0,05`), `Arm-2 > Arm-1` `>= 7/8` propres (`ratio GGN <= 0,85`), `Arm-3 > Arm-0` `>= 14/16` (`poids poison = 0,0` sur `8/8`) | `Arm-0` (`lr=1,0, wd=0,05`) : `1,776791` (`1,672472` propre) · `Arm-1` : `0,260062` (`0,062306` propre, **`8/8`**, écart $O(8)$ **`0,008334`**) · `Arm-2` : `0,196761` (`0,044589` propre, **`7/8`**, ratio GGN **`0,750128`**) · `Arm-3` : **`0,050274`** (**`16/16`**, poison exclu **`8/8`**) | **PASS** |
| **`H2`** | `8/8` théorèmes `Lean 4.26.0` à `0` `Classical.choice`, `10/10` mutants Lean tués, dérive en couronne $\mathbb{Z}_2^N \wr S_N \times S_{|E|}$ `<= 1e-12` sur `40/40` transformations (`WreathEquivariantHodgePIGNN`, `264` paramètres, `110` pas) | **`8/8`** théorèmes (`{propext, Quot.sound}`), **`10/10`** mutants tués, dérive en couronne **`0,0`** sur `40/40` (vs `WP4` ancré sur sommet `0` : `0,0` sous $\mathbb{Z}_2 \times S_{|E|}$ mais **`8,0`** sous $S_N$, `LL-21`), gain moyen **`-1,65`** unité d'énergie | **PASS** |
| **`H3`** | `24/24` triplets certifiés liés à l'instance ($N \in \{12,16,20,24\}$) $E_{\text{dual}} \le E_{\text{gs}} \le E(x_{\text{cand}}) \le F_{\text{var,upper}}$, `6/6` théorèmes SOS compilés dans `Lean 4.26.0`, `12/12` mutants rejetés | **`24/24`** triplets valides (largeur moyenne `3,312805`), **`6/6`** théorèmes SOS liés aux arêtes compilés dans `+leanprover/lean4:v4.26.0`, **`12/12`** attaques rejetées (`UNVERIFIED`, pénalité `10^6`) | **PASS** |
| **`NC1`** | `8/8` verres de Mattis non frustrés ($N=16$) à écart dual nul `0,0` & dérive `0,0` ; contrôle sans bruit aligné `<= 1e-6` MSE | **`8/8`** Mattis exacts (`écart = 0,0`, dérive en couronne `0,0`) ; MSE sans bruit aligné **`5,152e-7 <= 1e-6`** | **PASS** |
| **`NC2`** | Diagnostic `LL-21` séparant $\mathbb{Z}_2 \times S_{|E|}$ (`<= 1e-12`) et renumérotation des sommets $S_N$ (`>= 0,50`) sur `HodgePIGNN` historique | Dérive pure $\mathbb{Z}_2 \times S_{|E|}$ = **`0,0`** vs dérive $S_N$ = **`8,0 >= 0,50`**, fermée à **`0,0`** par verrouillage spectral quartique $\gamma_k = \sum_i u_1(i)^3 u_k(i)$ | **PASS** |
| **`NC3`** | `12/12` triplets falsifiés rejetés (échange croisé de graphe valide, théorème affaibli de même nom, décalage $+2/-2$ des poids SOS, monôme degré 4, `Classical.choice`, `axiom`, troncature d'arêtes, désaccord d'oracle, poids non dyadique, `OutwardIv` inversé, $E_{\text{dual}}$ gonflé, `SHA-256` altéré) | **`12/12`** rejetés en `UNVERIFIED` avec `penalty_energy = 1000000.0` | **PASS** |
| **`NC4`** | Parité stricte de budget (`72` évaluations/bras, `73 != 72` rejeté) et distinction `lean_kernel_executed` en ligne vs hors-ligne | **`0`** écart sur `64` bras-essais, budget altéré `73` rejeté (`UNVERIFIED`), `lean_kernel_executed: True` vs `False` (`offline-static-only`) | **PASS** |

---

## 2. Limites Explicites

1. Exécution déterministe **in silico sur CPU (`0 Mio` de VRAM GPU consommée)** ; la mesure matérielle `NVML + RAPL` sur `Qwen2.5-Coder-1.5B` reste soumise au créneau GPU supervisé `AgoraSwarmHermes#79`.
2. L'énumération exacte $2^N$ servant de vérité terrain dans `H3` est limitée à $N \le 24$ ; au-delà, le triplet borne $E_{\text{gs}}$ dans $[E_{\text{dual}}, F_{\text{var,upper}}]$ sous réserve des barrières hypermétriques de Laurent–Poljak (`LL-16`) et d'Overlap Gap à maille intermédiaire (`LL-17`).
