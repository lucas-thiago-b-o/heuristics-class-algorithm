"""Verificações de MQ, viabilidade, determinismo e ótimos locais pequenos."""
import random
import tempfile
import unittest
from pathlib import Path
from algoritmos.smc import Graph, canonical, mq, read_graph, valid
from executar import construct
from executar import local_search
from algoritmos.smc import relocation_neighbors
from tests.helpers import partitions, reference_mq


class SMCChecks(unittest.TestCase):
    def test_known_value_and_label_invariance(self):
        g=Graph(tuple('ABCDEF'), ((0,1),(1,2),(2,0),(3,4),(4,5),(5,3),(2,3)))
        self.assertAlmostEqual(mq(g,[0,0,0,1,1,1]), 12/7)
        self.assertEqual(mq(g,[0]*6),1)
        self.assertEqual(mq(g,list(range(6))),0)
        self.assertAlmostEqual(mq(g,[8,8,8,30,30,30]),12/7)

    def test_parser_isolates_duplicates_loops_and_weights(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'g'
            p.write_text('node I\nA B\nB A 1\nA B\nA A\n')
            g=read_graph(p)
            self.assertEqual((g.n,len(g.edges),g.loops_removed,g.duplicates_removed),(3,2,1,1))
            p.write_text('A B 2\n')
            with self.assertRaises(ValueError): read_graph(p)

    def test_partial_excludes_unassigned_endpoints(self):
        g=Graph(tuple('ABC'), ((0,1),(1,2),(2,0)))
        self.assertEqual(mq(g,[0,0,-1],partial=True),1)
        self.assertEqual(mq(g,[0,0,1]),0.5)
        with self.assertRaises(ValueError): mq(g,[0,0,-1])

    def test_at_node_declarations_preserve_isolated_vertices_without_fake_edges(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'odem.mdg'
            path.write_text('@node I\n@node A\n@node B\nA B\nB A\n')
            graph = read_graph(path)
            self.assertEqual(graph.names, ('A', 'B', 'I'))
            self.assertEqual(graph.edges, ((0, 1), (1, 0)))
            path.write_text('node I\nA B\nB A\n')
            self.assertEqual(read_graph(path), graph)

    def test_exhaustive_small_partition_scores(self):
        rng=random.Random(722)
        for n in range(1,7):
            for density in [0,0.25,0.7,1]:
                g=Graph(tuple(map(str,range(n))), tuple((u,v) for u in range(n) for v in range(n) if u!=v and rng.random()<density))
                exact=max(reference_mq(g,z) for z in partitions(n))
                for z in partitions(n):
                    self.assertAlmostEqual(mq(g,z),float(reference_mq(g,z)),places=12)
                for h in ['HC1','HC2','HC3']:
                    initial, value, _ = construct(g,h,random.Random(51))
                    self.assertTrue(valid(g,initial))
                    self.assertLessEqual(value,float(exact)+1e-10)
                    for policy in ['BL1','BL2']:
                        result, quality, _, trace = local_search(g,initial,policy)
                        self.assertTrue(valid(g,result))
                        self.assertGreaterEqual(quality,value-1e-10)
                        self.assertLessEqual(quality,float(exact)+1e-10)
                        self.assertTrue(all(b>a+1e-12 for a,b in zip(trace,trace[1:])))
                        self.assertTrue(all(mq(g,z)<=quality+1e-12 for z in relocation_neighbors(result)))

    def test_reproducibility_and_hc2_determinism(self):
        g=Graph(tuple('ABCDEFG'), ((0,1),(1,2),(3,4),(4,5),(2,3),(6,0)))
        for h in ['HC1','HC2','HC3']:
            self.assertEqual(construct(g,h,random.Random(4)),construct(g,h,random.Random(4)))
        expected=construct(g,'HC2',random.Random(0))
        for seed in range(10):
            self.assertEqual(expected,construct(g,'HC2',random.Random(seed)))


if __name__=='__main__':
    unittest.main(verbosity=2)
