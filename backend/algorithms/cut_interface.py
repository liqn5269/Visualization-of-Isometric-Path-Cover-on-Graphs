
from __future__ import annotations

from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class CutSignature:
\
\
\
\
\

    open_paths: int
    path_count: int


def merge_cut_signatures(child_options):
\
\
\
\
\
\
\
\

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
