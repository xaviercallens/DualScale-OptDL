import sys; sys.path.insert(0,sys.argv[1])
import experiments.wp14_gauss_bonnet_eisenstein.gauss_bonnet_eisenstein as g
r=g.run_wp14_gauss_bonnet_eisenstein_study(run_lean_kernel=True); print(r["h1_lean"]["lean_kernel_executed"],"core",r["core_sha256"],"summary",r["summary_sha256"],r["h1_lean_invariants"])
