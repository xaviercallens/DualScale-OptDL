#!/usr/bin/env python3
"""Consigne C (WP5) : calculs du relecteur. Usage : wp5_independant.py RACINE PARTIE [PARTIE...]

RACINE : racine du dépôt à relire (tag ou main). Parties sans réseau : fibo cols yukawa yukawa_long.
Parties avec données (DSDL_DATA_CACHE_DIR) : energie spins mutants g14 uc1.
Une ligne JSON par résultat.
"""
import copy
import hashlib
import inspect
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from experiments.wp4_frustrated_ising import certified_ising_dual as cid  # noqa: E402
from experiments.wp4_frustrated_ising import hodge_pignn as hp  # noqa: E402
from experiments.wp5_public_use_cases import dataset_loader as dl  # noqa: E402
from experiments.wp5_public_use_cases import uc1_hf_optdigits_federated as uc1  # noqa: E402
from experiments.wp5_public_use_cases import uc2_zenodo_thomson_sphere as uc2  # noqa: E402
from experiments.wp5_public_use_cases import uc3_hf_ising_and_gset_maxcut as uc3  # noqa: E402

B = 20261228


def out(partie, **kv):
    print(json.dumps({"partie": partie, **kv}, default=float), flush=True)


# ---------- UC2 ----------
def energie_et_force(p):
    """Énergie (math.fsum, exacte à l'arrondi final) et force tangentielle, code neuf."""
    n, sommes = len(p), []
    g = np.zeros_like(p)
    for i in range(n):
        d = p[i] - p
        r2 = np.einsum("ij,ij->i", d, d)
        r2[i] = np.inf
        sommes.append(math.fsum((1.0 / np.sqrt(r2[i + 1:])).tolist()))
        g[i] = -(d * (r2 ** -1.5)[:, None]).sum(0)
    g -= (g * p).sum(1, keepdims=True) * p
    return math.fsum(sommes), g


def formules(n):
    return {
        "code(-0.55230,+0.068)": 0.5 * n * n - 0.55230 * n ** 1.5 + 0.068 * n ** 0.5,
        "(-0.5523,+0.0689)": 0.5 * n * n - 0.5523 * n ** 1.5 + 0.0689 * n ** 0.5,
        "constante_conjecturee(-0.5530512933)": 0.5 * n * n - 0.5530512933 * n ** 1.5,
    }


def rapport_energie(nom, p):
    e, g = energie_et_force(p)
    n = len(p)
    out(nom, n=n, energie=e, ecart_sphere=float(np.abs(np.linalg.norm(p, axis=1) - 1).max()),
        force_rms_sur_n=float(np.sqrt((g ** 2).sum(1).mean()) / n),
        erreurs_relatives={k: abs(e - v) / v for k, v in formules(n).items()})


def fibo():
    n = 5000
    i = np.arange(n)
    z = 1 - (2 * i + 1) / n
    phi = i * np.pi * (3 - math.sqrt(5))
    r = np.sqrt(1 - z * z)
    p = np.stack([r * np.cos(phi), r * np.sin(phi), z], 1)
    rapport_energie("fibonacci_sans_optimisation", p)
    q = np.random.default_rng(B).standard_normal((n, 3))
    rapport_energie("points_uniformes", q / np.linalg.norm(q, axis=1, keepdims=True))


def energie():
    txt = dl.load_verified_dataset("zenodo_thomson_5000").decode_utf8()
    rapport_energie("zenodo_5000", np.array([[float(x) for x in s.split()] for s in txt.splitlines() if s.strip()]))


