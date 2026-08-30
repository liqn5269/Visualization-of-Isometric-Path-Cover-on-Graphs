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


@dataclass(frozen=True)
class CycleArc:
    vertices: tuple[str, ...]
    left_port: str
    right_port: str
    parent_role: str


@dataclass(frozen=True)
class CycleCoverOption:
\
\
\
\
\

    path_count: int
    outgoing_paths: int
    parent_covered: bool
    arcs: tuple[tuple[str, ...], ...]
    actions: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = ()


@dataclass(frozen=True)
class ArcTokenTransition:

    consumed_ports: tuple[str, ...]
    outgoing_paths: int
    path_delta: int
    parent_covered: bool


def cyclic_order(adj, vertices):

    block=set(vertices)
    start=min(block)
    first=min(u for u in adj[start] if u in block)
    order=[start,first]
    while len(order)<len(block):
        previous,current=order[-2:]
        nxt=next(u for u in sorted(adj[current]) if u in block and u!=previous)
        order.append(nxt)
    if start not in adj[order[-1]]:
        raise ValueError("Cycle interface requires a chordless cycle block.")
    return tuple(order)


def shortest_cycle_arcs(adj, vertices, parent=None):
\
\
\
\
\

    order=cyclic_order(adj,vertices); n=len(order); out={}
    for i in range(n):
        singleton=(order[i],)
        role="endpoint" if parent==order[i] else "absent"
        out[(singleton,role)]=CycleArc(singleton,order[i],order[i],role)
        for j in range(i+1,n):
            clockwise=tuple(order[i:j+1])
            counter=tuple(order[j:]+order[:i+1])
            length=min(len(clockwise),len(counter))
            for arc in (clockwise,counter):
                if len(arc)!=length: continue
                role=("absent" if parent not in arc else
                      "endpoint" if parent in (arc[0],arc[-1]) else "interior")
                out[(arc,role)]=CycleArc(arc,arc[0],arc[-1],role)
    return tuple(sorted(out.values(),key=lambda arc:(len(arc.vertices),arc.vertices)))


def outgoing_cycle_arcs(adj, vertices, parent):

    return tuple(arc for arc in shortest_cycle_arcs(adj,vertices,parent)
                 if arc.parent_role=="endpoint")


def leaf_cycle_cover_options(adj, vertices, parent):
\
\
\
\
\

    ordered=tuple(sorted(vertices)); index={v:i for i,v in enumerate(ordered)}
    full=(1<<len(ordered))-1
    candidates=[]
    for arc in shortest_cycle_arcs(adj,vertices,parent):
        mask=sum(1<<index[v] for v in arc.vertices)
        candidates.append((mask,arc))
    by_vertex={i:[item for item in candidates if item[0]&(1<<i)] for i in range(len(ordered))}

    @lru_cache(None)
    def solve(covered):
        if covered==full:
            return ((0,0,False,()),)
        pivot=next(i for i in range(len(ordered)) if not covered&(1<<i))
        results=[]
        for mask,arc in by_vertex[pivot]:
            for count,outgoing,has_parent,witness in solve(covered|mask):
                results.append((count+1, outgoing+(arc.parent_role=="endpoint"),
                                has_parent or parent in arc.vertices,
                                (arc.vertices,)+witness))
        best={}
        for count,outgoing,has_parent,witness in results:
            key=(outgoing,has_parent)
            if key not in best or count<best[key][0]: best[key]=(count,witness)
        return tuple((count,outgoing,has_parent,witness)
                     for (outgoing,has_parent),(count,witness) in best.items())

    return tuple(CycleCoverOption(count,outgoing,covered,witness)
                 for count,outgoing,covered,witness in solve(0))


def arc_token_transitions(arc, parent, available_tokens):
\
\
\
\
\
\
\

    endpoints=tuple(dict.fromkeys((arc.left_port,arc.right_port)))
    choices=[]
    for port in endpoints:
        if port != parent and available_tokens.get(port,0)>0:
            choices.append(port)
    out=[]
    for mask in range(1<<len(choices)):
        consumed=tuple(choices[i] for i in range(len(choices)) if mask&(1<<i))
        outgoing=1 if arc.parent_role=="endpoint" else 0
        out.append(ArcTokenTransition(consumed,outgoing,1-len(consumed),parent in arc.vertices))
    return tuple(out)


def cycle_block_token_options(adj, vertices, parent, child_tokens, must_cover_ports=frozenset()):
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
\
\
\
\
\
\
\

    order = cyclic_order(adj, vertices)
    k = len(order)
    index = {v: i for i, v in enumerate(order)}
    full = (1 << k) - 1
    ports = tuple(sorted(child_tokens))
    port_mask = sum(1 << index[p] for p in ports)
    parent_bit = (1 << index[parent]) if parent is not None else 0
    must_cover_mask = sum(1 << index[p] for p in must_cover_ports)
    required = (full & ~port_mask & ~parent_bit) | must_cover_mask
    all_arcs = shortest_cycle_arcs(adj, vertices, parent)

    def endpoints_of(arc):
        return tuple(dict.fromkeys((arc.left_port, arc.right_port)))

    coverage_candidates = []
    for arc in all_arcs:
        mask = sum(1 << index[v] for v in arc.vertices)
        coverage_candidates.append((mask, arc, endpoints_of(arc)))
    by_vertex = {i: tuple(item for item in coverage_candidates if item[0] & (1 << i))
                 for i in range(k)}
    by_endpoint = {}
    for item in coverage_candidates:
        for v in item[2]:
            by_endpoint.setdefault(v, []).append(item)

    memo = {}

    def solve(covered, remaining):
        key = (covered, remaining)
        if key in memo:
            return memo[key]
        if covered & required == required and not any(remaining):
            parent_covered = True if parent is None else bool(covered & parent_bit)
            memo[key] = {(0, parent_covered): (0, ())}
            return memo[key]
        remaining_map = dict(zip(ports, remaining))
        missing = next((i for i in range(k)
                         if required & (1 << i) and not covered & (1 << i)), None)
        if missing is not None:
            candidates = by_vertex[missing]
        else:
            pivot_port = next(p for p in ports if remaining_map[p] > 0)
            candidates = by_endpoint.get(pivot_port, ())
        result = {}
        for mask, arc, endpoints in candidates:
            consumed = []
            feasible = True
            for v in endpoints:
                if v in remaining_map:
                    if remaining_map[v] <= 0:
                        feasible = False
                        break
                    consumed.append(v)
            if not feasible:
                continue
            next_map = dict(remaining_map)
            for v in consumed:
                next_map[v] -= 1
            next_remaining = tuple(next_map[p] for p in ports)
            touches_here = sum(1 for v in endpoints if v == parent)
            cost_here = 1 - len(consumed)
            action = (arc.vertices, tuple(consumed))
            for (touches, parent_covered), (cost, actions) in solve(covered | mask, next_remaining).items():
                total_touches = touches + touches_here
                key2 = (total_touches, parent_covered)
                total_cost = cost + cost_here
                if key2 not in result or total_cost < result[key2][0]:
                    result[key2] = (total_cost, (action,) + actions)
        memo[key] = result
        return result

    initial_remaining = tuple(child_tokens[p] for p in ports)
    table = solve(0, initial_remaining)

    results = []
    for (touches, parent_covered), (cost, actions) in sorted(table.items()):
        arcs = tuple(arc_vertices for arc_vertices, _ in actions)
        results.append(CycleCoverOption(cost, touches, parent_covered, arcs, actions))
    return tuple(results)
