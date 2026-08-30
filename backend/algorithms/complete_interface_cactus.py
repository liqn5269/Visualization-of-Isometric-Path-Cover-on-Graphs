\
\
\
\
\
\
\

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import product

from backend.algorithms.block_cut import rooted_block_cut_tree
from backend.algorithms.cycle_interface import shortest_cycle_arcs
from backend.validation.graph_tools import distances, is_cycle, report


@dataclass(frozen=True, order=True)
class OpenFragment:


    path: tuple[str, ...]
    source: str


@dataclass(frozen=True)
class InterfaceState:


    opens: tuple[OpenFragment, ...]
    boundary_covered: bool
    closed: tuple[tuple[str, ...], ...]

    @property
    def cost(self):
        return len(self.closed)


def _canonical_paths(paths):
    return tuple(sorted(tuple(path) for path in paths))


def _isometric(path, all_distances):
    return len(path) == len(set(path)) and len(path) - 1 == all_distances[path[0]][path[-1]]


def _oriented_arc(arc, start):
    return arc if arc[0] == start else tuple(reversed(arc))


class CompleteInterfaceCactusDP:
\
\
\
\


    def __init__(self, adj, state_limit: int | None = None):
        if len(adj) != 1 and not report(adj)["is_cactus"]:
            raise ValueError("Complete-interface IPC DP requires a connected cactus graph.")
        self.adj = adj
        self.tree = rooted_block_cut_tree(adj)
        self.all_distances = {vertex: distances(adj, vertex) for vertex in adj}
        self.state_limit = state_limit
        self.generated_states = 0
        self.block_tables = {}
        self.cut_tables = {}

    def _guard(self):
        self.generated_states += 1
        if self.state_limit is not None and self.generated_states > self.state_limit:
            raise RuntimeError(
                f"Complete-interface cactus DP exceeded its {self.state_limit} state guard; "
                "increase the limit or use the exact-cover oracle."
            )

    @staticmethod
    def _insert(table, state):

        key = (state.opens, state.boundary_covered)
        previous = table.get(key)
        if previous is None or state.cost < previous.cost:
            table[key] = state

    def _join_at_cut(self, left, right, cut):
        if left.path[-1] != cut or right.path[-1] != cut:
            raise RuntimeError("Open fragment does not end at its merge cut.")
        path = left.path + tuple(reversed(right.path[:-1]))
        return path if _isometric(path, self.all_distances) else None

    def _cut_table(self, cut):
        node = self.tree.cuts[cut]
        for identifier in node.child_blocks:
            self._visit_block(identifier)
        child_tables = [self.block_tables[identifier] for identifier in node.child_blocks]
        if not child_tables:
            return {((), False): InterfaceState((), False, ())}

        result = {}
        for selected in product(*(tuple(table.values()) for table in child_tables)):
            base_closed = [path for state in selected for path in state.closed]
            items = [(fragment, group)
                     for group, state in enumerate(selected)
                     for fragment in state.opens]
            best_prefix_cost = {}

            def recurse(position, remaining, outgoing, closed):
                prefix_key = (
                    position,
                    tuple(sorted(remaining)),
                    tuple(sorted(fragment for fragment, _ in outgoing)),
                )
                previous = best_prefix_cost.get(prefix_key)
                if previous is not None and previous <= len(closed):
                    return
                best_prefix_cost[prefix_key] = len(closed)
                if position == len(items):
                    opens = tuple(sorted(
                        OpenFragment(fragment.path, cut) for fragment, _ in outgoing
                    ))
                    covered = (any(state.boundary_covered for state in selected)
                               or bool(outgoing) or bool(closed))
                    state = InterfaceState(opens, covered, _canonical_paths(base_closed + closed))
                    self._insert(result, state)
                    self._guard()
                    return
                if position not in remaining:
                    recurse(position + 1, remaining, outgoing, closed)
                    return
                fragment, group = items[position]

                recurse(position + 1, remaining - {position}, outgoing + [(fragment, group)], closed)


                for other_index in range(position + 1, len(items)):
                    if other_index not in remaining:
                        continue
                    other, other_group = items[other_index]
                    if group == other_group:
                        continue
                    joined = self._join_at_cut(fragment, other, cut)
                    if joined is not None:
                        recurse(position + 1, remaining - {position, other_index}, outgoing, closed + [joined])

            recurse(0, set(range(len(items))), [], [])
        return result

    def _local_arcs(self, vertices, parent):
        if len(vertices) == 1:
            return (vertices,)
        if len(vertices) == 2:
            a, b = vertices
            return ((a,), (b,), (a, b))
        if not is_cycle(self.adj, vertices):
            raise ValueError("A cactus block must be an edge or a chordless cycle.")
        return tuple(arc.vertices for arc in shortest_cycle_arcs(self.adj, vertices, parent))

    def _block_table_for_choice(self, identifier, chosen):
        node = self.tree.blocks[identifier]
        parent = node.parent_cut
        vertices = node.vertices
        local_index = {vertex: bit for bit, vertex in enumerate(vertices)}
        full_coverage = (1 << len(vertices)) - 1
        incoming = [(fragment, port)
                    for port, state in chosen.items()
                    for fragment in state.opens]
        arcs = self._local_arcs(vertices, parent)
        actions = []

        for arc in arcs:
            coverage = sum(1 << local_index[vertex] for vertex in arc)
            endpoints = tuple(dict.fromkeys((arc[0], arc[-1])))
            endpoint_items = {
                endpoint: [index for index, (_, port) in enumerate(incoming) if port == endpoint]
                for endpoint in endpoints
            }
            choices = [()]
            for endpoint in endpoints:
                if endpoint != parent:
                    choices = [existing + (candidate,)
                               for existing in choices
                               for candidate in (None, *endpoint_items[endpoint])]
            for consumed_with_nones in choices:
                consumed = tuple(index for index in consumed_with_nones if index is not None)


                attached = [(index, incoming[index][1]) for index in consumed]
                if len(attached) == 0:
                    path = arc
                elif len(attached) == 1:
                    index, port = attached[0]
                    local = _oriented_arc(arc, port)
                    path = incoming[index][0].path + local[1:]
                else:
                    (left_index, left_port), (right_index, right_port) = attached
                    if left_port == right_port:
                        continue
                    local = _oriented_arc(arc, left_port)
                    path = (incoming[left_index][0].path + local[1:] +
                            tuple(reversed(incoming[right_index][0].path[:-1])))
                if not _isometric(path, self.all_distances):
                    continue
                if parent is not None and path[-1] == parent:
                    outgoing = OpenFragment(path, identifier)
                    closed = None
                elif parent is not None and path[0] == parent:
                    outgoing = OpenFragment(tuple(reversed(path)), identifier)
                    closed = None
                else:
                    outgoing = None
                    closed = path
                actions.append((coverage, sum(1 << index for index in consumed), outgoing, closed))



        actions = tuple(set(actions))
        by_vertex = {
            bit: [action for action in actions if action[0] & (1 << bit)]
            for bit in range(len(vertices))
        }
        by_fragment = {
            bit: [action for action in actions if action[1] & (1 << bit)]
            for bit in range(len(incoming))
        }
        all_consumed = (1 << len(incoming)) - 1
        result = {}
        best_prefix_cost = {}




        initial_coverage = sum(
            1 << local_index[port]
            for port, state in chosen.items() if state.boundary_covered
        )
        parent_mask = 0 if parent is None else 1 << local_index[parent]
        required_coverage = full_coverage if parent is None else full_coverage & ~parent_mask

        def recurse(covered, consumed, opens, closed):
            prefix_key = (covered, consumed, tuple(sorted(opens)))
            previous = best_prefix_cost.get(prefix_key)
            if previous is not None and previous <= len(closed):
                return
            best_prefix_cost[prefix_key] = len(closed)
            if covered & required_coverage == required_coverage and consumed == all_consumed:
                state = InterfaceState(
                    tuple(sorted(opens)),
                    parent is None or bool(covered & parent_mask),
                    _canonical_paths(closed),
                )
                self._insert(result, state)
                self._guard()
                return
            missing_fragments = [bit for bit in range(len(incoming)) if not consumed & (1 << bit)]
            if missing_fragments:
                candidates = by_fragment[missing_fragments[0]]
            else:
                missing_vertex = next(bit for bit in range(len(vertices)) if not covered & (1 << bit))
                candidates = by_vertex[missing_vertex]
            for coverage, use, outgoing, completed in candidates:
                if use & consumed:
                    continue
                if coverage | covered == covered and use == 0:
                    continue
                recurse(
                    covered | coverage,
                    consumed | use,
                    opens + (() if outgoing is None else (outgoing,)),
                    closed + (() if completed is None else (completed,)),
                )

        recurse(initial_coverage, 0, (), ())
        return result

    def _visit_block(self, identifier):
        if identifier in self.block_tables:
            return
        node = self.tree.blocks[identifier]
        for cut in node.child_cuts:
            self._visit_cut(cut)
        child_tables = [self.cut_tables[cut] for cut in node.child_cuts]
        result = {}
        choices = product(*(tuple(table.values()) for table in child_tables)) if child_tables else [()]
        for selected in choices:
            chosen = dict(zip(node.child_cuts, selected))
            for local_state in self._block_table_for_choice(identifier, chosen).values():
                closed = _canonical_paths(
                    [path for state in selected for path in state.closed] + list(local_state.closed)
                )
                state = InterfaceState(local_state.opens, local_state.boundary_covered, closed)
                self._insert(result, state)
                self._guard()
        self.block_tables[identifier] = result

    def _visit_cut(self, cut):
        if cut not in self.cut_tables:
            self.cut_tables[cut] = self._cut_table(cut)

    def solve(self):
        self._visit_block(self.tree.root)
        table = self.block_tables[self.tree.root]
        if not table:
            raise RuntimeError("No complete-interface root state was generated.")
        answer = min(table.values(), key=lambda state: state.cost + len(state.opens))
        paths = [list(path) for path in answer.closed]
        paths.extend(list(fragment.path) for fragment in answer.opens)
        return paths


def solve_complete_interface_cactus(adj, state_limit: int | None = None):

    return CompleteInterfaceCactusDP(adj, state_limit=state_limit).solve()
