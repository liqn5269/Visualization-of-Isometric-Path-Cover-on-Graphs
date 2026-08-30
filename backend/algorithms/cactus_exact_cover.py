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

from cactus_ipc_block_cut_exact import (
    all_shortest_paths,
    block_cut_certificate,
    exact_cover,
    validate_cactus,
    validate_cover,
)


def solve_exact_cactus_cover(adj, candidate_limit: int | None = 100_000,
                              state_limit: int | None = 1_000_000):
\
\
\
\
\
\

    graph = {str(vertex): {str(neighbour) for neighbour in neighbours}
             for vertex, neighbours in adj.items()}
    blocks, _ = validate_cactus(graph)
    candidates = [
        path for path in all_shortest_paths(graph, candidate_limit)
        if block_cut_certificate(graph, blocks, path)
    ]
    cover = exact_cover(graph, candidates, state_limit)
    validate_cover(graph, cover)
    return [list(path) for path in cover]
