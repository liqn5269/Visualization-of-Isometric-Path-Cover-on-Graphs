\
\
\
\
\
\

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

from backend.algorithms.block_cut import rooted_block_cut_tree
from backend.algorithms.cycle_interface import CycleArc, arc_token_transitions, cycle_block_token_options
from backend.validation.graph_tools import is_clique, is_cycle


@dataclass(frozen=True)
class WitnessState:
    open_paths: tuple[tuple[str, ...], ...]
    closed_paths: tuple[tuple[str, ...], ...]
    boundary_covered: bool = True

    @property
    def path_count(self):
        return len(self.open_paths)+len(self.closed_paths)


def _ending(path, vertex):
    if path[-1]==vertex: return path
    if path[0]==vertex: return tuple(reversed(path))
    raise RuntimeError(f"Open path does not end at boundary {vertex}.")


def _join_at_cut(left, right, cut):
    a=_ending(left,cut); b=_ending(right,cut)
    return a+tuple(reversed(b[:-1]))


def _pair_groups(groups, pairs, cut):
    groups=[list(group) for group in groups]
    merged=[]
    for _ in range(pairs):
        available=sorted(((len(group),i) for i,group in enumerate(groups) if group),reverse=True)
        if len(available)<2: raise RuntimeError("Illegal same-branch cut pairing.")
        i,j=available[0][1],available[1][1]
        merged.append(_join_at_cut(groups[i].pop(),groups[j].pop(),cut))
    return tuple(path for group in groups for path in group),tuple(merged)


