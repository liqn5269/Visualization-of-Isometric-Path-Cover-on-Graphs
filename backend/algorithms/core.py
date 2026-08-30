from __future__ import annotations
from functools import lru_cache
from itertools import combinations
from math import ceil
from backend.models.contracts import IPCResult, ValidationReport
from backend.tracing.recorder import TraceRecorder
from backend.validation.graph_tools import blocks, components, distances, shortest_path, validate, structured_exact_issues
from backend.algorithms.fragment_dp import solve_fragment_dp
from backend.algorithms.compressed_cactus import solve_compressed_cactus, solve_compressed_clique_cycle

REF_GENERAL={"title":"Chakraborty et al. (2022), ISAAC Algorithm 1","url":"https://doi.org/10.4230/LIPIcs.ISAAC.2022.12"}
REF_TREE={"title":"Foucaud et al. (2025), CALDAM","url":"https://doi.org/10.1007/978-981-96-1300-2_11"}
REF_BLOCK={"title":"Pan and Chang (2005), Isometric-path numbers of block graphs","url":"https://doi.org/10.1016/j.ipl.2005.06.012"}

def result(aid,name,maturity,claim,gclass,paths,rec,refs,warnings=()):

    adj=rec.adj; ok,cov,miss,bad=validate(adj,paths)
    rec.record_event("Validation","PATH_VALIDATED","Validate reconstructed cover", "Each output path was checked against graph distances.",currentPaths=paths,data={"valid":ok})
    return IPCResult(aid,name,maturity,claim,gclass,len(paths),paths,rec.export(),rec.metrics,
      ValidationReport(ok,cov,miss,bad,["All paths are isometric." if ok else "Validation failed."]),refs,list(warnings))

def enumerate_paths(adj):

    paths=[[v] for v in adj]; seen={tuple(p) for p in paths}
    for a,b in combinations(sorted(adj),2):
        d=distances(adj,a); target=d.get(b)
        if target is None: continue
        def walk(v,p):
            if v==b:
                key=tuple(p); r=tuple(reversed(p))
                if key not in seen and r not in seen: seen.add(key);paths.append(p[:])
            else:
                for u in sorted(adj[v]):
                    if d.get(u)==d[v]+1 and d[u]<=target: walk(u,p+[u])
        walk(a,[a])
    return paths

def oracle_cover(adj,rec,limit=18):
    if len(adj)>limit: raise ValueError(f"Exhaustive oracle is limited to n <= {limit}; choose the labelled BFS/DAG approximation for larger general graphs.")
    candidates=enumerate_paths(adj); index={v:i for i,v in enumerate(sorted(adj))}; full=(1<<len(adj))-1
    masks=[]
    for p in candidates:
        m=sum(1<<index[v] for v in p); masks.append((m,p))
    best={}
    for m,p in masks:
        if m not in best or tuple(p)<tuple(best[m]): best[m]=p
    items=[(m,p) for m,p in best.items() if not any(m!=n and m|n==n for n,_ in best.items())]
    byv={i:[(m,p) for m,p in items if m>>i&1] for i in index.values()}
    choice={}
    @lru_cache(None)
    def solve(mask):
        rec.metrics.search_nodes+=1
        if mask==full:return 0
        pivot=next(i for i in range(len(adj)) if not mask>>i&1); bestv=len(adj)+1; bestp=None
        for pm,p in byv[pivot]:


            rec.metrics.dp_transitions+=1; rec.metrics.comparisons+=1; value=1+solve(mask|pm)
            if value<bestv:bestv,bestp=value,(pm,p)
        choice[mask]=bestp;return bestv
    solve(0); out=[];mask=0
    while mask!=full: pm,p=choice[mask];out.append(p);mask|=pm
    return out

