

from __future__ import annotations

from collections import defaultdict, deque
from itertools import combinations
from typing import Any, Dict, Hashable, Iterable, List, MutableMapping, Optional, Set, Tuple

Vertex = Hashable
Graph = Dict[Vertex, Set[Vertex]]
Path = List[Vertex]


def to_adjacency(G: Any) -> Graph:
    """Convert a NetworkX graph or adjacency-list-like object to dict[vertex, set]."""
    if hasattr(G, "nodes") and hasattr(G, "neighbors"):
        adj: Graph = {v: set(G.neighbors(v)) for v in G.nodes()}
    elif isinstance(G, MutableMapping):
        adj = {v: set(neigh) for v, neigh in G.items()}
    else:
        adj = {i: set(neigh) for i, neigh in enumerate(G)}

    for v in list(adj):
        adj.setdefault(v, set())
        for u in list(adj[v]):
            adj.setdefault(u, set()).add(v)
            adj[v].add(u)
    return adj


def make_graph(edges: Iterable[tuple[Vertex, Vertex]], vertices: Iterable[Vertex] = ()) -> Graph:
    graph: Graph = {v: set() for v in vertices}
    for a, b in edges:
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set()).add(a)
    return graph


def cycle_edges(vertices: List[Vertex]) -> List[tuple[Vertex, Vertex]]:
    return [(vertices[i], vertices[(i + 1) % len(vertices)]) for i in range(len(vertices))]


def is_connected(G: Any) -> bool:
    adj = to_adjacency(G)
    if not adj:
        return True
    start = next(iter(adj))
    seen = {start}
    q: deque[Vertex] = deque([start])
    while q:
        v = q.popleft()
        for u in adj[v]:
            if u not in seen:
                seen.add(u)
                q.append(u)
    return len(seen) == len(adj)


def find_blocks_and_cut_vertices(G: Any) -> Tuple[List[Set[Vertex]], Set[Vertex]]:
    """Tarjan decomposition into biconnected components and cut vertices."""
    adj = to_adjacency(G)
    time = 0
    disc: Dict[Vertex, int] = {}
    low: Dict[Vertex, int] = {}
    parent: Dict[Vertex, Optional[Vertex]] = {}
    edge_stack: List[Tuple[Vertex, Vertex]] = []
    blocks: List[Set[Vertex]] = []
    cuts: Set[Vertex] = set()

    def pop_component(stop_edge: Tuple[Vertex, Vertex]) -> None:
        comp_vertices: Set[Vertex] = set()
        while edge_stack:
            a, b = edge_stack.pop()
            comp_vertices.add(a)
            comp_vertices.add(b)
            if (a, b) == stop_edge or (b, a) == stop_edge:
                break
        if comp_vertices:
            blocks.append(comp_vertices)

    def dfs(v: Vertex) -> None:
        nonlocal time
        time += 1
        disc[v] = low[v] = time
        child_count = 0

        for u in adj[v]:
            if u not in disc:
                parent[u] = v
                child_count += 1
                edge_stack.append((v, u))
                dfs(u)
                low[v] = min(low[v], low[u])
                if low[u] >= disc[v]:
                    if parent.get(v) is not None or child_count > 1:
                        cuts.add(v)
                    pop_component((v, u))
            elif u != parent.get(v) and disc[u] < disc[v]:
                low[v] = min(low[v], disc[u])
                edge_stack.append((v, u))

    for v in adj:
        if v not in disc:
            parent[v] = None
            if not adj[v]:
                blocks.append({v})
            else:
                dfs(v)
                if edge_stack:
                    comp_vertices: Set[Vertex] = set()
                    while edge_stack:
                        a, b = edge_stack.pop()
                        comp_vertices.add(a)
                        comp_vertices.add(b)
                    blocks.append(comp_vertices)

    return blocks, cuts


def induced_edge_count(adj: Graph, vertices: Set[Vertex]) -> int:
    return sum(1 for v in vertices for u in adj[v] if u in vertices) // 2


def is_cycle_block(adj: Graph, block: Set[Vertex]) -> bool:
    if len(block) < 3:
        return False
    return (
        induced_edge_count(adj, block) == len(block)
        and all(sum(1 for u in adj[v] if u in block) == 2 for v in block)
    )


def is_edge_block(adj: Graph, block: Set[Vertex]) -> bool:
    return len(block) == 2 and induced_edge_count(adj, block) == 1


