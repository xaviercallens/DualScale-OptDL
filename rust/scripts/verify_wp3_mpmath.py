#!/usr/bin/env python3
"""Independent 50-decimal-digit `mpmath` blind cross-checker for WP3 (`DSDL-WP3-01`).

Verifies against `rust/results/wp3_receipt.json`:
  1. `H1`: Exact 1025-term Ogita-Rump-Oishi cancellation sum (`DdReal` relative error <= 1e-28).
  2. `H2` (`V1`, `V4`, `NC3`): `1/3 in [wc_lo, wc_hi]`, quartic symplectic floor
     `4*sqrt(1-d^2) - (4/3)*(1-d^2)^(3/2) < 8/3 - d^4/6` for `d in {0.05, 0.10, 0.25, 0.50}`,
     and counterfactual quadratic mutant `8/3 - d^2` violated at `d = 0.25`.
  3. `H4`: Recomputes 2D periodic `3 x 3`-image `C^2`-shifted Yukawa energies on both sampled
     36-particle configurations in 50-digit arithmetic (`|E_rust - E_mpmath| <= 1e-12`).
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
import mpmath as mp


def mp_oro_exact_sum() -> mp.mpf:
    mp.mp.dps = 60
    p52 = mp.mpf(2) ** 52
    pm16 = mp.mpf(2) ** (-16)
    pm4 = mp.mpf(2) ** (-4)
    pm28 = mp.mpf(2) ** (-28)
    pm40 = mp.mpf(2) ** (-40)
    pm82 = mp.mpf(2) ** (-82)

    terms: list[mp.mpf] = []
    huge_neg: list[mp.mpf] = []
    mid: list[mp.mpf] = []
    for k in range(1, 257):
        kf = mp.mpf(k)
        ak = p52 * (1 + kf * pm16)
        bk = kf * pm4 + (2 * kf + 1) * pm28
        dk = -kf * pm4 + (3 * kf + 5) * pm40
        terms.append(ak)
        mid.append(bk)
        mid.append(dk)
        huge_neg.append(-ak)
    terms.extend(mid)
    terms.extend(huge_neg)
    terms.append(mp.mpf(7) * pm82)
    return mp.fsum(terms)


def mp_yukawa_energy_2d(positions: list[float], lx_f: float, ly_f: float, rc_f: float, kappa_f: float) -> mp.mpf:
    mp.mp.dps = 50
    lx = mp.mpf(lx_f)
    ly = mp.mpf(ly_f)
    rc = mp.mpf(rc_f)
    kappa = mp.mpf(kappa_f)

    e_rc = mp.exp(-kappa * rc)
    phi_rc = e_rc / rc
    dphi_rc = -e_rc * (kappa / rc + 1 / (rc * rc))
    d2phi_rc = e_rc * (kappa * kappa / rc + 2 * kappa / (rc * rc) + 2 / (rc ** 3))

    n = len(positions) // 2
    xs = [mp.mpf(positions[2 * i]) % lx for i in range(n)]
    ys = [mp.mpf(positions[2 * i + 1]) % ly for i in range(n)]

    total = mp.mpf(0)
    for i in range(n):
        for j in range(i + 1, n):
            dx0 = xs[i] - xs[j]
            dy0 = ys[i] - ys[j]
            for ix in (-1, 0, 1):
                dx = dx0 + mp.mpf(ix) * lx
                if abs(dx) >= rc:
                    continue
                for iy in (-1, 0, 1):
                    dy = dy0 + mp.mpf(iy) * ly
                    if abs(dy) >= rc:
                        continue
                    r2 = dx * dx + dy * dy
                    if r2 >= rc * rc:
                        continue
                    r = mp.sqrt(r2)
                    phi = mp.exp(-kappa * r) / r
                    dr = r - rc
                    psi = phi - phi_rc - dr * dphi_rc - mp.mpf("0.5") * dr * dr * d2phi_rc
                    total += psi
    return total


def main() -> int:
    mp.mp.dps = 60
    receipt_path = Path(__file__).resolve().parents[1] / "results" / "wp3_receipt.json"
    data = json.loads(receipt_path.read_text(encoding="utf-8"))

    # 1. Check H1 cancellation sum against 60-digit mpmath.fsum
    s_true = mp_oro_exact_sum()
    h1 = data["h1_compensated"]
    s_dd = mp.mpf(h1["ddreal_hi"]) + mp.mpf(h1["ddreal_lo"])
    rel_err = abs(s_dd - s_true) / abs(s_true)
    if rel_err > mp.mpf("1e-28"):
        print(f"[FAIL] H1 DdReal vs 60-digit mpmath rel_err = {mp.nstr(rel_err, 8)} > 1e-28", file=sys.stderr)
        return 1

    # 2. Check H2 interval root 1/3 and quartic symplectic floors + NC3 mutant
    h2 = data["h2_xy_interval"]
    third = mp.mpf(1) / mp.mpf(3)
    if not (mp.mpf(h2["wc_lo"]) <= third <= mp.mpf(h2["wc_hi"])):
        print("[FAIL] H2 wc interval does not contain exact 1/3", file=sys.stderr)
        return 1

    for d_float in (0.05, 0.10, 0.25, 0.50):
        d = mp.mpf(d_float)
        c = mp.sqrt(1 - d * d)
        s_max = 4 * c - (mp.mpf(4) / mp.mpf(3)) * (1 - d * d) * c
        q_bound = mp.mpf(8) / mp.mpf(3) - (d ** 4) / mp.mpf(6)
        if not (s_max < q_bound):
            print(f"[FAIL] Symplectic floor failed in 60-digit mpmath at delta={d_float}", file=sys.stderr)
            return 1

    d_mut = mp.mpf(0.25)
    c_mut = mp.sqrt(1 - d_mut * d_mut)
    s_mut = 4 * c_mut - (mp.mpf(4) / mp.mpf(3)) * (1 - d_mut * d_mut) * c_mut
    false_b = mp.mpf(8) / mp.mpf(3) - d_mut * d_mut
    if not (s_mut > false_b):
        print("[FAIL] NC3 counterfactual bound was not violated in 60-digit mpmath", file=sys.stderr)
        return 1

    # 3. Check 2 sampled 36-particle 2D periodic Yukawa configurations in 50-digit mpmath
    h4 = data["h4_yukawa_jamming"]
    for sample in h4["mpmath_crosscheck_samples"]:
        e_mp = mp_yukawa_energy_2d(
            sample["positions"],
            h4["lx"],
            h4["ly"],
            h4["rc"],
            h4["kappa_target"],
        )
        diff = abs(mp.mpf(sample["rust_energy"]) - e_mp)
        if diff > mp.mpf("1e-12"):
            print(
                f"[FAIL] Yukawa sample {sample['label']} mismatch: |E_rust - E_mp| = {mp.nstr(diff, 8)}",
                file=sys.stderr,
            )
            return 1

    print(
        f"[PASS] WP3 50-digit mpmath independent cross-check passed (DdReal rel_err={mp.nstr(rel_err, 6)}, 2/2 Yukawa configs <= 1e-12)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