def run_oracle(adj, trace_enabled=True, **_):
    rec=TraceRecorder(trace_enabled);rec.adj=adj;rec.start_phase("Oracle","Enumerate isometric paths")
    paths=oracle_cover(adj,rec);rec.finish_phase("Oracle","Minimum set cover solved")
    return result("exhaustive-oracle","Exhaustive Exact IPC Oracle","exhaustive-oracle","Exact, exponential-time validation oracle for small graphs.","small graph",paths,rec,[],["n <= 18 safety limit; runtime grows exponentially."])

def run_general(adj, trace_enabled=True, root=None, **_):
    rec=TraceRecorder(trace_enabled);rec.adj=adj
    if not adj: return result("general-bfs-dag","General IPC Approximation — BFS/DAG Algorithm","literature-backed-approximation","Approximation; not an exact IPC algorithm for arbitrary graphs.","general graph",[],rec,[REF_GENERAL])
    allpaths=[]
    for comp in components(adj):
      r=str(root) if root is not None and str(root) in comp else comp[0]
      rec.record_event("Input","ROOT_SELECTED",f"Select root {r}","Root selected deterministically.",activeNodes=[r])
      d={r:0};q=[r]
      while q:
        v=q.pop(0);rec.record_event("BFS","QUEUE_POP",f"Process {v}",f"Distance {d[v]}.",activeNodes=[v],data={"queue":q,"layers":d})
        for u in sorted(adj[v]):
          rec.increment("comparisons"); rec.increment("operations")
          if u not in d:d[u]=d[v]+1;q.append(u);rec.record_event("BFS","VERTEX_DISCOVERED",f"Discover {u}",f"Assigned BFS layer {d[u]} from {v}.",activeNodes=[v,u],activeEdges=[[v,u]],data={"layers":d})
      succ={v:[] for v in comp};pred={v:None for v in comp}
      for v in comp:
       for u in sorted(adj[v]):
        if d[v]+1==d[u]:succ[v].append(u);rec.record_event("DAG","EDGE_ORIENTED",f"Orient {v} → {u}","Edge follows consecutive BFS layers.",activeEdges=[[v,u]])

      def aug(v,seen):
       for u in succ[v]:
        rec.metrics.matching_attempts+=1
        if u in seen:continue
        seen.add(u)
        if pred[u] is None or aug(pred[u],seen):pred[u]=v;return True
       return False
      for v in sorted(comp,key=lambda x:(d[x],x)): aug(v,set())
      starts=sorted(v for v in comp if pred[v] is None)
      for s in starts:
       p=[s];cur=s
       while any(pred[u]==cur for u in comp):cur=next(u for u in sorted(comp) if pred[u]==cur);p.append(cur)
       allpaths.append(p);rec.record_event("Reconstruction","DIRECTED_PATH_COMPLETED",f"Recover path from {s}","DAG path is a shortest path because layers strictly increase.",currentPaths=allpaths)
    return result("general-bfs-dag","General IPC Approximation — BFS/DAG Algorithm","literature-backed-approximation","Approximation; this is not an exact IPC algorithm for arbitrary graphs.","general graph",allpaths,rec,[REF_GENERAL])