def cols():
    for r in uc2.run_thomson_saddle_escape_benchmark(B):
        out("cols_du_lot", n=r["n_particles"], ecart_sonde=r["dualscale_abs_gap"], evals_sonde=r["dualscale_evals"],
            ecart_sans_sonde=r["first_order_abs_gap"], evals_sans_sonde=r["first_order_evals"])
    for n, e_star in uc2.CAMBRIDGE_THOMSON_EXACT_OPTIMA.items():
        for depart in ("col+secousse_1e-3", "points_aleatoires"):
            ecarts = []
            for s in range(20):
                rng = np.random.default_rng(1000 + s)
                bruit = rng.standard_normal((n, 3))
                p = uc2.build_exact_symmetry_saddle(n) + 1e-3 * bruit if depart.startswith("col") else bruit
                _, e, _ = uc2._riemannian_bb_descent(p, max_evals=900)
                ecarts.append(abs(e - e_star))
            out("cols_sans_sonde", n=n, depart=depart, reussites_1e6=sum(x <= 1e-6 for x in ecarts), sur=20,
                ecart_median=float(np.median(ecarts)))


def yukawa():
    for base, nom in ((B, "graines_du_lot(+900)"), (B - 900, "graines_prereg")):
        y = uc2.run_yukawa_spherical_jamming_benchmark(base_seed=base)
        p = y["per_seed_energies"]
        h = []
        for s in range(12):  # homotopie sans sonde hessienne, même budget
            pos, used = uc2._clustered_polar_init(64, np.random.default_rng(base + 900 + s)), 0
            for k, b in ((0.0, 95), (1.5, 85), (3.0, 85)):
                pos, _, ev = uc2._riemannian_bb_descent(pos, max_evals=b, kappa=k)
                used += ev
            h.append(uc2._riemannian_bb_descent(pos, max_evals=420 - used, kappa=4.5)[1])
        d, t, q = (np.array(p[k]) for k in ("dualscale_homotopy", "thermal_anneal", "direct_quench"))
        out("yukawa", graines=nom, direct=q.mean(), thermique=t.mean(), homotopie=d.mean(), homotopie_sans_sonde=np.mean(h),
            gagne_contre_direct=int((d < q - 1e-9).sum()), gagne_contre_thermique=int((d < t - 1e-9).sum()), sur=12)


def yukawa_long():
    """120 graines nouvelles, appariées : l'écart homotopie - trempe directe est-il distinct de zéro ?"""
    d, q = [], []
    for g in range(10):
        p = uc2.run_yukawa_spherical_jamming_benchmark(base_seed=500_000 + 12 * g)["per_seed_energies"]
        d += p["dualscale_homotopy"]
        q += p["direct_quench"]
    x = np.array(d) - np.array(q)
    out("yukawa_120_graines", ecart_moyen=x.mean(), erreur_type=x.std(ddof=1) / len(x) ** 0.5,
        homotopie_gagne=int((x < -1e-9).sum()), egalite=int((abs(x) <= 1e-9).sum()), sur=len(x), ecart_type_direct=np.std(q))


# ---------- UC3 ----------
def lire(cle):
    L = [s.split() for s in dl.load_verified_dataset(cle).decode_utf8().splitlines() if s.strip()]
    return int(L[0][0]), [(int(a) - 1, int(b) - 1, Fraction(c)) for a, b, c in (x[:3] for x in L[1:])]


def spins():
    for s in range(10):
        n, ar = lire(f"hf_ising_bcqs16_seed{s}")
        den = math.lcm(*[w.denominator for *_, w in ar])
        m = np.arange(1 << (n - 1), dtype=np.int64)
        x = [1 - 2 * ((m >> i) & 1) for i in range(n)]
        e = np.zeros(len(m), dtype=np.int64)
        for u, v, w in ar:
            e -= int(w * den) * x[u] * x[v]
        e0 = Fraction(int(e.min()), den)
        cpx, fr = uc3.parse_public_ising_or_maxcut(dl.load_verified_dataset(f"hf_ising_bcqs16_seed{s}").decode_utf8(), "x")
        c = uc3.build_rational_certified_ising_bracket(cpx, fr, seed=B + s)
        out("spins16", graine=s, n=n, aretes=len(ar), denominateur=den, e0=float(e0), e0_lot=c["e_gs_exact"],
            accord=abs(float(e0) - c["e_gs_exact"]) < 1e-12, duale=c["e_dual_float"], sup=c["f_var_upper"],
            duale_sous_e0=Fraction(c["e_dual_rational"]) <= e0, l1=-float(sum(abs(w) for *_, w in ar)))


