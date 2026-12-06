"""Regras da HC2: grau crescente, desempates e inserção gulosa sem sorteio."""
import random
import unittest
from heuristics_class_algorithm import hc2
from executar import insert_modules
from heuristics_class_algorithm.smc import Graph
from tests.helpers import disconnected_pairs, reference_mq


class HC2Checks(unittest.TestCase):
    def test_orders_by_degree_then_name_without_randomness(self):
        class NoRandom:
            def shuffle(self, items):
                raise AssertionError("HC2 não deve embaralhar os módulos")

            def randrange(self, stop):
                raise AssertionError("HC2 não deve sortear clusters")

        graph = Graph(("Z", "C", "A", "B"), ((0, 2), (0, 1)))
        observed = []

        def record_order(graph, order, rng, **options):
            observed.extend(order)
            return insert_modules(graph, order, rng, **options)

        labels, quality, _ = hc2.construct(graph, NoRandom(), record_order)
        self.assertEqual(observed, [3, 2, 1, 0])
        self.assertAlmostEqual(quality, float(reference_mq(graph, labels)), places=12)

    def test_greedy_insertion_keeps_disconnected_pairs_separate(self):
        graph = disconnected_pairs()
        for seed in [0, 9, 81]:
            with self.subTest(seed=seed):
                labels, quality, evaluations = hc2.construct(graph, random.Random(seed), insert_modules)
                self.assertEqual(labels, [0, 0, 1, 1])
                self.assertEqual(quality, 2.0)
                self.assertEqual(evaluations, 9)


if __name__ == "__main__":
    unittest.main(verbosity=2)
