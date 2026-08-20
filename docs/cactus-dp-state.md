# Complete-fragment validation DP (legacy validation route)

`backend/algorithms/fragment_dp.py` remains a bounded exact validation solver.
The production cactus and clique-cycle API routes now use the compressed
block-cut implementation documented in `compressed-dp-roadmap.md`.

## State and invariants

A fragment is `Fragment(path, vertices, attachment, branch)`. `path` is its
full ordered vertex sequence and `vertices` is the immutable vertex set. If an
open fragment is passed through a cut vertex `x`, `attachment=x` and `branch`
identifies one component of `G-x`; its other vertices lie in that component and
the fragment intersects the boundary only at `x`. A merge is permitted only
between fragments from distinct components of `G-x`.

The implemented root recurrence stores the canonical projection
`D[covered]`: the vertices covered by closed complete fragments. This is safe
only after a fragment is closed at the root; before closure the full fragment,
attachment, and branch must be retained. A predecessor records the exact path
object, not just an endpoint. Any optimum can be normalised to at most `|V|`
paths by deleting a path that introduces no new covered vertex, making the
state space finite.

## Local and global admissibility

For an edge or clique block the intersection is at most an edge. For a cycle
block it must be a shortest cycle arc. In addition, every candidate complete
path is independently checked for simplicity and against a BFS distance in the
**whole graph**. Local shortestness is therefore never used as a substitute for
global isometry. At a cut vertex, `d(u,v)=d(u,x)+d(x,v)` is used only when `u`
and `v` are in distinct components of `G-x`.

## Correctness argument

1. A globally isometric path is simple. Its block-cut-tree trace does not
   re-enter a block, so it meets every block in one contiguous segment.
2. In a clique that segment has at most one edge; in a cycle it is a shortest
   arc, otherwise the other cycle arc shortens the whole path. Thus every IPC
   cover consists of enumerated admissible fragments.
3. The candidate generator enumerates every shortest path and retains exactly
   the candidates satisfying those local normal forms; the global BFS check
   establishes soundness. The two prior items establish completeness for the
   recognised families.
4. `D[covered]` tries every candidate covering the first uncovered vertex. An
   optimum contains one such candidate; induction on the uncovered set proves
   the recurrence attains its size. Stored predecessors reconstruct that cover.

This validation route is an exact **exponential** implementation (`n <= 30`), not a
claim of a linear Exact-CycleDP/Exact-CliqueDP. It also has deterministic
safety budgets of 100,000 candidate fragments, 200,000 DP states, and
3,000,000 transitions. Hitting a budget produces an explicit error rather than
an unbounded browser request. The full fields above are kept to make subsequent
bottom-up block-cut state compression auditable.
