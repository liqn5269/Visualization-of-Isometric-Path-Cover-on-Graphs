\
\
\
\
\
\
\

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from typing import Literal

from backend.validation.graph_tools import blocks, distances, is_clique, is_cycle


@dataclass(frozen=True)
class Fragment:
\
\
\
\
\
\

    path: tuple[str, ...]
    vertices: frozenset[str]
    attachment: str | None = None
    branch: str | None = None


def _all_shortest_paths(adj, candidate_limit):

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
\
\
\
\
\
\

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


            raise ValueError("Unsupported block encountered in fragment DP.")

        typed_blocks.append((set(block), kind))

    result = []
    for path in _all_shortest_paths(adj, candidate_limit):


        if len(path) != len(set(path)) or len(path) - 1 != distances(adj, path[0]).get(path[-1], -1):
            continue
        if all(_block_segment_is_admissible(adj, block, path, kind) for block, kind in typed_blocks):
            result.append(Fragment(tuple(path), frozenset(path)))
    return result, typed_blocks


def solve_fragment_dp(adj, rec, family: Literal["cactus", "clique-cycle"], limit: int = 30,
                      candidate_limit: int = 100_000, state_limit: int = 200_000,
                      transition_limit: int = 3_000_000):
\
\
\
\
\
\
\
\
\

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
