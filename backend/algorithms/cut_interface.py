"""Finite cut-vertex interface transitions for the compressed cactus DP."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class CutSignature:
    """A child-subtree summary at its parent cut boundary.

    ``open_paths`` counts distinct path objects whose only parent-side vertex
    is the boundary cut.  The cut itself is not marked covered here: ownership
    belongs to the parent block transition.
    """
    open_paths: int
    path_count: int


def merge_cut_signatures(child_options):
    """Return Pareto-minimal signatures after a cut-vertex merge.

    At most one endpoint from a child block may be used in each merger.  Thus
    merging paths from the same child is forbidden; it would leave and reenter
    one component of ``G-x`` and repeat the cut vertex.  With child endpoint
    counts ``a_i`` the maximum legal number of pairings is
    ``min(floor(sum(a_i)/2), sum(a_i)-max(a_i))``.  Every lower pairing count
    is feasible by omitting pairings, so no full paths need be retained.
    """
    best = {}
    for selected in product(*child_options) if child_options else [()]:
        opens=[state.open_paths for state in selected]
        base=sum(state.path_count for state in selected)
        total=sum(opens)
        maximum=min(total//2, total-max(opens,default=0))
        for pairs in range(maximum+1):
            remaining=total-2*pairs
            cost=base-pairs
            if remaining not in best or cost<best[remaining]:
                best[remaining]=cost
    return tuple(CutSignature(opens,cost) for opens,cost in sorted(best.items()))