def is_cactus_graph(G: Any) -> bool:
    adj = to_adjacency(G)
    if not is_connected(adj):
        return False
    blocks, _ = find_blocks_and_cut_vertices(adj)
    return all(is_edge_block(adj, block) or is_cycle_block(adj, block) for block in blocks)


def is_biconnected_graph(G: Any) -> bool:
    """Return True when G is connected and has no cut vertex.

    For this project, a single edge is accepted as biconnected in the same
    block-decomposition sense used by Tarjan's biconnected components.
    """
    adj = to_adjacency(G)
    if not adj or not is_connected(adj):
        return False
    _, cuts = find_blocks_and_cut_vertices(adj)
    return not cuts


def bfs_distances(adj: Graph, source: Vertex) -> Dict[Vertex, int]:
    dist = {source: 0}
    q: deque[Vertex] = deque([source])
    while q:
        v = q.popleft()
        for u in adj[v]:
            if u not in dist:
                dist[u] = dist[v] + 1
                q.append(u)
    return dist


def all_shortest_paths(adj: Graph, source: Vertex, target: Vertex) -> List[Path]:
    if source == target:
        return [[source]]

    dist = bfs_distances(adj, source)
    if target not in dist:
        return []

    paths: List[Path] = []

    def dfs(v: Vertex, path: Path) -> None:
        if v == target:
            paths.append(path[:])
            return
        for u in adj[v]:
            if dist.get(u) == dist[v] + 1 and dist[u] <= dist[target]:
                path.append(u)
                dfs(u, path)
                path.pop()

    dfs(source, [source])
    return paths


def enumerate_isometric_paths(G: Any) -> List[Path]:
    adj = to_adjacency(G)
    vertices = list(adj)
    paths: List[Path] = [[v] for v in vertices]
    seen = {tuple([v]) for v in vertices}

    for a, b in combinations(vertices, 2):
        for path in all_shortest_paths(adj, a, b):
            key = tuple(path)
            rev_key = tuple(reversed(path))
            if key not in seen and rev_key not in seen:
                seen.add(key)
                paths.append(path)
    return paths


def path_mask(path: Path, index: Dict[Vertex, int]) -> int:
    mask = 0
    for v in path:
        mask |= 1 << index[v]
    return mask


def maximal_path_masks(adj: Graph) -> Tuple[List[Vertex], List[Tuple[int, Path]]]:
    vertices = list(adj)
    index = {v: i for i, v in enumerate(vertices)}

    best_for_mask: Dict[int, Path] = {}
    for path in enumerate_isometric_paths(adj):
        mask = path_mask(path, index)
        if mask not in best_for_mask or len(path) > len(best_for_mask[mask]):
            best_for_mask[mask] = path

    items = list(best_for_mask.items())
    maximal: List[Tuple[int, Path]] = []
    for i, (mask, path) in enumerate(items):
        dominated = False
        for j, (other_mask, _) in enumerate(items):
            if i != j and (mask | other_mask) == other_mask:
                dominated = True
                break
        if not dominated:
            maximal.append((mask, path))

    return vertices, maximal


def exact_ip_cover(G: Any, prefer_milp: bool = True, time_limit: int = 120) -> Tuple[int, List[Path]]:
    """Return ip(G) and one minimum isometric path cover.

    The algorithm is exact.  It uses SciPy/HiGHS MILP when available and falls
    back to a pure-Python branch-and-bound solver otherwise.
    """
    adj = to_adjacency(G)
    if not adj:
        return 0, []
    if not is_connected(adj):
        raise ValueError("Input graph must be connected.")

    vertices, candidates = maximal_path_masks(adj)
    if prefer_milp:
        try:
            return _solve_set_cover_milp(vertices, candidates, time_limit)
        except Exception:
            # Fallback keeps the public function dependency-light.
            pass
    return _solve_set_cover_branch_and_bound(vertices, candidates)


def _solve_set_cover_milp(
    vertices: List[Vertex], candidates: List[Tuple[int, Path]], time_limit: int
) -> Tuple[int, List[Path]]:
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    n = len(vertices)
    A = np.zeros((n, len(candidates)))
    for j, (mask, _) in enumerate(candidates):
        for i in range(n):
            if (mask >> i) & 1:
                A[i, j] = 1

    constraints = LinearConstraint(A, lb=np.ones(n), ub=np.full(n, np.inf))
    result = milp(
        c=np.ones(len(candidates)),
        integrality=np.ones(len(candidates)),
        bounds=Bounds(0, 1),
        constraints=constraints,
        options={"time_limit": time_limit, "mip_rel_gap": 0},
    )
    if not result.success:
        raise RuntimeError(f"MILP solver did not prove optimality: {result.message}")

    chosen = [j for j, value in enumerate(result.x) if value > 0.5]
    cover = [candidates[j][1] for j in chosen]
    return len(cover), cover


