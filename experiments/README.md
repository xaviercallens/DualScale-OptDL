# Prototypes Exploratoires (`experiments/`)

> **Statut actuel (`v0.1.0-exploratory`) :** aucun code expérimental n'a encore été exécuté dans ce dossier. Conformément à [`AGENTS.md`](../AGENTS.md), **aucun script expérimental ne doit être ajouté ici avant que son manifeste `prereg/DSDL-WP*.json` correspondant n'ait été validé, committé et taggé dans Git.**

## Organisation prévue des sous-dossiers exploratoires (≤ 8 Go VRAM)

| Sous-dossier prévu | Lot associé | Rôle exploratoire dans `DualScale-OptDL` | Dépôt amont de référence |
|---|---|---|---|
| `experiments/wp1_born_xy_crosscheck/` | **WP1a** | Rejeu numérique descriptif 50 chiffres (`mpmath`) du 4-cycle pondéré et de l'anneau XY/Josephson sous flux $\Phi \in [0, \pi]$ (`DSDL-WP1-01`) | `SocrateAI-Scientific-FrustratedOptimality` |
| `experiments/wp2_grokking_occam_probe/` | **WP2 (pilote N5-A)** | Mini-banc rapide sous 2 Go VRAM : addition modulaire $\bmod 97$ (Transformer 2 couches, 10 graines) testant la sonde `ggn_slq_probe` et le filtre SVD $\sigma(t)$ avant intégration complète dans `HiveMind` | `HiveMind` + `OptimalEnergyAI` |
| `experiments/wp4a_hodge_pignn/` | **WP4a** | Prototype PyTorch autonome `HodgeProjectionLayer` ($\mathbb{Z}_2$-invariant) + `Hodge-PI-GNN` comparé à `PI-GNN`, `Greedy` et `Simulated Annealing / Parallel Tempering` sur Max-Cut $d$-régulier et Edwards–Anderson 2D/3D | `SocrateAI-Scientific-FrustratedOptimality` + `xgudhi-devel` |
| `experiments/wp4b_certified_realnvp_ising/` | **WP4b** | Prototype RealNVP léger sur Ising frustré $n \in \{12, 16, 20, 24\}$ interfacé avec l'arithmétique d'intervalles (`Iv` / `Arb`), `leanflow_mcp.lean.certify` et `GWAYA` | `SocrateAI-Numerica` + `LeanFlow` + `GWAYA-GwenLayaOpenModel` |
