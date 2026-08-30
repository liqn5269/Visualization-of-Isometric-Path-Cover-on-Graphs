\
\
\
\
\
\


from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Tuple

from exact_ipc_common import Path, is_biconnected_graph, maximal_path_masks, to_adjacency


def biconnected_ip_number_and_cover_dp(G: Any, max_vertices: int = 20) -> Tuple[int, List[Path]]:
\
\
\
\
\
\

    adj = to_adjacency(G)
    if not is_biconnected_graph(adj):
        raise ValueError("Input graph must be connected and biconnected.")
    if len(adj) > max_vertices:
        raise ValueError(f"Biconnected exact DP is limited to {max_vertices} vertices.")

    vertices, candidates = maximal_path_masks(adj)
    candidates = sorted(candidates, key=lambda item: (-item[0].bit_count(), tuple(map(repr, item[1]))))
    full = (1 << len(vertices)) - 1
    candidates_by_vertex: Dict[int, List[int]] = defaultdict(list)
    for candidate_index, (mask, _) in enumerate(candidates):
        for vertex_index in range(len(vertices)):
            if mask & (1 << vertex_index):
                candidates_by_vertex[vertex_index].append(candidate_index)


    predecessor: Dict[int, Tuple[int, int]] = {}
    current_layer = {0}
    for number_of_paths in range(1, len(vertices) + 1):
        next_layer = set()
        for covered in sorted(current_layer):
            pivot = next(index for index in range(len(vertices)) if not (covered & (1 << index)))
            for candidate_index in candidates_by_vertex[pivot]:
                candidate_mask, _ = candidates[candidate_index]
                next_covered = covered | candidate_mask
                if next_covered in predecessor or next_covered == 0:
                    continue
                predecessor[next_covered] = (covered, candidate_index)
                if next_covered == full:
                    cover: List[Path] = []
                    state = full
                    while state:
                        previous, chosen = predecessor[state]
                        cover.append(candidates[chosen][1])
                        state = previous
                    cover.reverse()
                    return number_of_paths, cover
                next_layer.add(next_covered)
        current_layer = next_layer
        if not current_layer:
            break
    raise RuntimeError("No biconnected IPC DP state reached full coverage.")