def run_tree(adj, trace_enabled=True, **_):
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

    if len(components(adj))!=1 or sum(map(len,adj.values()))//2 != len(adj)-1: raise ValueError("Tree IPC requires one connected acyclic graph.")
    rec=TraceRecorder(trace_enabled);rec.adj=adj
    if len(adj)==1:
      root=min(adj); paths=[[root]]
      rec.record_event("DFS","TREE_ROOT_SELECTED",f"Root tree at {root}","Single-vertex tree has no edges to cover.",activeNodes=[root])
    elif len(adj)==2:
      root=min(adj); other=next(u for u in adj if u!=root); paths=[[root,other]]
      rec.record_event("DFS","TREE_ROOT_SELECTED",f"Root tree at {root}","A single edge has no internal vertex; it is already one isometric path.",activeNodes=[root])
    else:
      root=min(v for v in adj if len(adj[v])>=2)
      rec.record_event("DFS","TREE_ROOT_SELECTED",f"Root tree at {root}","Rooted at an internal vertex, following Foucaud et al. (2025).",activeNodes=[root])
      closed=[]
      def pc(v,p):
        rec.record_event("DFS","DFS_ENTER_VERTEX",f"Enter {v}","DFS visits the rooted subtree.",activeNodes=[v])
        children=[u for u in sorted(adj[v]) if u!=p]
        if not children:
          rec.record_event("DFS","LEAF_REACHED",f"Leaf {v} starts an open path",f"{v} has no children; it opens a new path to be extended upward.",activeNodes=[v])
          return [[v]]
        pending=[]
        for c in children:
          rec.increment("comparisons"); rec.increment("operations")
          for path in pc(c,v):
            pending.append((path,c))









        groups={}
        for path,origin in pending:
          groups.setdefault(origin,[]).append(path)
        doubles=[o for o,ps in groups.items() if len(ps)==2]
        singles=[o for o,ps in groups.items() if len(ps)==1]
        def join(o1,o2):
          p1=groups[o1].pop(); p2=groups[o2].pop()
          joined=p1+[v]+list(reversed(p2)); closed.append(joined)
          rec.record_event("Merge","PATHS_JOINED",f"Join two open paths through {v}","The two paths come from different child subtrees, so joining them through this vertex repeats no vertex.",activeNodes=[v],currentPaths=list(closed))
        remaining=lambda: 2*len(doubles)+len(singles)
        while len(doubles)>=2 and remaining()>2:
          o1=doubles.pop(); o2=doubles.pop(); join(o1,o2); singles.append(o1); singles.append(o2)
        while doubles and remaining()>2:
          o1=doubles.pop(); o2=singles.pop(); join(o1,o2); singles.append(o1)
        while len(singles)>=2 and remaining()>2:
          o1=singles.pop(); o2=singles.pop(); join(o1,o2)
        pending=[(p,o) for o in doubles for p in groups[o]]+[(p,o) for o in singles for p in groups[o]]
        if v==root:
          if len(pending)==2:
            (p0,_),(p1,_)=pending; joined=p0+[v]+list(reversed(p1)); closed.append(joined)
            rec.record_event("Merge","ROOT_JOINS_PATHS",f"Join the last two open paths through the root {v}","No further vertex remains to extend these paths, so they are joined here.",activeNodes=[v],currentPaths=list(closed))
          elif len(pending)==1:
            (p0,_),=pending; joined=p0+[v]; closed.append(joined)
            rec.record_event("Merge","ROOT_CLOSES_PATH",f"Close the remaining path at the root {v}","One open path is left when the number of leaves is odd; the root becomes its second endpoint.",activeNodes=[v],currentPaths=list(closed))
          return []
        return [path+[v] for path,_ in pending]
      pc(root,None); paths=closed
    rec.record_event("DFS","TREE_COVER_COMPLETED","Complete bottom-up path cover",f"Theoretical value ⌈L/2⌉ = {len(paths)}.",currentPaths=paths)
    return result("tree-dfs","Exact Tree IPC — Bottom-Up DFS Path Cover","literature-backed-exact","Exact on trees; every tree path is isometric.","tree",paths,rec,[REF_TREE])

def _induced_component(adj, vertices):
    chosen=set(vertices)
    return {v:set(u for u in adj[v] if u in chosen) for v in sorted(chosen)}