def _cut_states(child_tables, cut):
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

    if not child_tables: return {(0,True):WitnessState((),())}
    dp={(0,0,False):(0,())}
    for branch_index,table in enumerate(child_tables):
        next_dp={}
        for (total,largest,covered),(cost,chain) in dp.items():
            for state in table.values():
                q=len(state.open_paths)
                new_total=total+q; new_largest=max(largest,q)
                new_covered=covered or state.boundary_covered
                new_cost=cost+state.path_count
                key=(new_total,new_largest,new_covered)
                if key not in next_dp or new_cost<next_dp[key][0]:
                    next_dp[key]=(new_cost,chain+(state,))
        dp=next_dp
    best={}
    for (total,largest,covered),(cost,chain) in dp.items():
        maximum=min(total//2,total-largest)
        groups=[state.open_paths for state in chain]
        base_closed=tuple(path for state in chain for path in state.closed_paths)
        for pairs in range(maximum+1):
            opens,joined=_pair_groups(groups,pairs,cut)
            if opens or pairs>0:
                out_covered=True
            else:
                out_covered=covered
            state=WitnessState(opens,base_closed+joined,out_covered)
            key=(len(opens),out_covered)
            if key not in best or state.path_count<best[key].path_count: best[key]=state
    return best


def _port_block_options(vertices, parent, child_tokens, arcs, must_cover_ports=frozenset()):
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

    ordered=tuple(sorted(vertices))
    index={v:i for i,v in enumerate(ordered)}; full=(1<<len(ordered))-1
    ports=tuple(sorted(child_tokens)); initial=tuple(child_tokens[p] for p in ports); memo={}
    port_mask=sum(1<<index[p] for p in ports)
    parent_mask=(1<<index[parent]) if parent is not None else 0
    must_cover_mask=sum(1<<index[p] for p in must_cover_ports)
    required=(full&~port_mask&~parent_mask)|must_cover_mask
    def solve(covered,remaining):
        key=(covered,remaining)
        if key in memo:return memo[key]
        if covered&required==required and not any(remaining):
            covered_parent=True if parent is None else bool(covered&parent_mask)
            memo[key]={(0,covered_parent):(0,())}; return memo[key]
        available=dict(zip(ports,remaining)); best={}
        for arc in arcs:
            mask=sum(1<<index[v] for v in arc.vertices)
            for action in arc_token_transitions(arc,parent,available):
                nxt=list(remaining)
                for port in action.consumed_ports:nxt[ports.index(port)]-=1
                if covered|mask==covered and tuple(nxt)==remaining:continue
                for (out,covered_parent),(delta,actions) in solve(covered|mask,tuple(nxt)).items():
                    signature=(out+action.outgoing_paths,covered_parent or action.parent_covered)
                    candidate=(delta+action.path_delta,((arc.vertices,action.consumed_ports),)+actions)
                    if signature not in best or candidate[0]<best[signature][0]:best[signature]=candidate
        memo[key]=best;return best
    return solve(0,initial)


def _edge_options(vertices, parent, child_tokens, must_cover_ports=frozenset()):
    ordered=tuple(sorted(vertices)); arcs=[]
    for vertex in ordered:
        role="endpoint" if vertex==parent else "absent"
        arcs.append(CycleArc((vertex,),vertex,vertex,role))
    a,b=ordered; role="endpoint" if parent in ordered else "absent"
    arcs.append(CycleArc((a,b),a,b,role))
    return _port_block_options(vertices,parent,child_tokens,arcs,must_cover_ports)


def _clique_options(vertices, parent, child_tokens, must_cover_ports=frozenset()):
    ordered=tuple(sorted(vertices)); arcs=[]
    for vertex in ordered:
        role="endpoint" if vertex==parent else "absent"
        arcs.append(CycleArc((vertex,),vertex,vertex,role))
    for i,left in enumerate(ordered):
        for right in ordered[i+1:]:
            role="endpoint" if parent in (left,right) else "absent"
            arcs.append(CycleArc((left,right),left,right,role))
    return _port_block_options(vertices,parent,child_tokens,arcs,must_cover_ports)


def _replay_actions(actions, child_states, parent, parent_covered=True):
    pools={port:list(state.open_paths) for port,state in child_states.items()}
    closed=[path for state in child_states.values() for path in state.closed_paths]
    opens=[]
    for arc_vertices,consumed in actions:
        arc=tuple(arc_vertices)
        if not consumed:path=arc
        elif len(consumed)==1:
            port=consumed[0]; child=_ending(pools[port].pop(),port)
            local=arc if arc[0]==port else tuple(reversed(arc))
            path=child+local[1:]
        else:
            left,right=consumed
            local=arc if arc[0]==left else tuple(reversed(arc))
            p1=_ending(pools[left].pop(),left); p2=_ending(pools[right].pop(),right)
            path=p1+local[1:]+tuple(reversed(p2[:-1]))
        if parent is not None and path[-1]==parent or parent is not None and path[0]==parent:
            opens.append(_ending(path,parent))
        else: closed.append(path)
    if any(pools.values()):raise RuntimeError("Block transition left child tokens unconsumed.")
    return WitnessState(tuple(opens),tuple(closed),parent_covered)


def _solve_compressed(adj, allow_cliques, rec=None):
    tree=rooted_block_cut_tree(adj); block_tables={}; cut_tables={}
    def visit_block(identifier):
        node=tree.blocks[identifier]
        for cut in node.child_cuts:visit_cut(cut)
        child_choices=[cut_tables[cut] for cut in node.child_cuts]
        best={}
        combinations=product(*(tuple(table.values()) for table in child_choices)) if child_choices else [()]
        for selected in combinations:
            if rec is not None:
                rec.metrics.operations += 1
            chosen=dict(zip(node.child_cuts,selected)); tokens={cut:len(state.open_paths) for cut,state in chosen.items()}
            must_cover={cut for cut,state in chosen.items() if len(state.open_paths)==0 and not state.boundary_covered}
            if len(node.vertices)==1:
                state=WitnessState(((node.vertices[0],),) if node.parent_cut else (),() if node.parent_cut else ((node.vertices[0],),),True)
                options=[state]
            elif len(node.vertices)==2:
                raw=_edge_options(node.vertices,node.parent_cut,tokens,must_cover); options=[]
                for (_, covered_parent),(delta,actions) in raw.items():options.append(_replay_actions(actions,chosen,node.parent_cut,covered_parent))
            elif is_cycle(adj,node.vertices):
                raw=cycle_block_token_options(adj,node.vertices,node.parent_cut,tokens,must_cover)
                options=[_replay_actions(option.actions,chosen,node.parent_cut,option.parent_covered) for option in raw]
            elif allow_cliques and is_clique(adj,node.vertices):
                raw=_clique_options(node.vertices,node.parent_cut,tokens,must_cover); options=[]
                for (_, covered_parent),(delta,actions) in raw.items():options.append(_replay_actions(actions,chosen,node.parent_cut,covered_parent))
            else: raise ValueError("Compressed cactus DP encountered a non-cycle block.")
            for state in options:
                key=(len(state.open_paths),state.boundary_covered)
                if rec is not None:



                    rec.metrics.dp_transitions += 1
                    rec.metrics.comparisons += 1
                if key not in best or state.path_count<best[key].path_count:best[key]=state
        block_tables[identifier]=best
    def visit_cut(vertex):
        node=tree.cuts[vertex]
        for identifier in node.child_blocks:visit_block(identifier)
        cut_tables[vertex]=_cut_states([block_tables[i] for i in node.child_blocks],vertex)
    visit_block(tree.root)
    answer=min(block_tables[tree.root].values(),key=lambda state:state.path_count)
    return [list(path) for path in answer.closed_paths+answer.open_paths]


def solve_compressed_cactus(adj, rec=None):
    return _solve_compressed(adj,False,rec)


def solve_compressed_clique_cycle(adj, rec=None):
    return _solve_compressed(adj,True,rec)
