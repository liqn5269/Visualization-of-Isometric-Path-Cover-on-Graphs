# Limitations and research integrity

The legacy cactus and biconnected DP files enumerate shortest paths and optimise coverage masks. They remain preserved as historical code and are not called by the visual API.

The current cactus and clique-cycle routes use compressed bottom-up block-cut dynamic programs and are exposed up to `n <= 40`. Runtime still depends on local block size, token multiplicities, and the number of retained interface options; the 40-node bound is a tested application limit, not an asymptotic promise. The former complete-fragment solver and the `n <= 18` exhaustive oracle remain independent validation tools and are not used as the production structured routes.
