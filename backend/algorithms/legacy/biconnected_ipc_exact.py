"""Exact Isometric Path Cover solver for biconnected graphs.

This file gives a complete executable solver for connected biconnected graphs:

    1. verify that the graph is biconnected in the block-decomposition sense;
    2. enumerate all isometric paths;
    3. solve the minimum set-cover formulation exactly;
    4. return ip(G) and one optimal path cover.

This is an exact computational algorithm for experiments and examples.  Since
IPC is hard on broad graph classes, this is not a polynomial-time theorem for
all biconnected graphs.

Run:
    python3 biconnected_ipc_exact.py
"""

from __future__ import annotations

from typing import Any, List, Tuple

from exact_ipc_common import (
    Path,
    cycle_edges,
    exact_ip_cover,
    is_biconnected_graph,
    make_graph,
    print_solution,
    to_adjacency,
)


def biconnected_ip_number_and_cover(G: Any, time_limit: int = 120) -> Tuple[int, List[Path]]:
    """Return ip(G) and one optimal isometric path cover for a biconnected graph."""
    adj = to_adjacency(G)
    if not is_biconnected_graph(adj):
        raise ValueError("Input graph must be connected and biconnected.")
    return exact_ip_cover(adj, prefer_milp=True, time_limit=time_limit)


def example_cycle_c7():
    return make_graph(cycle_edges(list(range(7))))


def example_complete_graph_k5():
    vertices = list(range(5))
    edges = [(vertices[i], vertices[j]) for i in range(5) for j in range(i + 1, 5)]
    return make_graph(edges)


def example_biconnected_non_cactus():
    # A square with both diagonals from 0.  This graph is biconnected but not a
    # cactus cycle block.
    return make_graph([(0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (0, 4), (2, 4)])


def main() -> None:
    examples = {
        "biconnected cycle C7": example_cycle_c7(),
        "biconnected complete graph K5": example_complete_graph_k5(),
        "biconnected non-cactus example": example_biconnected_non_cactus(),
    }
    for name, graph in examples.items():
        value, cover = biconnected_ip_number_and_cover(graph)
        assert value == len(cover)
        print_solution(graph, cover, title=name)


if __name__ == "__main__":
    main()
