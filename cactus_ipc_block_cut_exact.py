#!/usr/bin/env python3
"""Standalone exact IPC solver for connected cactus graphs.

The program follows the block--cut-tree architecture used by the project:

1. validate the cactus input and build a rooted block--cut tree;
2. use the tree blocks to certify the local form of each candidate path
   (an edge, or a shortest arc in a cycle block);
3. enumerate every globally shortest path and solve the resulting minimum
   vertex-covering set problem exactly.

Keeping complete paths at the boundary is intentional.  A cut-vertex state
containing only the *number* of open paths is not sufficient for IPC: it can
lose information about which child branch a path comes from.  This version is
therefore exact, but exponential in the number of path candidates; it is a
correct block-cut-aware implementation rather than an unproved polynomial DP.

Input JSON:
    {"nodes": ["a", "b"], "edges": [["a", "b"]]}

Examples:
    python3 cactus_ipc_block_cut_exact.py --example
    python3 cactus_ipc_block_cut_exact.py graph.json
"""
from __future__ import annotations

import argparse
import json
from collections import deque
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from typing import Iterable


Graph = dict[str, set[str]]
PathVertices = tuple[str, ...]


def normalise_graph(data: dict) -> Graph:
    """Turn the documented JSON form into a simple undirected graph."""
    nodes = {str(vertex) for vertex in data.get("nodes", [])}
    for edge in data.get("edges", []):
        if len(edge) != 2:
            raise ValueError("Every edge must contain exactly two vertices.")
        nodes.update(map(str, edge))
    if not nodes:
        raise ValueError("The input graph must contain at least one vertex.")
    graph = {vertex: set() for vertex in sorted(nodes)}
    for raw_left, raw_right in data.get("edges", []):
        left, right = str(raw_left), str(raw_right)
        if left == right:
            raise ValueError("Self-loops are not supported.")
        graph[left].add(right)
        graph[right].add(left)
    return graph


def distances(graph: Graph, source: str) -> dict[str, int]:
    result = {source: 0}
    queue = deque([source])
    while queue:
        vertex = queue.popleft()
        for neighbour in sorted(graph[vertex]):
            if neighbour not in result:
                result[neighbour] = result[vertex] + 1
                queue.append(neighbour)
    return result


def is_connected(graph: Graph) -> bool:
    return len(distances(graph, min(graph))) == len(graph)


def biconnected_blocks(graph: Graph) -> tuple[list[tuple[str, ...]], set[str]]:
    """Tarjan decomposition into biconnected vertex blocks and cut vertices."""
    discovery: dict[str, int] = {}
    low: dict[str, int] = {}
    parent: dict[str, str | None] = {}
    edge_stack: list[tuple[str, str]] = []
    blocks: list[tuple[str, ...]] = []
    cuts: set[str] = set()
    clock = 0

    def visit(vertex: str) -> None:
        nonlocal clock
        clock += 1
        discovery[vertex] = low[vertex] = clock
        children = 0
        for neighbour in sorted(graph[vertex]):
            if neighbour not in discovery:
                parent[neighbour] = vertex
                children += 1
                edge_stack.append((vertex, neighbour))
                visit(neighbour)
                low[vertex] = min(low[vertex], low[neighbour])
                if low[neighbour] >= discovery[vertex]:
                    if parent[vertex] is not None or children > 1:
                        cuts.add(vertex)
                    vertices: set[str] = set()
                    while edge_stack:
                        edge = edge_stack.pop()
                        vertices.update(edge)
                        if edge == (vertex, neighbour):
                            break
                    blocks.append(tuple(sorted(vertices)))
            elif neighbour != parent[vertex] and discovery[neighbour] < discovery[vertex]:
                low[vertex] = min(low[vertex], discovery[neighbour])
                edge_stack.append((vertex, neighbour))

    for root in sorted(graph):
        if root in discovery:
            continue
        parent[root] = None
        if not graph[root]:
            blocks.append((root,))
        else:
            visit(root)
    return sorted(blocks), cuts


def is_cycle_block(graph: Graph, block: Iterable[str]) -> bool:
    vertices = set(block)
    return (
        len(vertices) >= 3
        and all(sum(neighbour in vertices for neighbour in graph[vertex]) == 2 for vertex in vertices)
    )


@dataclass(frozen=True)
class BlockCutTree:
    """Rooted block--cut tree; every non-root block has one parent cut."""

    root_block: str
    blocks: dict[str, tuple[str, ...]]
    parent_cut: dict[str, str | None]
    child_cuts: dict[str, tuple[str, ...]]
    child_blocks: dict[str, tuple[str, ...]]


