"""Stable JSON-friendly contracts shared by algorithms, API and visualisation."""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

AlgorithmMaturity = Literal["literature-backed-exact", "literature-backed-approximation", "research-prototype", "exhaustive-oracle"]

@dataclass
class AlgorithmMetrics:
    comparisons: int = 0
    operations: int = 0
    dp_transitions: int = 0
    matching_attempts: int = 0
    shortest_path_checks: int = 0
    search_nodes: int = 0
    pruned_nodes: int = 0
    elapsed_ms: float = 0.0
    peak_memory_bytes: int = 0

@dataclass
class TraceEvent:
    step: int; phase: str; type: str; title: str; description: str
    activeNodes: list[str] = field(default_factory=list)
    activeEdges: list[list[str]] = field(default_factory=list)
    completedNodes: list[str] = field(default_factory=list)
    completedEdges: list[list[str]] = field(default_factory=list)
    currentPaths: list[list[str]] = field(default_factory=list)
    openEndpoints: list[str] = field(default_factory=list)
    tokens: list[dict[str, Any]] = field(default_factory=list)
    dpState: dict[str, Any] | None = None
    data: dict[str, Any] = field(default_factory=dict)
    metrics: AlgorithmMetrics = field(default_factory=AlgorithmMetrics)
    def json(self):
        d = asdict(self); d["metrics"] = asdict(self.metrics); return d

@dataclass
class ValidationReport:
    valid: bool; covered_vertices: list[str]; uncovered_vertices: list[str]
    non_isometric_paths: list[list[str]] = field(default_factory=list)
    messages: list[str] = field(default_factory=list)

@dataclass
class IPCResult:
    algorithm_id: str; algorithm_name: str; maturity: AlgorithmMaturity
    exactness_claim: str; graph_class: str; ipc_number: int; paths: list[list[str]]
    trace: list[TraceEvent]; metrics: AlgorithmMetrics; validation: ValidationReport
    references: list[dict[str, str]]; warnings: list[str] = field(default_factory=list)
    def json(self):
        d = asdict(self); d["trace"] = [e.json() for e in self.trace]
        d["metrics"] = asdict(self.metrics); return d
