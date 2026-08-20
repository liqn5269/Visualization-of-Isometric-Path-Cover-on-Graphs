# Validation

An output path is accepted only if consecutive vertices are edges, vertices do not repeat, and its length equals a BFS distance between its endpoints. Every result checks coverage and each path independently. The exhaustive oracle enumerates distinct shortest paths, reduces them to coverage masks, and solves a deterministic branch recurrence; it is restricted to eighteen vertices because its runtime is exponential.