def build_block_cut_tree(blocks: list[tuple[str, ...]], cuts: set[str]) -> BlockCutTree:
    labelled = {f"B{index}": block for index, block in enumerate(blocks)}
    memberships = {cut: sorted(name for name, block in labelled.items() if cut in block) for cut in cuts}
    root = min(labelled, key=lambda name: labelled[name])
    parent: dict[str, str | None] = {root: None}
    queue = deque([root])
    while queue:
        node = queue.popleft()
        neighbours = memberships[node] if node in cuts else [v for v in labelled[node] if v in cuts]
        for neighbour in sorted(neighbours):
            if neighbour not in parent:
                parent[neighbour] = node
                queue.append(neighbour)
    parent_cut = {name: parent.get(name) if parent.get(name) in cuts else None for name in labelled}
    child_cuts = {
        name: tuple(sorted(vertex for vertex in block if vertex in cuts and parent.get(vertex) == name))
        for name, block in labelled.items()
    }
    child_blocks = {
        cut: tuple(sorted(name for name in memberships[cut] if parent.get(name) == cut)) for cut in cuts
    }
    return BlockCutTree(root, labelled, parent_cut, child_cuts, child_blocks)


def validate_cactus(graph: Graph) -> tuple[list[tuple[str, ...]], BlockCutTree]:
    if not is_connected(graph):
        raise ValueError("IPC cactus solver requires a connected graph.")
    blocks, cuts = biconnected_blocks(graph)
    bad = [block for block in blocks if len(block) != 1 and len(block) != 2 and not is_cycle_block(graph, block)]
    if bad:
        raise ValueError(f"Input is not a cactus graph; unsupported block: {list(bad[0])}")
    return blocks, build_block_cut_tree(blocks, cuts)


def all_shortest_paths(graph: Graph, max_candidates: int | None) -> list[PathVertices]:
    """Enumerate each undirected shortest path once, including singleton paths."""
    candidates: set[PathVertices] = {(vertex,) for vertex in graph}
    for source, target in combinations(sorted(graph), 2):
        distance = distances(graph, source)
        target_distance = distance[target]

        def extend(vertex: str, partial: PathVertices) -> None:
            if vertex == target:
                candidate = min(partial, tuple(reversed(partial)))
                candidates.add(candidate)
                if max_candidates is not None and len(candidates) > max_candidates:
                    raise RuntimeError(
                        f"Stopped after {max_candidates} shortest-path candidates. "
                        "This is an engineering safety limit; increase --max-candidates to continue."
                    )
                return
            for neighbour in sorted(graph[vertex]):
                if distance[neighbour] == distance[vertex] + 1 and distance[neighbour] <= target_distance:
                    extend(neighbour, partial + (neighbour,))

        extend(source, (source,))
    return sorted(candidates)


def block_cut_certificate(graph: Graph, blocks: list[tuple[str, ...]], path: PathVertices) -> bool:
    """Check the block-local normal form implied by the block--cut tree.

    In a cactus, a simple isometric path intersects a block in one contiguous
    segment.  In a cycle that segment must be a shortest arc.  This check is
    redundant with global shortestness but makes the decomposition invariant
    executable and prevents accidental use of invalid local transitions.
    """
    for block_tuple in blocks:
        block = set(block_tuple)
        positions = [index for index, vertex in enumerate(path) if vertex in block]
        if not positions:
            continue
        if positions != list(range(positions[0], positions[-1] + 1)):
            return False
        if len(block) <= 2:
            continue
        segment = path[positions[0] : positions[-1] + 1]
        local = {vertex: {neighbour for neighbour in graph[vertex] if neighbour in block} for vertex in block}
        if len(segment) - 1 != distances(local, segment[0])[segment[-1]]:
            return False
    return True


