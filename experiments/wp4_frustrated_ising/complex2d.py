"""Cellular 2-complex builder, discrete Hodge operators, and Z2 gauge transformations for signed Ising graphs.

Ising Hamiltonian sign convention:
    E(sigma; J) = - sum_{e=(u,v) in E} J_e * sigma_u * sigma_v,   sigma_u in {-1, +1}.
    - J_e > 0: ferromagnetic bond (minimized when sigma_u == sigma_v).
    - J_e < 0: antiferromagnetic bond (minimized when sigma_u == -sigma_v).

Under a vertex Z2 gauge vector s in {-1, +1}^|V|:
    J_e^(s) = s_u * s_v * J_e,   sigma_u^(s) = s_u * sigma_u  ==>  E(sigma^(s); J^(s)) == E(sigma; J),
and every closed cycle face f has gauge-invariant holonomy Phi_f(J) = prod_{e in df} sgn(J_e) in {-1, +1}.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class SignedComplex2D:
    """2-complex (V, E, F) equipped with signed edge couplings J in R^|E|."""

    name: str
    n_vertices: int
    edges: tuple[tuple[int, int], ...]  # canonical u < v
    faces: tuple[tuple[int, ...], ...]  # cyclic vertex order (v_0, v_1, ..., v_{k-1})
    couplings: np.ndarray  # float64 shape (|E|,)

    @property
    def n_edges(self) -> int:
        return len(self.edges)

    @property
    def n_faces(self) -> int:
        return len(self.faces)

    def boundary_b1(self) -> np.ndarray:
        """Vertex-edge incidence matrix B1 in R^{|V| x |E|} ((B1 v)_u = d0^*)."""
        b1 = np.zeros((self.n_vertices, self.n_edges), dtype=np.float64)
        for e_idx, (u, v) in enumerate(self.edges):
            b1[u, e_idx] = -1.0
            b1[v, e_idx] = 1.0
        return b1

    def boundary_b2(self) -> np.ndarray:
        """Edge-face boundary matrix B2 in R^{|E| x |F|} satisfying B1 @ B2 == 0."""
        edge_map = {(min(u, v), max(u, v)): (idx, 1.0 if u < v else -1.0) for idx, (u, v) in enumerate(self.edges)}
        b2 = np.zeros((self.n_edges, self.n_faces), dtype=np.float64)
        for f_idx, cyc in enumerate(self.faces):
            k = len(cyc)
            for pos in range(k):
                a = cyc[pos]
                b = cyc[(pos + 1) % k]
                e_idx, e_sgn = edge_map[(a, b) if a < b else (b, a)]
                orient = 1.0 if a < b else -1.0
                b2[e_idx, f_idx] += orient * e_sgn
        return b2

    def hodge_1_laplacian(self) -> np.ndarray:
        """Discrete Hodge 1-Laplacian L1 = B1^T B1 + B2 B2^T on 1-cochains."""
        b1 = self.boundary_b1()
        b2 = self.boundary_b2()
        return (b1.T @ b1) + (b2 @ b2.T)

    def connected_components(self) -> int:
        adj: list[list[int]] = [[] for _ in range(self.n_vertices)]
        for u, v in self.edges:
            adj[u].append(v)
            adj[v].append(u)
        seen = [False] * self.n_vertices
        comps = 0
        for root in range(self.n_vertices):
            if not seen[root]:
                comps += 1
                q = deque([root])
                seen[root] = True
                while q:
                    cur = q.popleft()
                    for nxt in adj[cur]:
                        if not seen[nxt]:
                            seen[nxt] = True
                            q.append(nxt)
        return comps

    def betti_1_graph(self) -> int:
        """Graph first Betti number beta_1(G) = |E| - |V| + c."""
        return self.n_edges - self.n_vertices + self.connected_components()

    def plaquette_holonomies(self) -> np.ndarray:
        """Gauge-invariant Z2 plaquette holonomy Phi_f = prod_{e in df} sgn(J_e) in {-1, +1}."""
        edge_map = {(min(u, v), max(u, v)): idx for idx, (u, v) in enumerate(self.edges)}
        hol = np.ones(self.n_faces, dtype=np.float64)
        for f_idx, cyc in enumerate(self.faces):
            prod = 1.0
            k = len(cyc)
            for pos in range(k):
                a = cyc[pos]
                b = cyc[(pos + 1) % k]
                key = (a, b) if a < b else (b, a)
                val = self.couplings[edge_map[key]]
                prod *= 1.0 if val >= 0.0 else -1.0
            hol[f_idx] = prod
        return hol

    def edge_frustration_density(self) -> np.ndarray:
        """Gauge-invariant per-edge frustration ratio in [0, 1] from incident faces."""
        if self.n_faces == 0:
            return np.zeros(self.n_edges, dtype=np.float64)
        hol = self.plaquette_holonomies()
        frust_face = 0.5 * (1.0 - hol)  # 1.0 if frustrated (Phi_f == -1), 0.0 if balanced
        inc = np.abs(self.boundary_b2())  # shape (|E|, |F|)
        counts = np.sum(inc, axis=1)
        numer = inc @ frust_face
        out = np.zeros(self.n_edges, dtype=np.float64)
        mask = counts > 0
        out[mask] = numer[mask] / counts[mask]
        return out


def ising_discrete_energy(cpx: SignedComplex2D, spins: np.ndarray) -> float:
    """Compute discrete Ising energy E(sigma; J) = - sum_{(u,v)} J_{uv} sigma_u sigma_v."""
    s = np.where(np.asarray(spins, dtype=np.float64) >= 0.0, 1.0, -1.0)
    u_idx = np.fromiter((e[0] for e in cpx.edges), dtype=np.int64, count=cpx.n_edges)
    v_idx = np.fromiter((e[1] for e in cpx.edges), dtype=np.int64, count=cpx.n_edges)
    return float(-np.sum(cpx.couplings * s[u_idx] * s[v_idx]))


def apply_z2_gauge(cpx: SignedComplex2D, gauge_s: np.ndarray) -> SignedComplex2D:
    """Transform J_{uv} -> s_u * s_v * J_{uv} for s in {-1, +1}^|V|."""
    s = np.asarray(gauge_s, dtype=np.float64)
    if s.shape != (cpx.n_vertices,) or not np.all(np.isin(s, (-1.0, 1.0))):
        raise ValueError("gauge_s must have shape (n_vertices,) with entries in {-1, +1}")
    u_idx = np.fromiter((e[0] for e in cpx.edges), dtype=np.int64, count=cpx.n_edges)
    v_idx = np.fromiter((e[1] for e in cpx.edges), dtype=np.int64, count=cpx.n_edges)
    new_j = cpx.couplings * (s[u_idx] * s[v_idx])
    return SignedComplex2D(
        name=f"{cpx.name}_gauged",
        n_vertices=cpx.n_vertices,
        edges=cpx.edges,
        faces=cpx.faces,
        couplings=new_j,
    )


def build_ea_2d_torus(side: int, rng: np.random.Generator, name: str = "EA2D") -> SignedComplex2D:
    """Build periodic L x L 2D Edwards-Anderson +-J torus with all L^2 elementary C4 plaquettes."""
    n_v = side * side

    def vid(r: int, c: int) -> int:
        return (r % side) * side + (c % side)

    edge_set: set[tuple[int, int]] = set()
    faces: list[tuple[int, ...]] = []
    for r in range(side):
        for c in range(side):
            v00 = vid(r, c)
            v01 = vid(r, c + 1)
            v11 = vid(r + 1, c + 1)
            v10 = vid(r + 1, c)
            for a, b in ((v00, v01), (v01, v11), (v11, v10), (v10, v00)):
                edge_set.add((a, b) if a < b else (b, a))
            faces.append((v00, v01, v11, v10))

    edges = tuple(sorted(edge_set))
    signs = rng.choice(np.array([-1.0, 1.0], dtype=np.float64), size=len(edges))
    return SignedComplex2D(
        name=name,
        n_vertices=n_v,
        edges=edges,
        faces=tuple(faces),
        couplings=signs,
    )


def extract_short_cycle_faces(
    n_vertices: int,
    edges: tuple[tuple[int, int], ...],
    max_cycle_len: int = 8,
) -> tuple[tuple[int, ...], ...]:
    """Deterministic per-edge shortest-path BFS cycle extractor for non-planar graphs."""
    adj: list[list[int]] = [[] for _ in range(n_vertices)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    for u in range(n_vertices):
        adj[u].sort()

    canonical_seen: set[tuple[int, ...]] = set()
    faces: list[tuple[int, ...]] = []

    for u, v in edges:
        # Shortest path between u and v after temporarily deleting edge (u, v)
        parent = [-1] * n_vertices
        dist = [-1] * n_vertices
        dist[u] = 0
        q = deque([u])
        while q:
            cur = q.popleft()
            if cur == v or dist[cur] + 1 >= max_cycle_len:
                continue
            for nxt in adj[cur]:
                if (cur == u and nxt == v) or (cur == v and nxt == u):
                    continue
                if dist[nxt] == -1:
                    dist[nxt] = dist[cur] + 1
                    parent[nxt] = cur
                    q.append(nxt)
        if dist[v] != -1 and dist[v] + 1 <= max_cycle_len:
            path: list[int] = []
            cur = v
            while cur != -1:
                path.append(cur)
                cur = parent[cur]
            cyc = tuple(reversed(path))  # (u, ..., v)
            # Canonicalize cycle up to rotation and reversal to deduplicate
            m_pos = int(np.argmin(cyc))
            rot_fwd = cyc[m_pos:] + cyc[:m_pos]
            rev = tuple(reversed(cyc))
            m_rev = int(np.argmin(rev))
            rot_rev = rev[m_rev:] + rev[:m_rev]
            canon = rot_fwd if rot_fwd <= rot_rev else rot_rev
            if canon not in canonical_seen:
                canonical_seen.add(canon)
                faces.append(canon)
    return tuple(faces)


def build_frustrated_3regular(
    n_vertices: int,
    rng: np.random.Generator,
    p_neg: float = 0.70,
    name: str = "REG3",
) -> SignedComplex2D:
    """Generate a simple connected 3-regular signed graph via deterministic stub-pairing rejection."""
    if n_vertices < 4 or (n_vertices % 2) != 0:
        raise ValueError("3-regular graph requires even n_vertices >= 4")

    stubs_base = np.repeat(np.arange(n_vertices, dtype=np.int64), 3)
    edges_final: tuple[tuple[int, int], ...] | None = None

    for _attempt in range(500):
        perm = rng.permutation(stubs_base)
        pairs = perm.reshape(-1, 2)
        ok = True
        edge_set: set[tuple[int, int]] = set()
        for a_raw, b_raw in pairs:
            a = int(a_raw)
            b = int(b_raw)
            if a == b:
                ok = False
                break
            e = (a, b) if a < b else (b, a)
            if e in edge_set:
                ok = False
                break
            edge_set.add(e)
        if not ok:
            continue
        cand_edges = tuple(sorted(edge_set))
        probe = SignedComplex2D(
            name=name,
            n_vertices=n_vertices,
            edges=cand_edges,
            faces=(),
            couplings=np.ones(len(cand_edges), dtype=np.float64),
        )
        if probe.connected_components() == 1:
            edges_final = cand_edges
            break

    if edges_final is None:
        raise RuntimeError("failed to sample connected simple 3-regular graph within 500 attempts")

    draws = rng.random(len(edges_final))
    couplings = np.where(draws < p_neg, -1.0, 1.0).astype(np.float64)
    faces = extract_short_cycle_faces(n_vertices, edges_final, max_cycle_len=8)
    return SignedComplex2D(
        name=name,
        n_vertices=n_vertices,
        edges=edges_final,
        faces=faces,
        couplings=couplings,
    )
