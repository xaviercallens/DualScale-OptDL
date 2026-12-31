"""PR 65 : H1 de WP16 sur 16 essais neufs (autres graines, memes reglages Arm-0). usage: <arbre> <decalage>"""
import sys; sys.path.insert(0,sys.argv[1]); import experiments.wp16_g4_triplet_capstone.g4_triplet_capstone as g
o=int(sys.argv[2]); rs=tuple(g.BASE_SEED+x for x in (710,720,730)); R=[g._simulate_4arm_trial(g.BASE_SEED+o+i,i>=8,1.0,0.05,rs) for i in range(16)]
c=R[:8]; W=lambda L,a,b:sum(r["mse"][a]<r["mse"][b] for r in L)
print("decalage",o,"A1<A0 propre",W(c,1,0),"/8 A2<A1 propre",W(c,2,1),"/8 A3<A0",W(R,3,0),"/16 poison exclu",sum(r["poison_w0"]==0 for r in R[8:]),"/8 GGN",round(sum(r["ggn_ratio"] for r in c)/8,3),"rot",round(max(r["rot_spread"] for r in c),4),"A3<A2 propre",W(c,3,2),"attaque",W(R[8:],3,2))