def exact_cover(graph: Graph, candidates: list[PathVertices], max_states: int | None) -> list[PathVertices]:
    """Exact minimum set cover over certified isometric-path candidates."""
    vertices = sorted(graph)
    index = {vertex: bit for bit, vertex in enumerate(vertices)}
    full = (1 << len(vertices)) - 1
    unique: dict[int, PathVertices] = {}
    for candidate in candidates:
        mask = sum(1 << index[vertex] for vertex in candidate)
        unique.setdefault(mask, candidate)

    # A candidate whose vertex set is contained in another candidate has the
    # same unit cost and can never be necessary in a minimum cover.
    items = [
        (mask, path)
        for mask, path in unique.items()
        if not any(mask != other and mask | other == other for other in unique)
    ]
    by_vertex = {
        bit: [(mask, path) for mask, path in items if mask & (1 << bit)]
        for bit in range(len(vertices))
    }
    choice: dict[int, tuple[int, PathVertices]] = {}
    visited_states = 0

    @lru_cache(maxsize=None)
    def solve(covered: int) -> int:
        nonlocal visited_states
        visited_states += 1
        if max_states is not None and visited_states > max_states:
            raise RuntimeError(
                f"Stopped after {max_states} cover states. This is an engineering safety limit; "
                "increase --max-states to continue."
            )
        if covered == full:
            return 0
        # Choosing the uncovered vertex with the fewest viable candidates is
        # the exact-cover pivot rule; it changes search order, not correctness.
        uncovered = [bit for bit in range(len(vertices)) if not covered & (1 << bit)]
        pivot = min(uncovered, key=lambda bit: sum((mask | covered) != covered for mask, _ in by_vertex[bit]))
        best_cost = len(vertices) + 1
        best_item: tuple[int, PathVertices] | None = None
        for mask, path in by_vertex[pivot]:
            if mask | covered == covered:
                continue
            cost = 1 + solve(covered | mask)
            if cost < best_cost or (cost == best_cost and best_item is not None and path < best_item[1]):
                best_cost, best_item = cost, (mask, path)
        if best_item is None:
            raise RuntimeError("No certified isometric path covers the selected vertex.")
        choice[covered] = best_item
        return best_cost

    solve(0)
    answer: list[PathVertices] = []
    covered = 0
    while covered != full:
        mask, path = choice[covered]
        answer.append(path)
        covered |= mask
    return answer


def validate_cover(graph: Graph, cover: list[PathVertices]) -> None:
    covered: set[str] = set()
    for path in cover:
        if len(path) != len(set(path)) or any(right not in graph[left] for left, right in zip(path, path[1:])):
            raise AssertionError(f"Invalid simple graph path: {path}")
        if len(path) - 1 != distances(graph, path[0])[path[-1]]:
            raise AssertionError(f"Non-isometric path: {path}")
        covered.update(path)
    if covered != set(graph):
        raise AssertionError(f"Uncovered vertices: {sorted(set(graph) - covered)}")


def solve_cactus_ipc(data: dict, max_candidates: int | None = 100_000,
                     max_states: int | None = 1_000_000) -> dict:
    """Return an exact IPC cover and block--cut-tree metadata for a cactus graph."""
    graph = normalise_graph(data)
    blocks, tree = validate_cactus(graph)
    candidates = [
        path for path in all_shortest_paths(graph, max_candidates)
        if block_cut_certificate(graph, blocks, path)
    ]
    cover = exact_cover(graph, candidates, max_states)
    validate_cover(graph, cover)
    return {
        "ip_number": len(cover),
        "paths": [list(path) for path in cover],
        "candidate_path_count": len(candidates),
        "block_cut_tree": {
            "root_block": tree.root_block,
            "blocks": tree.blocks,
            "parent_cut": tree.parent_cut,
            "child_cuts": tree.child_cuts,
            "child_blocks": tree.child_blocks,
        },
    }


COUNTEREXAMPLE = {
    "nodes": ["c0", "c1", "c2", "c3", "p0", "p1", "p2", "p3"],
    "edges": [["c0", "c1"], ["c1", "c2"], ["c2", "c3"], ["c3", "c0"],
              ["c0", "p0"], ["c0", "p1"], ["c1", "p2"], ["c3", "p3"]],
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Exact block-cut-aware IPC solver for cactus graphs")
    parser.add_argument("input", nargs="?", type=Path, help="JSON graph input")
    parser.add_argument("--example", action="store_true", help="solve the eight-vertex regression cactus")
    parser.add_argument("--max-candidates", type=int, default=100_000, help="engineering candidate cap; use 0 for no cap")
    parser.add_argument("--max-states", type=int, default=1_000_000, help="engineering exact-cover state cap; use 0 for no cap")
    args = parser.parse_args()
    if bool(args.input) == bool(args.example):
        parser.error("pass exactly one of INPUT or --example")
    data = COUNTEREXAMPLE if args.example else json.loads(args.input.read_text(encoding="utf-8"))
    result = solve_cactus_ipc(data, args.max_candidates or None, args.max_states or None)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
