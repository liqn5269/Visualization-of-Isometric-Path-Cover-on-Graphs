# IPC Algorithm Visualizer

An MSc research demonstrator for Isometric Path Cover (IPC) algorithms. The repository deliberately separates the dependency-free algorithm backend from the browser visualisation in visualization/.

## Run locally

    python3 -m backend.api.server
    cd visualization && python3 -m http.server 5173

Open http://127.0.0.1:5173. The visualisation calls the local API on port 8000.

    python3 -m unittest discover -s backend/tests -v

## Runtime metrics

Each API run reports elapsed solver time and `peak_memory_bytes`. Peak memory is measured with Python's `tracemalloc` around the core solver call, so it represents peak Python allocations for that run and excludes browser rendering. Because `tracemalloc` is process-global, measured solver runs are serialised by the API.

## Algorithm status

| ID | Status | Scope |
|---|---|---|
| general-bfs-dag | Literature-backed approximation | General unweighted graphs |
| tree-dfs | Literature-backed exact | Trees |
| block-graph | Literature-backed exact, demonstrator bounded to small instances | Block graphs |
| cactus | Exact compressed block-cut DP (research implementation, n <= 40) | Cactus graphs |
| clique-cycle | Exact compressed block-cut DP (research implementation, n <= 40) | Clique/cycle block graphs |
| exhaustive-oracle | Exact exponential oracle | n <= 18 |

The cactus and clique-cycle entries use bottom-up compressed block-cut states and predecessor reconstruction, verified against the separate exhaustive oracle on small instances and structured 40-vertex regressions. See docs/compressed-dp-roadmap.md and docs/limitations.md.

## Independent cactus validation

`backend/algorithms/cactus_exact_cover.py` provides an independent exact-cover oracle for connected cactus graphs. `backend/algorithms/complete_interface_cactus.py` provides an exact, uncompressed block-cut interface DP. Their deterministic oracle comparisons and regression cases are in `backend/tests/test_cactus_exact_cover.py` and run with the standard test command above.

## Existing work preserved

Pre-existing implementations were copied without modification into backend/algorithms/legacy/. Inspection found that cactus_ipc_dp.py and biconnected_ipc_dp.py are coverage-mask dynamic programs over enumerated isometric paths, not the requested block-cut interface DP. The new API does not silently relabel them as published algorithms.
