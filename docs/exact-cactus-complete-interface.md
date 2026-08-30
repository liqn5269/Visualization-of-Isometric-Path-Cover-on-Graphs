# Exact cactus IPC: complete-interface specification

## Status and scope

This document specifies the **exact** block--cut dynamic programme for
connected cactus graphs.  It deliberately makes no polynomial-time claim.
`backend.algorithms.complete_interface_cactus` implements this state
semantics without lossy boundary compression.  Its local transition search is
exponential and guarded for engineering purposes.  The independent
`backend.algorithms.cactus_exact_cover` module retains all certified global
isometric paths and solves minimum cover exactly; it is used as an oracle.

The compressed implementation is not an implementation of this specification:
it identifies states by only the number of open paths, which is an unsafe
quotient.

## Preprocessing

Let `T` be a rooted block--cut tree of the cactus `G`.  A block is either an
edge or a chordless cycle.  For every pair of vertices, compute the graph
distance `dist_G(u,v)`.

For a block/cut node `z`, `G_z` denotes the part of `G` in the subtree rooted
at `z`, including its parent-facing cut vertex when it has one.

## Complete boundary interface

At a non-root parent-facing cut vertex `x`, an **open fragment** is a tuple

```
F = (P, s, x, b)
```

where:

* `P=(s,...,x)` is its complete vertex sequence;
* `P` is simple and has length `dist_G(s,x)`;
* `b` is the immediate child block of `x` containing all vertices of `P-x`;
* no vertex of `P-x` lies outside the already processed subtree.

The canonical representation orients every fragment toward `x` and records
the whole sequence.  Therefore two fragments with the same number of open
paths but different endpoint, branch, or internal route remain distinct.

A boundary signature is the pair

```
S_x = (Sigma_x, c_x)
```

where `Sigma_x` is the sorted multiset of complete open fragments ending at
`x`, and `c_x` records whether `x` is already covered inside the processed
subtree.  The DP entry `D_z[S_x]` is the minimum number of already closed paths in
`G_z` among partial covers satisfying all of the following invariants:

1. every vertex of `G_z-x` is covered by a closed path or an open fragment;
   `x` is covered if and only if `c_x=1`;
2. closed paths are simple and globally isometric;
3. every open object is a certified open fragment as above;
4. a path can use a child branch at most once; and
5. the only unfinished interaction with the unprocessed graph is through
   the listed fragments at `x`.

The value stores a predecessor, not merely a cost.  A state can be discarded
only when its *entire canonical signature*, including `c_x`, is identical to another signature
with no larger value.  In particular, equality of `|Sigma_x|` is not a valid
dominance rule.

## Exact transitions

### Edge block

For an edge `xy`, the local options are the singleton paths `x`, `y` and the
edge path `xy`.  An incoming fragment may be extended through the edge only
when concatenation is simple and its new length equals the distance between
its endpoints.  The transition either closes a path, produces an open
fragment at the parent cut, or covers the local vertex with a closed path.

### Cycle block

For a cycle `C=(x,v_1,...,v_{k-1},x)`, every local transition uses an arc of
length at most `floor(k/2)`.  The first executable version searches all legal
local actions while retaining their complete pending fragments; this is exact
but exponential.  It is the safe reference for a later cycle-order prefix DP,
whose prefix state will retain the same complete fragment information at its
scan frontier.

At an articulation vertex on the cycle, an attached child fragment can be
consumed only when that vertex is an endpoint of the chosen local arc.  Thus
a path never branches at an interior cycle vertex.  On an even cycle both
equal shortest arcs between antipodal endpoints are retained.  It is not a
quotient by the number of open paths and does not enumerate global
isometric-path candidates.  Replacing the local exhaustive transition search
with cycle-order DP is an optimisation step, not an exactness prerequisite.

### Articulation merge

Merge the child block tables one at a time.  Two open fragments can be joined
at cut `x` only if their immediate child-block labels differ and the joined
sequence is simple and globally isometric.  For fragments ending at `x`, this
last condition is checked directly as

```
len(P) - 1 + len(Q) - 1 == dist_G(first(P), first(Q)).
```

The joined object becomes a closed path.  Any unjoined fragment remains in
the full signature passed upward.

### Root closure

At the root block there is no parent interface.  Every remaining open
fragment is closed by allowing it to terminate at the root-facing vertex.
If `D_root[Sigma]` counts already closed paths, the resulting cover has cost

```
D_root[Sigma] + |Sigma|.
```

The answer is the minimum of this expression over all root signatures.  This
accounting is important: an open fragment is not charged while it may still
be joined with another fragment, and is charged exactly once if it survives
to the root.  At the root, only states covering every root-block vertex are
accepted; a non-root boundary may deliberately remain uncovered for its
parent-side path to cover.

## Correctness obligations

An exact implementation must prove the following by induction over `T`:

1. **Soundness:** every table entry represents a valid partial IPC cover.
2. **Completeness:** restricting any global IPC cover to `G_z` yields one
   retained complete interface state.
3. **Safe minimisation:** replacing an entry only by one with the identical
   canonical signature preserves every possible parent-side continuation.
4. **Root optimality:** the least closed root state is exactly `ip(G)`.

The standalone exact-cover reference has a shorter independent proof: it
considers every global isometric path and performs exact minimum set cover.
It remains the independent regression oracle for this recurrence.