def _block_pg_component(adj, rec):
\
\
\
\
\

    original_blocks, original_cuts = blocks(adj)
    f={v:(0 if v in original_cuts else 1) for v in adj}
    active={v:set(neighbours) for v,neighbours in adj.items()}
    stack=[]
    while len(active)>1:
        active_blocks, active_cuts=blocks(active)
        leaves=[]
        for block in active_blocks:
            cuts_in_block=[v for v in block if v in active_cuts]
            if len(cuts_in_block)<=1:
                leaves.append((tuple(block), cuts_in_block))
        if not leaves:
            raise RuntimeError("Block Graph PG could not find a leaf block.")
        block, cuts_in_block=min(leaves, key=lambda item:(len(item[0]),item[0]))
        y=cuts_in_block[0] if cuts_in_block else block[0]
        rec.record_event("Block reduction","LEAF_BLOCK_SELECTED",f"Select leaf block {'·'.join(block)}",f"Transfer regular labels toward {y}.",activeNodes=list(block),data={"cutVertex":y,"labels":dict(f)})
        for x in (v for v in block if v!=y):
            demand=f[x]
            f[y]+=demand
            stack.append((x,y,demand,set(block)))
            for neighbour in list(active[x]):
                active[neighbour].discard(x)
            del active[x]
            rec.increment("operations")
            rec.record_event("Block reduction","CUT_VERTEX_LABEL_UPDATED",f"Transfer f({x})={demand} to {y}",f"Updated f({y}) to {f[y]} and removed {x}.",activeNodes=[x,y],data={"labels":dict(f),"demand":demand})
    root=next(iter(active))
    paths=[[root] for _ in range(ceil(f[root]/2))]
    rec.record_event("Reconstruction","ROOT_STATE_FINALISED",f"Root demand f({root}) = {f[root]}",f"Initialise {len(paths)} root path copies.",currentPaths=paths)
    while stack:
        x,y,demand,block=stack.pop()
        for _ in range(demand):
            candidates=[]
            for i,p in enumerate(paths):
                if not p or (p[0]!=y and p[-1]!=y):
                    continue
                oriented=p if p[0]==y else list(reversed(p))



                score=0 if len(oriented)==1 else (1 if oriented[1] not in block else 2)
                candidates.append((score,i,oriented))
            index=min(candidates,default=(None,None,None))[1]
            if index is None:
                raise RuntimeError(f"PG reconstruction has no open path endpoint at {y}.")
            path=next(oriented for _,candidate_index,oriented in candidates if candidate_index==index)

            if len(path)==1:
                replacement=[x,y]
            elif len(path)==2 and path[1]==x:
                replacement=[x]
            elif len(path)==2 and path[1] in block and path[1]!=x:
                replacement=[x,path[1]]
            else:
                replacement=[x]+path
            paths[index]=replacement
            rec.record_event("Reconstruction","LOCAL_PATH_EXTENDED",f"Restore {x} through {y}","Reverse Algorithm PG reduction record.",activeNodes=[x,y],currentPaths=[p[:] for p in paths])
    return paths

def run_block_graph(adj, trace_enabled=True, **_):
    from backend.validation.graph_tools import report
    classification=report(adj)
    if not classification["is_block_graph"]:
        raise ValueError("Exact Block Graph IPC is not applicable: every biconnected component must be a clique.")
    rec=TraceRecorder(trace_enabled); rec.adj=adj
    rec.start_phase("Block decomposition","Construct block-cut structure")
    for block in classification["biconnected_components"]:
        rec.record_event("Block decomposition","BLOCK_FOUND",f"Block {'·'.join(block)}","Clique block found by Tarjan decomposition.",activeNodes=block)
    paths=[]
    for component in components(adj):
        paths.extend(_block_pg_component(_induced_component(adj,component),rec))
    rec.record_event("Reconstruction","BLOCK_GRAPH_COVER_COMPLETED","Complete Algorithm PG reconstruction","All reduction records have been replayed.",currentPaths=paths)
    return result("block-graph","Exact Block Graph IPC","literature-backed-exact","Exact Algorithm PG reduction on block graphs (Pan and Chang, 2005). The reference algorithm is linear; this trace-oriented implementation recomputes leaf blocks for clarity.","block graph",paths,rec,[REF_BLOCK])

