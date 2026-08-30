\
\
\
\
\
\
\
\
\
\
\
\
\
\
\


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
