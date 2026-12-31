"""Mutants du relecteur. Usage : python3 mutants.py ARBRE NOM DEST ; écrit un arbre muté dans DEST (à créer vide)."""
import pathlib, shutil, sys
F = "experiments/wp13_parrinello_rahman_swarm/parrinello_rahman_swarm.py"
MUT = {
 "M1_aire_non_conservee": ("b_cand * math.sqrt(v0 / det_c)", "b_cand * 1.0"),
 "M2_reduction_sans_suivi_des_positions": ("s[:, 0] = np.mod(s[:, 0] + q * s[:, 1], 1.0)", "pass"),
 "M3_budget_depasse_de_200": ("CELL_BUDGET - used_tot - 1)", "CELL_BUDGET + 200 - used_tot - 1)"),
 "M4_compteur_de_defauts_nul": ("return int(np.sum(np.sum((d > 0.55) & (d < 1.32), axis=1) != 6))", "return 0"),
 "M5_reponse_exacte_sans_bruit": ("rng.uniform(-0.055, 0.055, size=(n_part, 2))", "0.0"),
}
if __name__ == "__main__":
    src, name, dst = sys.argv[1:]
    shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git", ".lake", "target", "__pycache__"))
    p = pathlib.Path(dst) / F; t = p.read_text(); a, b = MUT[name]; assert t.count(a) == 1, name; p.write_text(t.replace(a, b))
