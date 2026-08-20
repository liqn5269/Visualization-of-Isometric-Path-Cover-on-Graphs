# Trace events

Every event carries step, phase, title/description, active graph elements, current paths, optional state data, and a metrics snapshot. The general route emits BFS discovery, DAG orientation, matching attempts, reconstruction, and validation events. The tree route emits DFS entry, leaf endpoint, and completion events. Structured routes expose decomposition and reconstruction events.
