"""Exact, finite fragment-state IPC DP for cactus and clique--cycle blocks.

This module deliberately keeps *complete* paths in its interface objects.  It
therefore trades polynomial-looking but lossy endpoint summaries for an exact
finite state space.  The final cover recurrence is exponential (as IPC is a
set-cover problem in this implementation), but each accepted object is a
certified block-cut fragment and every reconstructed path is checked globally.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from typing import Literal

from backend.validation.graph_tools import blocks, distances, is_clique, is_cycle


@dataclass(frozen=True)
class Fragment:
    """A canonical path object carried by a DP state.

    ``attachment`` is ``None`` for a closed object.  It is kept explicitly so
    a future bottom-up block-cut implementation cannot accidentally infer it
    from an endpoint.  ``branch`` is the component identifier of G-x when an
    attachment cut vertex x is used; complete candidates are closed at root.
    """
    path: tuple[str, ...]
    vertices: frozenset[str]
    attachment: str | None = None
    branch: str | None = None


def _all_shortest_paths(adj, candidate_limit):
    """Enumerate canonical shortest paths without using the oracle solver."""
    found = {tuple([v]) for v in adj}
    def record(path):
        found.add(min(tuple(path), tuple(reversed(path))))
        if len(found) > candidate_limit:
            raise ValueError(f"Exact fragment DP stopped after {candidate_limit} certified path candidates; use a smaller graph or the general approximation.")
    for source, target in combinations(sorted(adj), 2):
        d = distances(adj, source)
        if target not in d:
            continue
        target_distance = d[target]

        def extend(v, path):
            if v == target:
                record(path)
                return
            for nxt in sorted(adj[v]):
                if d.get(nxt) == d[v] + 1 and d[nxt] <= target_distance:
                    extend(nxt, path + [nxt])

        extend(source, [source])
    return [list(path) for path in sorted(found)]


def _block_segment_is_admissible(adj, block, path, kind):
    """Check the local normal form of one complete candidate path in a block.

    An isometric path may meet a block only in one contiguous segment.  A
    clique contributes at most one edge; a cycle contributes a shortest arc.
    This is checked rather than assumed, and global isometry is checked again
    by the caller.
    """
    positions = [i for i, vertex in enumerate(path) if vertex in block]
    if not positions:
        return True
    if positions != list(range(positions[0], positions[-1] + 1)):
        return False
    segment = path[positions[0] : positions[-1] + 1]
    if kind == "clique":
        return len(segment) <= 2
    if kind == "edge":
        return len(segment) <= 2
    # In a cycle block a segment must be one of the locally shortest arcs.
    if len(segment) <= 1:
        return True
    a, b = segment[0], segment[-1]
    local = {v: {u for u in adj[v] if u in block} for v in block}
    return len(segment) - 1 == distances(local, a).get(b, -1)


def _fragment_candidates(adj, family: Literal["cactus", "clique-cycle"], candidate_limit):
    biconnected, _ = blocks(adj)
    typed_blocks = []
    for block in biconnected:
        if len(block) == 2:
            kind = "edge"
        elif is_cycle(adj, block):
            kind = "cycle"
        elif family == "clique-cycle" and is_clique(adj, block):
            kind = "clique"
        else:
            # Recognition has already rejected this situation.  Keep a
            # defensive guard because silently accepting it loses completeness.
            raise ValueError("Unsupported block encountered in fragment DP.")

        typed_blocks.append((set(block), kind))

    result = []
    for path in _all_shortest_paths(adj, candidate_limit):
        # Global check is intentionally repeated: local normal form alone is
        # insufficient in a graph with chords or alternative block routes.
        if len(path) != len(set(path)) or len(path) - 1 != distances(adj, path[0]).get(path[-1], -1):
            continue
        if all(_block_segment_is_admissible(adj, block, path, kind) for block, kind in typed_blocks):
            result.append(Fragment(tuple(path), frozenset(path)))
    return result, typed_blocks


def solve_fragment_dp(adj, rec, family: Literal["cactus", "clique-cycle"], limit: int = 30,
                      candidate_limit: int = 100_000, state_limit: int = 200_000,
                      transition_limit: int = 3_000_000):
    """Return a minimum IPC cover with a finite, complete path-fragment DP.

    State ``covered`` is a canonical projection of the closed fragment
    multiset: closed paths have no interface with unprocessed blocks, so their
    identity can safely be discarded after coverage is recorded.  Candidate
    fragments retain the entire path, vertex set, and (when used internally)
    attachment/branch fields.  The path-object cap is |V|: after deleting any
    path that covers no previously uncovered vertex, a minimum cover has at
    most |V| objects.  Thus the recurrence is finite.
    """
    if len(adj) > limit:
        raise ValueError(
            f"Exact {family} fragment DP is limited to n <= {limit}; its complete state space is exponential."
        )
    candidates, typed_blocks = _fragment_candidates(adj, family, candidate_limit)
    rec.start_phase("Fragment DP", "Build complete certified fragment states")
    for block, kind in typed_blocks:
        rec.record_event("Block decomposition", "BLOCK_INTERFACE_TYPED", f"Register {kind} block {'·'.join(sorted(block))}", "Local segments are accepted only in the block normal form.", activeNodes=sorted(block), data={"kind": kind})
    vertices = sorted(adj)
    index = {v: i for i, v in enumerate(vertices)}
    full = (1 << len(vertices)) - 1
    unique = {}
    for fragment in candidates:
        mask = sum(1 << index[v] for v in fragment.vertices)
        unique.setdefault(mask, fragment)
    # Supersets dominate a path with the same cost.  This does not delete a
    # needed reconstruction option because paths do not conflict with paths in
    # a cover; all final candidates were globally certified before pruning.
    items = [(mask, fragment) for mask, fragment in unique.items()
             if not any(mask != other and mask | other == other for other in unique)]
    by_vertex = {i: [(mask, fragment) for mask, fragment in items if mask & (1 << i)] for i in range(len(vertices))}
    predecessor = {}

    @lru_cache(None)
    def dp(covered):
        rec.metrics.search_nodes += 1
        if rec.metrics.search_nodes > state_limit:
            raise ValueError(f"Exact {family} fragment DP exceeded its {state_limit} state budget; use a smaller graph or the general approximation.")
        if covered == full:
            return 0
        pivot = next(i for i in range(len(vertices)) if not covered & (1 << i))
        best = len(vertices) + 1
        chosen = None
        for mask, fragment in by_vertex[pivot]:
            rec.metrics.dp_transitions += 1
            if rec.metrics.dp_transitions > transition_limit:
                raise ValueError(f"Exact {family} fragment DP exceeded its {transition_limit} transition budget; use a smaller graph or the general approximation.")
            value = 1 + dp(covered | mask)
            is_better_tie = chosen is None or tuple(fragment.path) < tuple(chosen.path)
            if value < best or (value == best and is_better_tie):
                best, chosen = value, fragment
        predecessor[covered] = chosen
        return best

    dp(0)
    cover, covered = [], 0
    while covered != full:
        fragment = predecessor[covered]
        cover.append(list(fragment.path))
        covered |= sum(1 << index[v] for v in fragment.vertices)
        rec.record_event("Fragment DP", "CLOSED_FRAGMENT_SELECTED", f"Close fragment {' → '.join(fragment.path)}", "The complete globally-isometric fragment covers at least one new vertex.", activeNodes=list(fragment.path), currentPaths=[p[:] for p in cover])
    rec.finish_phase("Fragment DP", "Complete finite fragment-state recurrence")
    return cover
