"""Local Shapley marginal loss reduction & energy-efficiency allocator with monotone ratchet.

Clean-room MIT implementation matching `docs/IMPLEMENTATION_PLAN.md` §4.2.4:
  - Evaluates marginal validation-loss drop `phi_i = E_pi[L(S) - L(S ∪ {i})]` across exact
    permutations (`M <= 6`) or stratified Monte-Carlo permutations (`M > 6`).
  - Computes marginal energy efficiency `eta_i = max(phi_i, 0) / E_i`.
  - Monotone ratchet: any peer with `phi_i <= 0` receives strict weight `0.0`.
"""

from __future__ import annotations

from dataclasses import dataclass
import itertools
from typing import Callable
import numpy as np


@dataclass(frozen=True)
class ShapleyAllocation:
    shapley_phi: list[float]
    eta_per_joule: list[float]
    weights: list[float]
    excluded_peers: list[int]


def allocate_shapley_energy(
    peer_deltas: list[np.ndarray],
    peer_joules: list[float],
    val_loss_fn: Callable[[np.ndarray], float],
    max_exact_peers: int = 6,
    mc_permutations: int = 32,
    seed: int = 20261228,
) -> ShapleyAllocation:
    """Compute monotone-ratcheted Shapley energy allocation across `M` peer adapter deltas."""
    m = len(peer_deltas)
    if m == 0 or len(peer_joules) != m:
        raise ValueError("peer_deltas and peer_joules must have matching non-zero length")
    for e_j in peer_joules:
        if e_j <= 0.0:
            raise ValueError("Peer energy expenditure must be strictly positive")

    zero_delta = np.zeros_like(peer_deltas[0], dtype=np.float64)
    cache: dict[tuple[int, ...], float] = {(): float(val_loss_fn(zero_delta))}

    def coalition_loss(indices: tuple[int, ...]) -> float:
        key = tuple(sorted(indices))
        if key not in cache:
            agg = np.mean([peer_deltas[idx] for idx in key], axis=0)
            cache[key] = float(val_loss_fn(agg))
        return cache[key]

    if m <= max_exact_peers:
        perms = [tuple(p) for p in itertools.permutations(range(m))]
    else:
        rng = np.random.default_rng(seed)
        perms = [tuple(int(x) for x in rng.permutation(m)) for _ in range(mc_permutations)]

    phi = np.zeros(m, dtype=np.float64)
    for perm in perms:
        prefix: list[int] = []
        prev_loss = coalition_loss(())
        for peer_idx in perm:
            prefix.append(peer_idx)
            new_loss = coalition_loss(tuple(prefix))
            # Positive phi_i means adding peer_idx REDUCED validation loss
            phi[peer_idx] += prev_loss - new_loss
            prev_loss = new_loss
    phi /= float(len(perms))

    # Monotone ratchet: exclude any peer with phi_i <= 0
    positive_phi = np.where(phi > 0.0, phi, 0.0)
    eta = positive_phi / np.asarray(peer_joules, dtype=np.float64)
    eta_sum = float(np.sum(eta))
    if eta_sum > 0.0:
        weights = eta / eta_sum
    else:
        weights = np.zeros(m, dtype=np.float64)

    excluded = [i for i in range(m) if phi[i] <= 0.0]
    return ShapleyAllocation(
        shapley_phi=[float(x) for x in phi],
        eta_per_joule=[float(x) for x in eta],
        weights=[float(x) for x in weights],
        excluded_peers=excluded,
    )
