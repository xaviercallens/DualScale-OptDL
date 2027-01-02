"""WP15 contre recuit : ecarts apparies par strate, puis recuit a budget plus grand sur maille 8. usage: wp15_recuit.py <arbre>"""
import sys; sys.path.insert(0,sys.argv[1])
import time,numpy as np, experiments.wp15_ihara_tap_highgirth.ihara_tap_highgirth as m
w=m.SparseIharaTAPPIGNN(8,use_ihara=True,use_tap=True); B=m._build_large_stratum_instance; S=m.WP12_SEED
T=[("EA2D_Torus_256",[(B(k)[1],S+2000+k) for k in range(16)]),("EA3D_Torus_512",[(B(20+k)[1],S+2020+k) for k in range(16)]),("CubicPlaquette_256",[(B(40+k)[1],S+2040+k) for k in range(16)]),("Reg8_HighGirth6_512",[(B(60+k)[1],S+2060+k) for k in range(16)]),("Cubic_Girth8_256",[(m.build_cubic_girth8_instance(k),m.BASE_SEED+9000+k) for k in range(16)])]
for n,I in T:
    t0=time.time(); g=np.array([w.solve(c,110).discrete_energy for c,_ in I]); tg=time.time()-t0; t0=time.time(); a=np.array([m.sparse_greedy_and_sa(c,s,n_sweeps=110)[1] for c,s in I]); ta=time.time()-t0
    d=a-g; print(f"{n:22s} SA-WP15 {d.mean():+8.3f} err.std {d.std(ddof=1)/4:6.3f} | WP15 meilleur {int((d>0).sum())}/16, egal {int((d==0).sum())} | s/inst reseau {tg/16:.3f} recuit {ta/16:.3f}",flush=True)
    if "Girth8" in n:
        for k in (220,440,1100): a=np.array([m.sparse_greedy_and_sa(c,s,n_sweeps=k)[1] for c,s in I]); print(f"   recuit {k} balayages : SA-WP15 {(a-g).mean():+.3f}, WP15 meilleur {int((a>g).sum())}/16",flush=True)
