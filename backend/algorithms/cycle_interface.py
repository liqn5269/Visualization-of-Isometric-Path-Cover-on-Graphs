"""Finite local interfaces for a rooted cactus cycle block.

This is the local (single-block) part of the compressed DP.  It does not use
global vertex masks: a transition is identified solely by the two ports of a
shortest cycle arc and whether the parent boundary is an endpoint, interior,
or absent.  Parent transitions may use only endpoint ports; an interior parent
boundary would make an outgoing path repeat that boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class CycleArc:
    vertices: tuple[str, ...]
    left_port: str
    right_port: str
    parent_role: str  # endpoint | interior | absent


@dataclass(frozen=True)
class CycleCoverOption:
    """A compressed local cover of one cycle block.

    ``outgoing_paths`` counts local paths which end at the parent cut and can
    therefore be extended by the parent transition.  The actual arc sequence
    is retained only as a reconstruction witness, never as a parent state.
    """
    path_count: int
    outgoing_paths: int
    parent_covered: bool
    arcs: tuple[tuple[str, ...], ...]
    actions: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = ()


@dataclass(frozen=True)
class ArcTokenTransition:
    """One local arc action after optionally attaching child open fragments."""
    consumed_ports: tuple[str, ...]
    outgoing_paths: int
    path_delta: int
    parent_covered: bool


def cyclic_order(adj, vertices):
    """Return one deterministic traversal of a chordless cycle block."""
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
    """Enumerate each undirected shortest arc exactly once.

    Singletons are included because a cut port can be covered locally without
    consuming a second port.  For antipodal vertices in an even cycle both
    equal-length arcs are retained: they have different interior coverage.
    """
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
    """Arcs which may become an open fragment at the parent cut vertex."""
    return tuple(arc for arc in shortest_cycle_arcs(adj,vertices,parent)
                 if arc.parent_role=="endpoint")


def leaf_cycle_cover_options(adj, vertices, parent):
    """Exact local set-cover transition for a leaf cycle block.

    This transition has no child-cut tokens yet.  It is deliberately bounded
    by the size of one block, rather than the size of the whole graph, and
    returns only Pareto-minimal `(outgoing_paths, parent_covered)` signatures.
    """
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
    """Enumerate finite token actions for one shortest arc.

    A child token may attach only at an arc endpoint, never in its interior.
    A parent endpoint becomes exactly one outgoing token; a parent interior
    cannot be exported because extending it would repeat the parent cut.  The
    local arc contributes one path object and each consumed child token merges
    one existing object into it, hence ``1 - consumed``.
    """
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


def cycle_block_token_options(adj, vertices, parent, child_tokens):
    """Compressed exact transition for one rooted cycle block.

    ``child_tokens`` maps each child cut port to the number of open fragments
    received from its cut transition.  The DP consumes all tokens and covers
    all vertices of this block.  Its key contains only a local coverage bitset
    and remaining token *counts*; complete fragment identities never enter the
    transition.
    """
    ordered=tuple(sorted(vertices)); index={v:i for i,v in enumerate(ordered)}
    ports=tuple(sorted(child_tokens)); initial=tuple(child_tokens[p] for p in ports)
    full=(1<<len(ordered))-1
    arcs=shortest_cycle_arcs(adj,vertices,parent)

    @lru_cache(None)
    def solve(covered, remaining):
        if covered==full and not any(remaining):
            return {(0,False):(0,(),())}  # signature: (delta, arcs, actions)
        available=dict(zip(ports,remaining)); best={}
        for arc in arcs:
            mask=sum(1<<index[v] for v in arc.vertices)
            for action in arc_token_transitions(arc,parent,available):
                next_remaining=list(remaining)
                for port in action.consumed_ports:
                    next_remaining[ports.index(port)]-=1
                next_covered=covered|mask
                if next_covered==covered and tuple(next_remaining)==remaining:
                    continue
                for (outgoing,has_parent),(delta,witness,actions) in solve(next_covered,tuple(next_remaining)).items():
                    key=(outgoing+action.outgoing_paths,has_parent or action.parent_covered)
                    candidate=(delta+action.path_delta,(arc.vertices,)+witness,
                               ((arc.vertices,action.consumed_ports),)+actions)
                    if key not in best or candidate[0]<best[key][0]: best[key]=candidate
        return best

    raw=solve(0,initial)
    return tuple(CycleCoverOption(delta,outgoing,covered,witness,actions)
                 for (outgoing,covered),(delta,witness,actions) in sorted(raw.items()))
