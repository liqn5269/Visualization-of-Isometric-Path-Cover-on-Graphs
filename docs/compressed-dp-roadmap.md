# Compressed block-cut DP roadmap

The first implementation step is a canonical rooted block-cut tree in
`backend/algorithms/block_cut.py`. A non-root block has one parent cut vertex;
that cut vertex is owned by the parent block for coverage. This prevents the
common double-counting error where both a child and a parent claim to cover the
same articulation vertex.

The proposed cactus cut interface is `D_x[k, c, sigma]`, where `k` is the
number of open paths ending at the parent boundary, `c` records whether the
parent-owned cut has already been covered by an incident local segment, and
`sigma` distinguishes the finite cycle-arc endpoint types. A block transition
may pair only tokens originating in distinct child block branches.

The cactus implementation now applies these states bottom-up. Two child
solutions with the same open-path count have identical parent continuations:
every open path ends at the same articulation, and a parent block uses only
that endpoint and its branch identity. Retaining the lower-cost witness is
therefore safe. Cycle transitions consume tokens only at arc endpoints and cut
transitions pair tokens only across distinct child branches. Complete paths are
stored only in predecessor witnesses and independently validated after replay.

The implementation has been cross-checked against the exhaustive oracle on a
deterministic random corpus of small cactus graphs and includes a 40-vertex
structured regression case. The complete-fragment solver remains available as
an additional counterexample oracle.
