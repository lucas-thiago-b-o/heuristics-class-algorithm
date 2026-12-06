"""Verifica a melhor melhoria e a correção das duas formas de avaliação da BL2."""
import unittest
from heuristics_class_algorithm import bl2
from heuristics_class_algorithm.smc import Graph
from tests.helpers import check_local_optimum, search_decision_example


class BL2Checks(unittest.TestCase):
    def test_selects_best_improvement_in_the_complete_neighborhood(self):
        graph, initial = search_decision_example()
        original = initial.copy()
        _, _, _, trace = bl2.local_search(graph, initial)
        self.assertAlmostEqual(trace[0], 1 / 3, places=12)
        self.assertAlmostEqual(trace[1], 14 / 15, places=12)
        self.assertGreater(trace[1], 2 / 3)
        self.assertEqual(initial, original)

    def test_integral_and_incremental_results_are_valid_local_optima(self):
        cases = [search_decision_example(),
                 (Graph(tuple("ABCDEF"), ((0, 1), (1, 0), (1, 2), (3, 4), (4, 3))),
                  [0, 1, 1, 0, 2, 3]),
                 (Graph(("A",), ()), [0])]
        for graph, initial in cases:
            with self.subTest(n=graph.n):
                full = check_local_optimum(self, graph, initial, bl2.local_search)
                incremental = check_local_optimum(self, graph, initial, bl2.incremental_local_search)
                self.assertEqual(full[0], incremental[0])
                self.assertAlmostEqual(full[1], incremental[1], places=12)
                self.assertEqual(full[3], incremental[3])


if __name__ == "__main__":
    unittest.main(verbosity=2)
