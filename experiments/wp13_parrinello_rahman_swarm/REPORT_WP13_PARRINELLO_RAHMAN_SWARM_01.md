# WP13 Experimental Report — `DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01`

- **Epistemic status:** `proposed Tier B/X (awaiting cross-model Claude Code V2 review)` — no tier promoted (`H-TIER`).
- **Pre-registration locked prior to code:** `prereg/DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01.json` (git tag `prereg/DSDL-WP13-PARRINELLO-RAHMAN-SWARM-01` @ `42c0d13`, `PR #40`).
- **Execution footprint:** CPU-only deterministic NumPy (`0 MiB` GPU VRAM), `372 <= 400` Python LOC across `2` `.py` files (`0` structuring files).
- **Deterministic summary SHA-256:** `97bd92e3910d7592769ba538353e4b11c433bf90d073eeec55fb9af1737e1b87`

## 1. Results vs Pre-Registered Thresholds

| Hypothesis / Control | Pre-Registered Target | Measured Value | Verdict |
|---|---|---|---|
| **`H1` (`N = 36` sheared periodic tori, closing `LL-15`)** | Fixed-cell trap `>= 0.85` $\to$ Parrinello–Rahman trap `<= 0.15`; `4.0 <= U_DS <= 4.75`; evals `<= 650` | Fixed `1.0000` (`20/20`) $\to$ PR **`0.0000` (`0/20`)**; `U_DS in [4.041452, 4.618802]`; area drift `2.49e-14`; `650` evals | **`PASS`** |
| **`H2` (`LL-18`: Loeschian $N = 37 = 3^2 + 3\cdot 4 + 4^2$ vs non-Loeschian $N = 35 = 5 \cdot 7$)** | $N=37$ defect-free `>= 0.80`; $N=35$ `defects >= 2` on `1.00` (`20/20`) & $\Delta e \ge 0.0025$ | $N=37$ **`1.0000` (`20/20` defect-free, $e_{37} = 0.496463 = e_{A_2}$)**; **$N=35$ `defects >= 2` = `0.10` (`18/20` coherently strained $5 \times 7$ 0-defect crystal at $e_{35} = 0.496756$, $\Delta e = +0.000293$)** | **`PARTIAL / REFUTED` (`LL-18`, unedited)** |
| **`H3` ($K = 8$ Haar-$O(8)$ `DiLoCo-LoRA` Spectral-Medoid Consensus `Re-Basin`)** | Unaligned barrier `>= 4.0x`; attacked Anchor-0 fail `>= 0.75`; Consensus fail `<= 0.10`; Worker-0 ratcheted `>= 18/20`; $S_8$ drift `<= 1e-11` | Unaligned **`7.6377x`**; Anchor-0 fail **`1.0000` (`20/20`)**; Consensus fail **`0.0000` (`0/40`)**; Worker-0 ratcheted **`20/20`**; $S_8$ drift **`1.11e-15`** (vs Anchor-0 shift `0.7645`) | **`PASS`** |
| **`NC1` (U-Bowl floor & $SL(2,\mathbb{Z})$ reduction)** | `U_DS >= 4.0`, $I_2 \mapsto 4.0$, $60^\circ \mapsto 8/\sqrt{3}$, energy diff `<= 1e-11`, det diff `<= 1e-12` | `min = 4.012236`, $I_2 = 4.0$, $60^\circ = 4.618802153517$, energy diff `7.82e-14`, det diff `0.0` | **`PASS`** |
| **`NC2` (Unreduced variable-cell shear ablation)** | Mean unreduced `U_DS >= 5.5` | **`10.9388`** | **`PASS`** |
| **`NC3` (Homogeneous $K = 8$ noiseless merge)** | Barrier ratio `1.000000 +/- 1e-9` | **`1.000000000000`** | **`PASS`** |
| **`NC4` (6 fail-closed mutants)** | `6/6` rejected | **`6/6` rejected** | **`PASS`** |

## 2. Physical Discovery & Unedited Partial Refutation (`LL-18`)

- **Why `H1` closed `LL-15` completely (`20/20 -> 0/20`):** Coupling constant-area Riemannian deviatoric virial strain $\Sigma_{\text{dev}}$ with `WP1`'s Dual-Scale U-Bowl trace functional $\mathcal{U}_{\text{DS}}(G) = \operatorname{tr} G + \operatorname{tr} G^{-1} \ge 4$ (`DualScaleTrace.lean`) and Lagrange–Gauss $SL(2,\mathbb{Z})$ modular basis reduction relaxes every sheared $N = 36$ periodic cell into either the $6 \times 6$ rectangular $A_2$ cell ($\mathcal{U}_{\text{DS}} = 7/\sqrt{3} \approx 4.041452$) or the $6 \times 6$ $60^\circ$ rhombic $A_2$ cell ($\mathcal{U}_{\text{DS}} = 8/\sqrt{3} \approx 4.618802$).
- **Why `H2` sub-criterion 1 succeeded ($N = 37$ chiral Loeschian prime `20/20` defect-free) while sub-criterion 2 was refuted ($N = 35 = 5 \times 7$ non-Loeschian):**
  - On prime $N = 37 \equiv 1 \pmod 3$, $3^2 + 3\cdot 4 + 4^2 = 37$ admits an exact chiral $(3,4)$ twisted $60^\circ$ rhombic $A_2$ supercell with zero elastic strain ($e_{37} = 0.496463 = e_{A_2}$), which Dual-Scale Parrinello–Rahman finds on `20/20` trials.
  - On composite non-Loeschian $N = 35 = 5^1 \cdot 7^1$ ($a^2 + ab + b^2 = 35$ has no integer solutions), a flat torus ($\chi(T^2) = 0$) still admits a combinatorially 6-regular $5 \times 7$ triangulation whose uniformly strained cell has $\mathcal{U}_{\text{DS}} \approx 4.4703 \le 6.5$. At $N = 35$, coherent epitaxial elastic strain ($\Delta e_{\text{tot}} = 35 \times 0.000293 \approx +0.0103$) costs **less energy than nucleating a topological 5–7 disclination dipole**, so `18/20` runs relax into a 0-defect coherently strained $5 \times 7$ crystal rather than retaining $\ge 2$ topological defects. The pre-registered `PARTIAL_REFUTED_COHERENT_ELASTIC_STRAIN` verdict is preserved without post-hoc threshold modification (`LL-18`).

## 3. Stated Limits

- 2D constant-area classical $C^2$-shifted Yukawa torus dynamics ($N \in \{35, 36, 37\}$) does not establish 3D NPT polymorphism or unconditional 2D universal optimality beyond Montgomery (1988) `[Tier A-cond]`.
- Topological disclinations that are avoidable via coherent strain on $T^2$ ($\chi = 0$) become topologically mandatory on $S^2$ ($\chi = 2 \implies \sum_i (6 - z_i) = 12$); see `WP5b` curved-manifold Thomson suite.
