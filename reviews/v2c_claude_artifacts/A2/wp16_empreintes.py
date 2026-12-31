"""PR 65 : empreintes et verdict WP16. usage: <arbre> <1|0 noyau>"""
import sys; sys.path.insert(0,sys.argv[1]); import experiments.wp16_g4_triplet_capstone.g4_triplet_capstone as g
r=g.run_wp16_g4_capstone_study(run_lean_kernel=sys.argv[2]=="1"); print(r["verdict"],"core",r["core_sha256"],"summary",r["summary_sha256"]); print(r["h1_ablation"]["mean_mse_arms"],r["h1_ablation"]["clean_mse_arms"],{k:r["h2_wreath_lean"][k] for k in ("lean_verified","lean_kernel_executed","theorems_checked","lean_mutants_rejected","status_tag")},r["h3_triplets"])
