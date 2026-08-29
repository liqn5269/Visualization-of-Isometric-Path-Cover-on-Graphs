import unittest
from backend.api.server import execute_algorithm
from backend.algorithms.core import ALGORITHMS
from backend.validation.graph_tools import normalise, report
from backend.algorithms.block_cut import rooted_block_cut_tree
from backend.algorithms.cycle_interface import arc_token_transitions, cycle_block_token_options, cyclic_order, leaf_cycle_cover_options, outgoing_cycle_arcs, shortest_cycle_arcs
from backend.algorithms.cut_interface import CutSignature, merge_cut_signatures

def graph(nodes, edges): return normalise({"nodes":nodes,"edges":edges})
class IPCSystemTests(unittest.TestCase):
 def test_api_execution_reports_peak_solver_memory(self):
  g=graph(["a","b","c"],[("a","b"),("b","c")])
  result=execute_algorithm("tree-dfs",g,trace_enabled=False)
  self.assertGreater(result.metrics.peak_memory_bytes,0)
  self.assertGreaterEqual(result.metrics.elapsed_ms,0)
  payload=result.json()
  self.assertEqual(payload["metrics"]["peak_memory_bytes"],result.metrics.peak_memory_bytes)
 def test_tree_equals_oracle(self):
  g=graph(list("abcdef"),[("a","b"),("b","c"),("b","d"),("d","e"),("d","f")])
  tree=ALGORITHMS["tree-dfs"](g); oracle=ALGORITHMS["exhaustive-oracle"](g)
  self.assertTrue(tree.validation.valid); self.assertEqual(tree.ipc_number,oracle.ipc_number)
 def test_odd_leaf_tree_covers_every_terminal_branch(self):
  # Regression: pairing leaves at ceil(L/2) missed h in this five-leaf tree.
  g=graph(list("abcdefghi"),[("a","b"),("a","c"),("b","d"),("b","e"),("c","f"),("c","g"),("f","h"),("f","i")])
  tree=ALGORITHMS["tree-dfs"](g); oracle=ALGORITHMS["exhaustive-oracle"](g)
  self.assertTrue(tree.validation.valid, tree.validation.messages)
  self.assertEqual(set().union(*map(set,tree.paths)),set(g))
  self.assertEqual(tree.ipc_number,3)
  self.assertEqual(tree.ipc_number,oracle.ipc_number)
 def test_block_graph_pg_matches_oracle(self):
  g=graph(list("abcde"),[("a","b"),("a","c"),("b","c"),("c","d"),("c","e"),("d","e")])
  pg=ALGORITHMS["block-graph"](g); oracle=ALGORITHMS["exhaustive-oracle"](g)
  self.assertTrue(pg.validation.valid,pg.validation.messages)
  self.assertEqual(pg.ipc_number,oracle.ipc_number)
 def test_block_graph_pg_scales_beyond_oracle_limit(self):
  edges=[]
  for i in range(12): edges.extend([( "c",f"a{i}"),( "c",f"b{i}"),(f"a{i}",f"b{i}")])
  g=graph([],edges); result=ALGORITHMS["block-graph"](g)
  self.assertEqual(len(g),25); self.assertTrue(result.validation.valid)
  self.assertEqual(result.ipc_number,12)
 def test_cactus_fragment_dp_matches_independent_oracle(self):
  # Two C4 blocks joined at c, followed by a pendant chain.  This exercises
  # shortest-cycle-arc selection and multiple cut-vertex interfaces.
  g=graph(list("abcdefghij"),[("a","b"),("b","c"),("c","d"),("d","a"),("c","e"),("e","f"),("f","g"),("g","c"),("f","h"),("h","i"),("i","j")])
  self.assertTrue(report(g)["is_cactus"])
  dp=ALGORITHMS["cactus"](g); oracle=ALGORITHMS["exhaustive-oracle"](g)
  self.assertTrue(dp.validation.valid,dp.validation.messages)
  self.assertEqual(dp.ipc_number,oracle.ipc_number)
 def test_clique_cycle_fragment_dp_matches_independent_oracle(self):
  # A K4 block (not a cactus block), a C4 block, and a pendant chain.
  edges=[]
  for a in "abcd":
   for b in "abcd":
    if a<b: edges.append((a,b))
  edges.extend([("d","e"),("e","f"),("f","g"),("g","d"),("f","h"),("h","i"),("i","j")])
  g=graph(list("abcdefghij"),edges)
  self.assertFalse(report(g)["is_cactus"]); self.assertTrue(report(g)["is_clique_cycle_block_graph"])
  dp=ALGORITHMS["clique-cycle"](g); oracle=ALGORITHMS["exhaustive-oracle"](g)
  self.assertTrue(dp.validation.valid,dp.validation.messages)
  self.assertEqual(dp.ipc_number,oracle.ipc_number)
 def test_fragment_algorithms_reject_wrong_graph_family(self):
  g=graph(list("abcd"),[("a","b"),("b","c"),("c","d"),("d","a"),("a","c")])
  with self.assertRaises(ValueError): ALGORITHMS["cactus"](g)
  with self.assertRaises(ValueError): ALGORITHMS["clique-cycle"](g)
 def test_cactus_visualiser_rejects_cycle_longer_than_safe_limit(self):
  nodes=[f"v{i}" for i in range(13)]
  g=graph(nodes,[(nodes[i],nodes[(i+1)%len(nodes)]) for i in range(len(nodes))])
  self.assertTrue(report(g)["is_cactus"])
  self.assertIn("C13",report(g)["cactus_exact_issues"][0])
  with self.assertRaises(ValueError): ALGORITHMS["cactus"](g)
 def test_clique_cycle_visualiser_rejects_clique_larger_than_safe_limit(self):
  nodes=[f"v{i}" for i in range(9)]
  g=graph(nodes,[(a,b) for i,a in enumerate(nodes) for b in nodes[i+1:]])
  self.assertTrue(report(g)["is_clique_cycle_block_graph"])
  self.assertIn("K9",report(g)["clique_cycle_exact_issues"][0])
  with self.assertRaises(ValueError): ALGORITHMS["clique-cycle"](g)
 def test_rooted_block_cut_tree_has_single_owned_boundary(self):
  g=graph(list("abcdefg"),[("a","b"),("b","c"),("c","a"),("c","d"),("d","e"),("e","f"),("f","c"),("f","g")])
  tree=rooted_block_cut_tree(g)
  self.assertEqual(set(tree.cuts),{"c","f"})
  self.assertTrue(all(node.parent_cut is None or node.parent_cut in tree.cuts for node in tree.blocks.values()))
  self.assertEqual(sum(len(node.child_blocks) for node in tree.cuts.values()),len(tree.blocks)-1)
 def test_cycle_interface_preserves_both_even_cycle_shortest_arcs(self):
  g=graph(list("abcd"),[("a","b"),("b","c"),("c","d"),("d","a")])
  self.assertEqual(cyclic_order(g,["a","b","c","d"]),("a","b","c","d"))
  arcs=shortest_cycle_arcs(g,["a","b","c","d"],"a")
  antipodal=[arc.vertices for arc in arcs if {arc.left_port,arc.right_port}=={"a","c"}]
  self.assertEqual(set(antipodal),{("a","b","c"),("c","d","a")})
  outgoing=outgoing_cycle_arcs(g,["a","b","c","d"],"a")
  self.assertTrue(all(arc.vertices[0]=="a" or arc.vertices[-1]=="a" for arc in outgoing))
 def test_cut_interface_never_pairs_paths_from_one_child_branch(self):
  # The two endpoints from the first child cannot be joined through the cut;
  # only one may pair with the endpoint from the second child.
  merged=merge_cut_signatures([(CutSignature(2,2),),(CutSignature(1,1),)])
  self.assertEqual({(state.open_paths,state.path_count) for state in merged},{(3,3),(1,2)})
 def test_leaf_cycle_transition_is_local_and_compressed(self):
  g=graph(list("abcd"),[("a","b"),("b","c"),("c","d"),("d","a")])
  options=leaf_cycle_cover_options(g,["a","b","c","d"],"a")
  self.assertTrue(options)
  self.assertEqual(min(option.path_count for option in options),2)
  self.assertTrue(all(option.parent_covered for option in options))
 def test_cycle_arc_consumes_only_endpoint_child_tokens(self):
  g=graph(list("abcd"),[("a","b"),("b","c"),("c","d"),("d","a")])
  arc=next(arc for arc in shortest_cycle_arcs(g,["a","b","c","d"],"a") if arc.vertices==("a","b","c"))
  actions=arc_token_transitions(arc,"a",{"b":9,"c":1})
  self.assertEqual({action.consumed_ports for action in actions},{(),("c",)})
  attached=next(action for action in actions if action.consumed_ports==("c",))
  self.assertEqual((attached.outgoing_paths,attached.path_delta),(1,0))
 def test_cycle_block_transition_consumes_child_token_without_full_path_state(self):
  g=graph(list("abcd"),[("a","b"),("b","c"),("c","d"),("d","a")])
  options=cycle_block_token_options(g,["a","b","c","d"],"a",{"c":1})
  self.assertTrue(options)
  # The child path and arc a-b-c merge without increasing the count, but d
  # still needs a local covering arc; the complete local transition costs one.
  self.assertIn((1,1),{(option.path_count,option.outgoing_paths) for option in options})
 def test_cactus_fragment_dp_25_vertex_structured_smoke(self):
  # This is intentionally beyond the oracle limit. It validates that the
  # specialised finite-state route supports the dissertation's 25-node scale
  # on a representative decomposable cactus; it is not a complexity claim.
  edges=[]
  for i in range(5):
   vs=[f"v{4*i+j}" for j in range(4)]
   edges.extend((vs[j],vs[(j+1)%4]) for j in range(4))
   if i: edges.append((f"v{4*(i-1)+2}",vs[0]))
  edges.extend(("v18",f"v{i}") for i in range(20,25))
  g=graph([],edges); self.assertEqual(len(g),25)
  dp=ALGORITHMS["cactus"](g)
  self.assertTrue(dp.validation.valid,dp.validation.messages)
 def test_cactus_fragment_dp_30_vertex_structured_smoke(self):
  edges=[]
  for i in range(6):
   vs=[f"v{4*i+j}" for j in range(4)]
   edges.extend((vs[j],vs[(j+1)%4]) for j in range(4))
   if i: edges.append((f"v{4*(i-1)+2}",vs[0]))
  edges.extend(("v22",f"v{i}") for i in range(24,30))
  g=graph([],edges); self.assertEqual(len(g),30)
  dp=ALGORITHMS["cactus"](g)
  self.assertTrue(dp.validation.valid,dp.validation.messages)
 def test_compressed_cactus_dp_40_vertex_structured_smoke(self):
  edges=[]
  for i in range(8):
   vs=[f"v{4*i+j}" for j in range(4)]
   edges.extend((vs[j],vs[(j+1)%4]) for j in range(4))
   if i: edges.append((f"v{4*(i-1)+2}",vs[0]))
  edges.extend(("v30",f"v{i}") for i in range(32,40))
  g=graph([],edges); self.assertEqual(len(g),40)
  dp=ALGORITHMS["cactus"](g,trace_enabled=False)
  self.assertTrue(dp.validation.valid,dp.validation.messages)
  self.assertEqual(dp.ipc_number,5)
 def test_compressed_clique_cycle_dp_40_vertex_structured_smoke(self):
  edges=[]; anchor="v0"; next_id=1
  for i in range(13):
   new=[f"v{next_id+j}" for j in range(3)]; next_id+=3; vertices=[anchor]+new
   if i%2==0:
    edges.extend((vertices[x],vertices[y]) for x in range(4) for y in range(x+1,4))
   else:
    edges.extend((vertices[j],vertices[(j+1)%4]) for j in range(4))
   anchor=new[-1]
  g=graph([],edges); self.assertEqual(len(g),40)
  dp=ALGORITHMS["clique-cycle"](g,trace_enabled=False)
  self.assertTrue(dp.validation.valid,dp.validation.messages)
  self.assertEqual(dp.ipc_number,11)
 def test_general_paths_are_isometric(self):
  g=graph(list("abcd"),[("a","b"),("b","c"),("c","d"),("a","d")]); r=ALGORITHMS["general-bfs-dag"](g)
  self.assertTrue(r.validation.valid); self.assertIn("not an exact",r.exactness_claim)
 def test_recognition_and_rejection(self):
  g=graph(list("abcd"),[("a","b"),("b","c"),("c","d"),("d","a"),("a","c")]); self.assertFalse(report(g)["is_cactus"])
  with self.assertRaises(ValueError): ALGORITHMS["tree-dfs"](g)
 def test_tracing_does_not_change_result(self):
  g=graph(["a","b","c"],[("a","b"),("b","c")]); a=ALGORITHMS["tree-dfs"](g,trace_enabled=True); b=ALGORITHMS["tree-dfs"](g,trace_enabled=False)
  self.assertEqual(a.paths,b.paths); self.assertEqual(a.ipc_number,b.ipc_number)
