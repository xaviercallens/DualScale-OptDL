"""WP4: Z2-Equivariant Hodge-PI-GNN and Fail-Closed Dual/Interval Ising Certification (`DSDL-WP4-01`)."""

from .complex2d import (
    SignedComplex2D,
    apply_z2_gauge,
    build_ea_2d_torus,
    build_frustrated_3regular,
    ising_discrete_energy,
)
from .hodge_pignn import (
    HodgePIGNN,
    StandardGaugeBlindPIGNN,
    greedy_one_two_flip,
    parallel_tempering_sa,
)
from .certified_ising_dual import (
    OutwardIv,
    DyadicRealNVP,
    build_certified_ising_bracket,
    generate_ten_adversarial_certificates,
    verify_dual_certificate,
)

__all__ = [
    "SignedComplex2D",
    "apply_z2_gauge",
    "build_ea_2d_torus",
    "build_frustrated_3regular",
    "ising_discrete_energy",
    "HodgePIGNN",
    "StandardGaugeBlindPIGNN",
    "greedy_one_two_flip",
    "parallel_tempering_sa",
    "OutwardIv",
    "DyadicRealNVP",
    "build_certified_ising_bracket",
    "generate_ten_adversarial_certificates",
    "verify_dual_certificate",
]
