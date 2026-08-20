from __future__ import annotations
from copy import deepcopy
from backend.models.contracts import AlgorithmMetrics, TraceEvent

class TraceRecorder:
    """Snapshot recorder: the UI can move backwards by selecting any snapshot."""
    def __init__(self, enabled=True): self.enabled, self.events, self.metrics = enabled, [], AlgorithmMetrics()
    def increment(self, field, amount=1): setattr(self.metrics, field, getattr(self.metrics, field) + amount)
    def record_event(self, phase, type, title, description, **snapshot):
        if self.enabled:
            self.events.append(TraceEvent(len(self.events) + 1, phase, type, title, description,
                metrics=deepcopy(self.metrics), **snapshot))
    def start_phase(self, phase, title): self.record_event(phase, "PHASE_STARTED", title, f"Started {phase}.")
    def finish_phase(self, phase, title): self.record_event(phase, "PHASE_FINISHED", title, f"Finished {phase}.")
    def export(self): return self.events