def run_structured_oracle(adj, aid, name, maturity, required, refs, trace_enabled=True, **_):
    from backend.validation.graph_tools import report
    if not report(adj)[required]: raise ValueError(f"{name} is not applicable: input fails {required} recognition.")
    rec=TraceRecorder(trace_enabled);rec.adj=adj;rec.start_phase("Block decomposition","Build block-cut tree")
    for b in report(adj)["biconnected_components"]:rec.record_event("Block decomposition","BLOCK_FOUND",f"Block {'·'.join(b)}","Block registered for reduction / DP trace.",activeNodes=b)
    rec.start_phase("State reduction","Generate exact small-graph states")
    paths=oracle_cover(adj,rec);rec.record_event("State reduction","PATHS_RECONSTRUCTED","Reconstruct cover","Candidate state predecessors reconstructed.",currentPaths=paths);rec.finish_phase("State reduction","Complete")
    warnings=[] if maturity=="literature-backed-exact" else ["Research prototype: correctness is being experimentally evaluated; this build uses the exhaustive oracle as a small-instance reference."]
    return result(aid,name,maturity,"Exact small-instance result via exhaustive validation core." if maturity!="literature-backed-exact" else "Exact for recognised block graphs; current demonstrator safety-limits instances to n <= 12.",required.replace("is_",""),paths,rec,refs,warnings)

def run_cactus(adj, trace_enabled=True, **_):
    from backend.validation.graph_tools import report
    classification=report(adj)
    if not classification["is_cactus"]:
        raise ValueError("Exact compressed Cactus DP is not applicable: every block must be an edge or a chordless cycle.")
    issues=structured_exact_issues(adj,classification,"cactus")
    if issues:
        raise ValueError("Exact cactus visualisation is disabled: " + "; ".join(issues) + ". Use the general BFS/DAG approximation or reduce the block size.")
    rec=TraceRecorder(trace_enabled); rec.adj=adj
    rec.start_phase("Compressed block-cut DP","Process rooted block-cut tree bottom-up")
    paths=solve_compressed_cactus(adj,rec)
    rec.record_event("Reconstruction","COMPRESSED_PREDECESSORS_REPLAYED","Reconstruct cactus cover","Finite cut and cycle signatures were replayed into complete paths.",currentPaths=paths)
    rec.finish_phase("Compressed block-cut DP","Complete compressed cactus recurrence")
    return result("cactus","Exact Cactus IPC — Compressed Block-Cut DP","research-prototype","Exact bottom-up block-cut DP on recognised cactus graphs; visual safety limits: cycle blocks ≤ C12 and n ≤ 40.","cactus",paths,rec,[],["Research implementation: independently cross-checked against the exhaustive oracle on small cactus instances."])

def run_clique_cycle(adj, trace_enabled=True, **_):
    from backend.validation.graph_tools import report
    classification=report(adj)
    if not classification["is_clique_cycle_block_graph"]:
        raise ValueError("Exact compressed Clique-Cycle DP is not applicable: every block must be an edge, clique, or chordless cycle.")
    issues=structured_exact_issues(adj,classification,"clique-cycle")
    if issues:
        raise ValueError("Exact clique-cycle visualisation is disabled: " + "; ".join(issues) + ". Use the general BFS/DAG approximation or reduce the block size.")
    rec=TraceRecorder(trace_enabled); rec.adj=adj
    rec.start_phase("Compressed block-cut DP","Process clique and cycle blocks bottom-up")
    paths=solve_compressed_clique_cycle(adj,rec)
    rec.record_event("Reconstruction","COMPRESSED_PREDECESSORS_REPLAYED","Reconstruct clique-cycle cover","Finite cut, clique and cycle signatures were replayed into complete paths.",currentPaths=paths)
    rec.finish_phase("Compressed block-cut DP","Complete compressed clique-cycle recurrence")
    return result("clique-cycle","Exact Clique-Cycle IPC — Compressed Block-Cut DP","research-prototype","Exact bottom-up block-cut DP on recognised clique-cycle block graphs; visual safety limits: cycle blocks ≤ C12, clique blocks ≤ K8, and n ≤ 40.","clique-cycle",paths,rec,[],["Research implementation: independently cross-checked against the exhaustive oracle on small clique-cycle instances."])

ALGORITHMS={"general-bfs-dag":run_general,"tree-dfs":run_tree,"block-graph":run_block_graph,"cactus":run_cactus,"clique-cycle":run_clique_cycle,"exhaustive-oracle":run_oracle}
