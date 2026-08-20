# Algorithm implementation notes

The general algorithm builds BFS layers from a selected root, orients only edges from layer i to i+1, runs deterministic augmenting-path bipartite matching, and reconstructs the resulting DAG path cover. A layer-increasing directed path is isometric in the original graph. This is labelled an approximation, never an arbitrary-graph exact IPC method.

For trees, the DFS records leaf endpoints and pairs them in DFS order across the leaf ordering. Tree paths are uniquely shortest, so an ordinary tree path cover is an IPC cover. The displayed target is ceil(number_of_leaves / 2).

Block graph, cactus, and clique-cycle input classifiers use Tarjan biconnected components. Block graphs use the Pan--Chang reduction. Cactus and clique-cycle graphs use a rooted block-cut tree and finite cut, cycle, and clique interfaces. Complete paths are retained only in predecessor witnesses for reconstruction. Both structured algorithms are independently tested against the exhaustive oracle on small instances and on separate 40-vertex structured regressions.
