from __future__ import annotations
from collections import deque
from itertools import combinations

# These are responsiveness guardrails for the visual demonstrator, not a
# mathematical applicability condition.  The exact structured DP keeps an
# exponential local state space for one large cycle or clique block.
EXACT_DP_LIMITS = {"max_vertices": 40, "max_cycle_length": 12, "max_clique_size": 8}

def normalise(data):
    nodes = sorted({str(v) for v in data.get("nodes", [])} | {str(x) for e in data.get("edges", []) for x in e})
    adj = {v:set() for v in nodes}
    for edge in data.get("edges", []):
        if len(edge) != 2: raise ValueError("Every edge must have two endpoints.")
        a,b=map(str,edge)
        if a == b: raise ValueError("Self-loops are not allowed.")
        adj.setdefault(a,set()).add(b); adj.setdefault(b,set()).add(a)
    return {v:adj[v] for v in sorted(adj)}

def components(adj):
    unseen=set(adj); out=[]
    while unseen:
        start=min(unseen); q=[start]; seen={start}; unseen.remove(start)
        while q:
            v=q.pop()
            for u in adj[v]:
                if u not in seen: seen.add(u); unseen.remove(u); q.append(u)
        out.append(sorted(seen))
    return out

def distances(adj, source):
    d={source:0}; q=deque([source])
    while q:
        v=q.popleft()
        for u in sorted(adj[v]):
            if u not in d: d[u]=d[v]+1; q.append(u)
    return d

def shortest_path(adj,a,b):
    parent={a:None}; q=deque([a])
    while q:
        v=q.popleft()
        if v==b: break
        for u in sorted(adj[v]):
            if u not in parent: parent[u]=v;q.append(u)
    out=[]; v=b
    while v is not None: out.append(v);v=parent[v]
    return list(reversed(out))

def blocks(adj):
    # compact Tarjan implementation
    disc={}; low={}; parent={}; stack=[]; result=[]; cuts=set(); time=0
    def dfs(v):
        nonlocal time
        time+=1;disc[v]=low[v]=time; children=0
        for u in sorted(adj[v]):
            if u not in disc:
                parent[u]=v;children+=1;stack.append((v,u));dfs(u);low[v]=min(low[v],low[u])
                if low[u]>=disc[v]:
                    if parent.get(v) is not None or children>1: cuts.add(v)
                    c=set()
                    while stack:
                        e=stack.pop(); c.update(e)
                        if e==(v,u): break
                    result.append(sorted(c))
            elif u!=parent.get(v) and disc[u]<disc[v]: low[v]=min(low[v],disc[u]);stack.append((v,u))
    for v in adj:
        if v not in disc:
            parent[v]=None
            if not adj[v]: result.append([v])
            else: dfs(v)
    return result, cuts

def is_clique(adj,b): return all(v==u or u in adj[v] for v in b for u in b)
def is_cycle(adj,b): return len(b)>=3 and sum(1 for v in b for u in adj[v] if u in b)==2*len(b) and all(sum(u in b for u in adj[v])==2 for v in b)

def structured_exact_issues(adj, classification, family):
    """Return human-readable safety violations for a selected exact DP."""
    issues=[]
    if len(adj)>EXACT_DP_LIMITS["max_vertices"]:
        issues.append(f"{len(adj)} vertices exceeds the visualizer limit of {EXACT_DP_LIMITS['max_vertices']}")
    if classification["max_cycle_length"]>EXACT_DP_LIMITS["max_cycle_length"]:
        issues.append(f"longest cycle block is C{classification['max_cycle_length']}; exact mode permits at most C{EXACT_DP_LIMITS['max_cycle_length']}")
    if family=="clique-cycle" and classification["max_clique_size"]>EXACT_DP_LIMITS["max_clique_size"]:
        issues.append(f"largest clique block is K{classification['max_clique_size']}; exact mode permits at most K{EXACT_DP_LIMITS['max_clique_size']}")
    return issues

def report(adj):
    bs,cuts=blocks(adj); connected=len(components(adj))<=1
    tree=connected and len(adj)>0 and sum(map(len,adj.values()))//2==len(adj)-1
    block=connected and all(is_clique(adj,b) for b in bs)
    cactus=connected and all(len(b)==2 or is_cycle(adj,b) for b in bs)
    cc=connected and all(len(b)==2 or is_clique(adj,b) or is_cycle(adj,b) for b in bs)
    cycle_lengths=[len(b) for b in bs if is_cycle(adj,b)]
    # A triangle is both a clique and a cycle.  Count it as a cycle here,
    # matching the specialised solver's cheaper cycle classification.
    clique_sizes=[len(b) for b in bs if is_clique(adj,b) and not is_cycle(adj,b)]
    classification={"is_connected":connected,"is_tree":tree,"is_block_graph":block,"is_cactus":cactus,"is_clique_cycle_block_graph":cc,"biconnected_components":bs,"cut_vertices":sorted(cuts),"max_cycle_length":max(cycle_lengths,default=0),"max_clique_size":max(clique_sizes,default=0),"exact_dp_limits":EXACT_DP_LIMITS,"invalid_reasons":[]}
    classification["cactus_exact_issues"]=structured_exact_issues(adj,classification,"cactus")
    classification["clique_cycle_exact_issues"]=structured_exact_issues(adj,classification,"clique-cycle")
    return classification

def validate(adj, paths):
    covered=set(); bad=[]
    for p in paths:
        covered.update(p)
        valid=bool(p) and all(a in adj and b in adj[a] for a,b in zip(p,p[1:])) and len(set(p))==len(p)
        if valid and len(p)>1: valid=len(p)-1==distances(adj,p[0]).get(p[-1],-1)
        if not valid: bad.append(p)
    miss=sorted(set(adj)-covered)
    return not bad and not miss, sorted(covered), miss, bad
