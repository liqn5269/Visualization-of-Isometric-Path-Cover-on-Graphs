import unittest
import random

from backend.algorithms.cactus_exact_cover import solve_exact_cactus_cover
from backend.algorithms.complete_interface_cactus import solve_complete_interface_cactus
from backend.algorithms.core import run_oracle
from backend.validation.graph_tools import normalise, validate


class ExactCactusCoverTests(unittest.TestCase):

    @staticmethod
    def _random_cactus(seed, size):
        rng = random.Random(seed)
        vertices = ["v0"]
        edges = []
        next_id = 1
        while next_id < size:
            parent = rng.choice(vertices)
            if next_id + 2 <= size and rng.random() < 0.25:
                cycle_size = min(rng.choice((3, 4)), size - next_id + 1)
                added = [f"v{i}" for i in range(next_id, next_id + cycle_size - 1)]
                next_id += cycle_size - 1
                cycle = [parent, *added]
                edges.extend(zip(cycle, cycle[1:] + [parent]))
                vertices.extend(added)
            else:
                vertex = f"v{next_id}"
                next_id += 1
                vertices.append(vertex)
                edges.append((parent, vertex))
        return normalise({"nodes": vertices, "edges": edges})

    def test_regression_counterexample_returns_two_paths(self):
        graph = normalise({
            "nodes": [f"v{i}" for i in range(8)],
            "edges": [
                ("v0", "v1"), ("v1", "v2"), ("v2", "v3"), ("v3", "v0"),
                ("v0", "v4"), ("v1", "v5"), ("v1", "v6"), ("v2", "v7"),
            ],
        })
        cover = solve_exact_cactus_cover(graph)
        valid, *_ = validate(graph, cover)
        self.assertTrue(valid)
        self.assertEqual(len(cover), 2)

    def test_complete_interface_dp_keeps_the_optimal_fragment_state(self):
        graph = normalise({
            "nodes": [f"v{i}" for i in range(8)],
            "edges": [
                ("v0", "v1"), ("v1", "v2"), ("v2", "v3"), ("v3", "v0"),
                ("v0", "v4"), ("v1", "v5"), ("v1", "v6"), ("v2", "v7"),
            ],
        })
        cover = solve_complete_interface_cactus(graph, state_limit=100_000)
        oracle = run_oracle(graph, trace_enabled=False).paths
        valid, *_ = validate(graph, cover)
        self.assertTrue(valid)
        self.assertEqual(len(cover), len(oracle))
        self.assertEqual(len(cover), 2)

    def test_complete_interface_dp_can_leave_parent_boundary_uncovered(self):



        graph = normalise({
            "nodes": [f"n{i}" for i in range(1, 9)],
            "edges": [
                ("n1", "n2"), ("n2", "n3"), ("n2", "n5"), ("n2", "n8"),
                ("n3", "n4"), ("n3", "n7"), ("n4", "n5"), ("n5", "n6"),
            ],
        })
        cover = solve_complete_interface_cactus(graph, state_limit=500_000)
        oracle = run_oracle(graph, trace_enabled=False).paths
        valid, *_ = validate(graph, cover)
        self.assertTrue(valid)
        self.assertEqual(len(cover), len(oracle))
        self.assertEqual(len(cover), 2)

    def test_complete_interface_dp_matches_oracle_on_deterministic_corpus(self):
        for size in range(1, 9):
            for seed in range(12):
                graph = self._random_cactus(size * 1000 + seed, size)
                cover = solve_complete_interface_cactus(graph, state_limit=500_000)
                oracle = run_oracle(graph, trace_enabled=False).paths
                valid, *_ = validate(graph, cover)
                self.assertTrue(valid, (size, seed, cover))
                self.assertEqual(len(cover), len(oracle), (size, seed, cover, oracle))
