# Architecture

backend/ owns graph parsing, recognition, algorithms, validation, and trace generation. It has no browser dependency. visualization/ is the only directory containing visual UI code and consumes JSON returned by POST /api/run.

Trace events are immutable snapshots. The slider selects a snapshot by index, so **Previous** never attempts to reverse a DOM mutation. Results are deterministic because node, edge, and candidate traversal orders are sorted.

The API intentionally uses the Python standard library to make a runnable baseline possible in the supplied environment, which has no installed FastAPI, Pydantic, NetworkX, or pytest packages. The contracts mirror the requested JSON interface and can be migrated to FastAPI/Pydantic without changing the frontend.
