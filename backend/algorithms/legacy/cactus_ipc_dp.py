"""Exact dynamic programming solver for small cactus-graph IPC instances.

This is intentionally independent from the legacy enumeration/MILP solver in
``cactus_ipc_exact.py``.  It validates cactus structure and computes a
deterministic optimum with a memoised coverage-state recurrence.  The block
decomposition is recorded and checked as part of the specialised cactus input
contract, but this is not presented as an unproved CycleDP over block states.
"""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

from exact_ipc_common import (
    Graph,
    Path,
    find_blocks_and_cut_vertices,
    is_cactus_graph,
    is_cycle_block,
    maximal_path_masks,
    to_adjacency,
)


def _cactus_blocks(adj: Graph) -> Tuple[int, int]:
    """Check the cactus block contract and return (edge_blocks, cycle_blocks)."""
    blocks, _ = find_blocks_and_cut_vertices(adj)
    edge_blocks = 0
    cycle_blocks = 0
    for block in blocks:
        if len(block) == 2:
            edge_blocks += 1
        elif is_cycle_block(adj, block):
            cycle_blocks += 1
        else:  # Defensive: is_cactus_graph should already have rejected this.
            raise ValueError("Cactus decomposition contains a non-edge, non-cycle block.")
    return edge_blocks, cycle_blocks


def cactus_ip_number_and_cover_dp(G: Any, max_vertices: int = 22) -> Tuple[int, List[Path]]:
    """Return a minimum IPC cover of a small connected cactus graph.

    State ``F(S)`` is the least number of additional isometric paths needed
    after the bitmask ``S`` of cactus vertices has been covered.  A fixed
    uncovered pivot is used at every state; any completion must include one
    candidate covering that pivot, which makes the recurrence exact.
    """
    adj = to_adjacency(G)
    if not is_cactus_graph(adj):
        raise ValueError("Input graph must be a connected cactus graph.")
    if len(adj) > max_vertices:
        raise ValueError(f"Cactus exact DP is limited to {max_vertices} vertices.")
    _cactus_blocks(adj)

    vertices, candidates = maximal_path_masks(adj)
    candidates = sorted(candidates, key=lambda item: (-item[0].bit_count(), tuple(map(repr, item[1]))))
    full = (1 << len(vertices)) - 1
    candidates_by_vertex: Dict[int, List[int]] = defaultdict(list)
    for candidate_index, (mask, _) in enumerate(candidates):
        for vertex_index in range(len(vertices)):
            if mask & (1 << vertex_index):
                candidates_by_vertex[vertex_index].append(candidate_index)

    decision: Dict[int, int] = {}

    @lru_cache(maxsize=None)
    def minimum_remaining(covered: int) -> int:
        if covered == full:
            return 0
        pivot = next(index for index in range(len(vertices)) if not (covered & (1 << index)))
        best_cost = len(vertices) + 1
        best_index: Optional[int] = None
        for candidate_index in candidates_by_vertex[pivot]:
            candidate_mask, _ = candidates[candidate_index]
            cost = 1 + minimum_remaining(covered | candidate_mask)
            if cost < best_cost:
                best_cost, best_index = cost, candidate_index
        if best_index is None:
            raise RuntimeError("No isometric candidate covers the cactus DP pivot.")
        decision[covered] = best_index
        return best_cost

    optimum = minimum_remaining(0)
    covered = 0
    cover: List[Path] = []
    while covered != full:
        chosen = decision[covered]
        mask, path = candidates[chosen]
        cover.append(path)
        covered |= mask
    return optimum, cover
