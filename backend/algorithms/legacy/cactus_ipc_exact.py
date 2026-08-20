

from __future__ import annotations

from typing import Any, List, Tuple

from exact_ipc_common import (
    Path,
    cycle_edges,
    exact_ip_cover,
    is_cactus_graph,
    make_graph,
    print_solution,
    to_adjacency,
)


def cactus_ip_number_and_cover(G: Any, time_limit: int = 120) -> Tuple[int, List[Path]]:
    """Return an exact IPC cover using the original enumeration solver."""
    adj = to_adjacency(G)
    if not is_cactus_graph(adj):
        raise ValueError("Input graph must be a connected cactus graph.")
    return exact_ip_cover(adj, prefer_milp=True, time_limit=time_limit)


def example_multi_cycle_cactus():
    """The 46-vertex cactus graph from the dissertation discussion."""
    return {
        0: [3, 9],
        1: [3],
        2: [8],
        3: [0, 1, 7],
        4: [8],
        5: [8],
        6: [9],
        7: [3, 14],
        8: [2, 4, 5, 11, 12],
        9: [0, 6, 10, 19],
        10: [9],
        11: [8, 15],
        12: [8, 15],
        13: [16, 17],
        14: [7, 19],
        15: [11, 12, 20, 21],
        16: [13, 23],
        17: [13, 23],
        18: [21],
        19: [9, 14, 24, 25],
        20: [15, 26],
        21: [15, 18, 22, 26],
        22: [21],
        23: [16, 17, 25, 28],
        24: [19, 30],
        25: [19, 23, 28, 30],
        26: [20, 21, 30],
        27: [28],
        28: [23, 25, 27, 29],
        29: [28],
        30: [24, 25, 26, 33, 35],
        31: [35],
        32: [33],
        33: [30, 32, 36, 40],
        34: [37],
        35: [30, 31, 37, 39],
        36: [33],
        37: [34, 35, 38],
        38: [37],
        39: [35, 42],
        40: [33, 43],
        41: [43],
        42: [39, 45],
        43: [40, 41, 44, 45],
        44: [43],
        45: [42, 43],
    }


def example_small_cactus():
    edges = []
    edges += cycle_edges(["v0", "v1", "v2", "v3", "v4", "v5"])
    edges += cycle_edges(["v0", "a1", "a2"])
    edges += cycle_edges(["v3", "b1", "b2", "b3"])
    return make_graph(edges)


def main() -> None:
    examples = {
        "small cactus: main C6 with C3 and C4": example_small_cactus(),
    }
    for name, graph in examples.items():
        value, cover = cactus_ip_number_and_cover(graph)
        assert value == len(cover)
        print_solution(graph, cover, title=name)


if __name__ == "__main__":
    main()