def resceller(c):
    c = {k: v for k, v in c.items() if k != "payload_sha256"}
    c["payload_sha256"] = hashlib.sha256(json.dumps(c, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return c


def mutants():
    for s in range(10):
        cpx, fr = uc3.parse_public_ising_or_maxcut(dl.load_verified_dataset(f"hf_ising_bcqs16_seed{s}").decode_utf8(), "x")
        ok = uc3.build_rational_certified_ising_bracket(cpx, fr, seed=B + s)
        gs, res = ok["e_gs_exact"], {"original": ok}
        a, gain = copy.deepcopy(ok), Fraction(0)  # M1 : boucles u=u, étrangères aux arêtes, qui gonflent la borne duale
        for k, r in enumerate(Fraction(x) for x in ok["residuals"]):
            if r < 0:
                u = a["edges"][k][0]
                a["motifs"].append({"motif_id": 1000 + k, "vertices": [u], "weight": str(-r), "e_min": "1",
                                    "edges": [{"edge_idx": k, "u": u, "v": u, "j_motif": "-1"}]})
                a["residuals"][k] = "0"
                gain -= 2 * r
        a["e_dual_rational"] = str(Fraction(a["e_dual_rational"]) + gain)
        a["e_dual_float"] = float(Fraction(a["e_dual_rational"]))
        res["M1_duale_gonflee"] = resceller(a)
        b = copy.deepcopy(a)  # M2 : M1, avec les autres champs relevés pour rester cohérents
        b["e_gs_exact"] = b["e_best_spin"] = b["f_var_upper"] = max(b["e_dual_float"], b["f_var_upper"])
        res["M2_duale_gonflee_coherente"] = resceller(b)
        d = copy.deepcopy(ok)  # M3 : borne supérieure abaissée sous le vrai minimum
        d["f_var_upper"] = (gs + d["e_dual_float"]) / 2
        d["f_var_interval"] = [d["f_var_upper"] - 1, d["f_var_upper"]]
        res["M3_sup_sous_e0"] = resceller(d)
        f = copy.deepcopy(ok)  # M4 : e_best_spin inventé, sans spins à l'appui
        f["e_best_spin"] = (gs + f["f_var_upper"]) / 2
        res["M4_e_best_spin_invente"] = resceller(f)
        g = copy.deepcopy(ok)  # M5 : énergie fondamentale fausse
        g["e_gs_exact"] = (gs + g["e_dual_float"]) / 2
        res["M5_e_gs_faux"] = resceller(g)
        out("mutants", graine=s, e0=gs, statuts={k: cid.verify_dual_certificate(v)["status"] for k, v in res.items()},
            motifs={k: cid.verify_dual_certificate(v)["reason"][:70] for k, v in res.items()},
            duale_M1=a["e_dual_float"], M1_au_dessus_de_e0=a["e_dual_float"] > gs)
    # Contrôle négatif de NC4 du lot, pour mémoire
    cpx, fr = uc3.parse_public_ising_or_maxcut(dl.load_verified_dataset("hf_ising_bcqs16_seed0").decode_utf8(), "x")
    c = uc3.build_rational_certified_ising_bracket(cpx, fr, seed=B)
    out("nc4_du_lot", motifs={k: cid.verify_dual_certificate(v).get("reason") for k, v in cid.generate_ten_adversarial_certificates(c)})


def relaxer(J, logits, n_iters, lr, homotopie):
    for t in range(n_iters):
        sg = 0.5 * (1 + math.cos(math.pi * t / (n_iters - 1)))
        T = 0.55 * sg - 0.12 * (1 - sg) if homotopie else 0.0
        m = np.tanh(logits)
        logits = np.clip(logits - lr * (-(J @ m) + T * logits) * (1 - m * m), -6.5, 6.5)
    return np.where(np.tanh(logits) >= 0, 1, -1)


def logits_standard(J):
    """Départ du réseau standard du lot, sans sa relaxation (n_iters=0)."""
    n, d = len(J), 8
    bk, a = hp._deterministic_weight_bank(B, d), np.abs(J)
    q = 1 / np.sqrt(np.maximum(a.sum(1), 1))
    a = a * q[:, None] * q[None]
    h = np.sin(0.37 * (np.arange(n)[:, None] + 1.0) * np.arange(1, d + 1)[None])
    h = np.tanh(h @ bk["w_self_1"] + a @ h @ bk["w_msg_1"])
    h = np.tanh(h @ bk["w_self_2"] + a @ h @ bk["w_msg_2"])
    return 0.35 * (h @ bk["w_readout"])


def matrice(ar, n, signe):
    J = np.zeros((n, n))
    for u, v, w in ar:
        J[u, v] = J[v, u] = signe * float(w)
    return J


def g14():
    n, ar = lire("stanford_gset_g14")
    out("g14_lu", n=n, aretes=len(ar), distinctes=len({(min(u, v), max(u, v)) for u, v, _ in ar}), poids=sorted({float(w) for *_, w in ar}))
    J = matrice(ar, n, -1)
    coupe = lambda x: int(sum(x[u] != x[v] for u, v, _ in ar))
    G1, G2, RH, H0 = [], [], [], []
    for s in range(20):
        rng = np.random.default_rng(s)
        x = np.zeros(n)
        for i in rng.permutation(n):  # glouton : une seule passe, chaque sommet du côté opposé à la majorité
            x[i] = 1 if J[i] @ x > 0 else -1
        G1.append(coupe(x))
        while True:
            k = [i for i in range(n) if x[i] * (J[i] @ x) < 0]
            if not k:
                break
            for i in k:
                if x[i] * (J[i] @ x) < 0:
                    x[i] = -x[i]
        G2.append(coupe(x))
        z = 0.1 * rng.standard_normal(n)
        RH.append(coupe(relaxer(J, z, 120, 0.08, True)))
        H0.append(coupe(relaxer(J, z, 120, 0.08, False)))
    r = lambda v: {"min": min(v), "moyenne": float(np.mean(v)), "max": max(v)}
    out("g14_glouton_une_passe", **r(G1))
    out("g14_glouton+1flip", **r(G2))
    out("g14_sans_reseau_homotopie", **r(RH))
    out("g14_sans_reseau_sans_homotopie", **r(H0))
    z = logits_standard(J)
    out("g14_reseau_standard", sans_homotopie=coupe(relaxer(J, z, 120, 0.08, False)), avec_homotopie=coupe(relaxer(J, z, 120, 0.08, True)))
    cpx, _ = uc3.parse_public_ising_or_maxcut(dl.load_verified_dataset("stanford_gset_g14").decode_utf8(), "g", 5, True)
    for g in range(3):
        ds = [[coupe(c(d_hidden=8, weight_seed=w).solve(cpx, n_iters=120, lr=0.08).spins) for w in range(B + 10 * g, B + 10 * g + 4)]
              for c in (hp.StandardGaugeBlindPIGNN, hp.HodgePIGNN)]
        out("g14_autres_poids", standard=ds[0], hodge=ds[1])
    eS, eSH, eH, eR, eopt = [], [], [], [], []
    for s in range(10):
        n, ar = lire(f"hf_ising_bcqs36_seed{s}")
        J = matrice(ar, n, 1)
        en = lambda x: float(-0.5 * x @ J @ x)
        z = logits_standard(J)
        eS.append(en(relaxer(J, z, 120, 0.14, False)))
        eSH.append(en(relaxer(J, z, 120, 0.14, True)))
        eR.append(np.mean([en(relaxer(J, 0.1 * np.random.default_rng(k).standard_normal(n), 120, 0.14, True)) for k in range(20)]))
        cpx, _ = uc3.parse_public_ising_or_maxcut(dl.load_verified_dataset(f"hf_ising_bcqs36_seed{s}").decode_utf8(), "b")
        eH.append(hp.HodgePIGNN(d_hidden=8, weight_seed=B).solve(cpx, n_iters=120, lr=0.14).discrete_energy)
        best = 1e9
        for k in range(300):
            x = np.random.default_rng(k).choice([-1.0, 1.0], n)
            while (bad := x * (J @ x)).min() < -1e-12:
                x[bad.argmin()] *= -1
            best = min(best, en(x))
        eopt.append(best)
    out("bcqs36", standard=np.mean(eS), standard_avec_homotopie=np.mean(eSH), hodge=np.mean(eH), sans_reseau_homotopie=np.mean(eR),
        glouton_300_departs=np.mean(eopt), hodge_gagne=int(sum(a < b - 1e-9 for a, b in zip(eH, eS))), sur=10)


# ---------- UC1 ----------
def uc1_():
    sp = uc1.load_optdigits_splits()
    out("uc1_donnees", lignes_test_deja_en_train=int(sum(any((r == t).all() for t in sp.x_train) for r in sp.x_test)),
        classes_test=np.bincount(sp.y_test).tolist())
    src = inspect.getsource(uc1._run_federated_arm)
    assert src.count("byz_raw = -3.0 *") == 1 and src.count("agg_delta = np.mean(tx_deltas, axis=0)") == 1

    def bras(facteur=3.0, mediane=False):
        t = src.replace("byz_raw = -3.0 *", f"byz_raw = -{facteur} *")
        if mediane:
            t = t.replace("agg_delta = np.mean(tx_deltas, axis=0)", "agg_delta = np.median(tx_deltas, axis=0)")
        esp = dict(vars(uc1))
        exec(compile(t, "bras", "exec"), esp)
        return esp["_run_federated_arm"]

    plans = [
        ("propre_filtre", 3.0, False, True, True, False), ("propre_mono", 3.0, False, False, True, False),
        ("byz3_filtre+cliquet", 3.0, False, True, True, True), ("byz3_mono+cliquet", 3.0, False, False, True, True),
        ("byz3_mono_moyenne", 3.0, False, False, False, True), ("byz3_filtre_moyenne", 3.0, False, True, False, True),
        ("byz3_mono_mediane", 3.0, True, False, False, True),
        ("byz1_filtre+cliquet", 1.0, False, True, True, True), ("byz1_mono+cliquet", 1.0, False, False, True, True),
        ("byz1_mono_moyenne", 1.0, False, False, False, True),
    ]
    for nom, f, med, ds, sh, byz in plans:
        R = [bras(f, med)(sp, seed=B + s, use_dualscale=ds, use_shapley_ratchet=sh, inject_byzantine=byz) for s in range(5)]
        out("uc1", bras=nom, exactitude=np.mean([r["test_acc"] for r in R]), par_graine=[r["test_acc"] for r in R],
            lambda_max=np.mean([r["ggn_lambda_max"] for r in R]), exclusion=[r["byzantine_exclusion_rate"] for r in R])
    R = []
    for s in range(5):
        a, b, c = uc1._init_base_and_lora(B + s)
        R.append(uc1.forward_loss_and_acc(a, b, c, sp.x_test, sp.y_test)[1])
    out("uc1_sans_apprentissage", exactitude=np.mean(R), par_graine=R)


PARTIES = dict(fibo=fibo, cols=cols, yukawa=yukawa, yukawa_long=yukawa_long, energie=energie, spins=spins, mutants=mutants, g14=g14, uc1=uc1_)
if __name__ == "__main__":
    for nom in sys.argv[2:]:
        PARTIES[nom]()