def _solve_set_cover_branch_and_bound(
    vertices: List[Vertex], candidates: List[Tuple[int, Path]]
) -> Tuple[int, List[Path]]:
    full = (1 << len(vertices)) - 1
    candidates = sorted(candidates, key=lambda item: item[0].bit_count(), reverse=True)
    by_vertex: Dict[int, List[int]] = defaultdict(list)
    for j, (mask, _) in enumerate(candidates):
        for i in range(len(vertices)):
            if (mask >> i) & 1:
                by_vertex[i].append(j)

    greedy = _greedy_cover(full, candidates)
    best_solution = greedy
    best_size = len(greedy)

    def search(covered: int, chosen: List[int]) -> None:
        nonlocal best_size, best_solution
        if len(chosen) >= best_size:
            return
        if covered == full:
            best_size = len(chosen)
            best_solution = chosen[:]
            return

        remaining = full ^ covered
        max_gain = max((mask & remaining).bit_count() for mask, _ in candidates)
        if max_gain == 0:
            return
        lower_bound = (remaining.bit_count() + max_gain - 1) // max_gain
        if len(chosen) + lower_bound >= best_size:
            return

        uncovered_bits = [i for i in range(len(vertices)) if (remaining >> i) & 1]
        bit = min(
            uncovered_bits,
            key=lambda i: sum(1 for j in by_vertex[i] if candidates[j][0] & remaining),
        )
        options = [j for j in by_vertex[bit] if candidates[j][0] & remaining]
        options.sort(key=lambda j: (candidates[j][0] & remaining).bit_count(), reverse=True)
        for j in options:
            search(covered | candidates[j][0], chosen + [j])

    search(0, [])
    return best_size, [candidates[j][1] for j in best_solution]


def _greedy_cover(full: int, candidates: List[Tuple[int, Path]]) -> List[int]:
    covered = 0
    chosen: List[int] = []
    while covered != full:
        best = max(
            range(len(candidates)),
            key=lambda j: (candidates[j][0] & ~covered).bit_count(),
        )
        if not (candidates[best][0] & ~covered):
            raise RuntimeError("No candidate path can cover the remaining vertices.")
        chosen.append(best)
        covered |= candidates[best][0]
    return chosen


def validate_ip_cover(G: Any, cover: Iterable[Path]) -> Tuple[bool, List[str]]:
    adj = to_adjacency(G)
    covered: Set[Vertex] = set()
    messages: List[str] = []
    distances = {v: bfs_distances(adj, v) for v in adj}

    for i, path in enumerate(cover, start=1):
        if not path:
            messages.append(f"Path {i} is empty.")
            continue
        for v in path:
            if v not in adj:
                messages.append(f"Path {i} contains unknown vertex {v!r}.")
        for a, b in zip(path, path[1:]):
            if b not in adj.get(a, set()):
                messages.append(f"Path {i} has non-edge step {a!r}-{b!r}.")
        if len(path) - 1 != distances[path[0]][path[-1]]:
            messages.append(
                f"Path {i} is not isometric: length {len(path) - 1}, "
                f"distance {distances[path[0]][path[-1]]}."
            )
        covered.update(path)

    missing = set(adj) - covered
    if missing:
        messages.append(f"Missing vertices: {sorted(missing)!r}.")

    return not messages, messages


def print_solution(G: Any, cover: List[Path], title: str = "IPC solution") -> None:
    adj = to_adjacency(G)
    valid, messages = validate_ip_cover(adj, cover)
    print("=" * 78)
    print(title)
    print(f"vertices: {len(adj)}")
    print(f"edges: {sum(len(neigh) for neigh in adj.values()) // 2}")
    print(f"ip(G): {len(cover)}")
    print("paths:")
    for i, path in enumerate(cover, start=1):
        print(f"  P{i}: {' - '.join(map(str, path))}")
    print(f"valid: {valid}")
    for message in messages:
        print(f"  - {message}")
