"""Canonical rooted block-cut trees used by compressed structured IPC DPs."""
from __future__ import annotations

from dataclasses import dataclass
from collections import deque

from backend.validation.graph_tools import blocks


@dataclass(frozen=True)
class BlockNode:
    identifier: str
    vertices: tuple[str, ...]
    parent_cut: str | None
    child_cuts: tuple[str, ...]


@dataclass(frozen=True)
class CutNode:
    vertex: str
    parent_block: str | None
    child_blocks: tuple[str, ...]


@dataclass(frozen=True)
class RootedBlockCutTree:
    """A deterministic rooted representation of the block-cut forest.

    Blocks and cut vertices alternate.  The root is always a block, so every
    non-root block has exactly one boundary cut vertex.  This ownership rule is
    important: a child subtree must cover all of its vertices *except* the
    boundary cut, whose coverage is owned by the parent block transition.
    """
    root: str
    blocks: dict[str, BlockNode]
    cuts: dict[str, CutNode]


def rooted_block_cut_tree(adj):
    raw_blocks, cut_vertices = blocks(adj)
    labelled = {f"B{i}": tuple(sorted(block)) for i, block in enumerate(raw_blocks)}
    memberships = {cut: [] for cut in cut_vertices}
    for identifier, vertices in labelled.items():
        for vertex in vertices:
            if vertex in memberships:
                memberships[vertex].append(identifier)
    for value in memberships.values():
        value.sort()

    # A single isolated vertex is represented by its singleton Tarjan block.
    root = min(labelled, key=lambda key: labelled[key])
    parent = {root: None}
    queue = deque([root])
    while queue:
        node = queue.popleft()
        neighbours = memberships.get(node, []) if node in cut_vertices else [cut for cut in labelled[node] if cut in cut_vertices]
        for neighbour in sorted(neighbours):
            if neighbour not in parent:
                parent[neighbour] = node
                queue.append(neighbour)

    block_nodes = {}
    for identifier, vertices in labelled.items():
        parent_cut = parent.get(identifier) if parent.get(identifier) in cut_vertices else None
        child_cuts = tuple(sorted(v for v in vertices if v in cut_vertices and parent.get(v) == identifier))
        block_nodes[identifier] = BlockNode(identifier, vertices, parent_cut, child_cuts)
    cut_nodes = {}
    for cut in sorted(cut_vertices):
        parent_block = parent.get(cut) if parent.get(cut) in labelled else None
        child_blocks = tuple(sorted(identifier for identifier in memberships[cut] if parent.get(identifier) == cut))
        cut_nodes[cut] = CutNode(cut, parent_block, child_blocks)
    return RootedBlockCutTree(root, block_nodes, cut_nodes)
