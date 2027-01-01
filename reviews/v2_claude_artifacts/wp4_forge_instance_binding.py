"""V2 counterfactual certificates for WP4 (Claude): forge a certificate for ANOTHER instance and see if verify_dual_certificate accepts it."""
import copy, sys
from fractions import Fraction
sys.path.insert(0, sys.argv[1])
from experiments.wp4_frustrated_ising import certified_ising_dual as cid

cpx = cid.build_frustrated_triangular_ladder(12)
valid = cid.build_certified_ising_bracket(cpx)
e_true, _ = cid.exact_ground_state_ising(cpx)
print("valid:", cid.verify_dual_certificate(valid)["status"], "e_dual", float(Fraction(valid["e_dual_rational"])), "true ground", e_true)

def scale(cert, k):
    c = copy.deepcopy(cert)
    c["couplings"] = [str(Fraction(s) * k) for s in c["couplings"]]
    c["residuals"] = [str(Fraction(s) * k) for s in c["residuals"]]
    for m in c["motifs"]:
        for me in m["edges"]:
            me["j_motif"] = str(Fraction(me["j_motif"]) * k)
        m["e_min"] = str(Fraction(m["e_min"]) * k)
    c["e_dual_rational"] = str(Fraction(c["e_dual_rational"]) * k)
    c["e_dual_float"] = float(Fraction(c["e_dual_rational"]))
    return cid._rehash(c)

m1 = scale(valid, Fraction(1, 2))
r1 = cid.verify_dual_certificate(m1)
print("M-WP4-1 couplings halved:", r1["status"], "claimed lower bound", m1["e_dual_float"], "> true ground of the real instance?", m1["e_dual_float"] > e_true)

m2 = copy.deepcopy(valid)
last = len(m2["edges"]) - 1
used = any(int(me["edge_idx"]) == last for m in m2["motifs"] for me in m["edges"])
m2["edges"] = m2["edges"][:-1]; m2["couplings"] = m2["couplings"][:-1]
dropped_res = Fraction(m2["residuals"][-1]); m2["residuals"] = m2["residuals"][:-1]
m2["e_dual_rational"] = str(Fraction(m2["e_dual_rational"]) + abs(dropped_res)); m2["e_dual_float"] = float(Fraction(m2["e_dual_rational"]))
m2 = cid._rehash(m2)
try:
    r2 = cid.verify_dual_certificate(m2)
    print("M-WP4-2 last edge dropped (edge used by a motif:", used, "):", r2["status"], r2.get("reason", "")[:90])
except Exception as exc:
    print("M-WP4-2 last edge dropped (edge used by a motif:", used, "): verifier RAISED", type(exc).__name__, exc, "(not fail-closed)")
