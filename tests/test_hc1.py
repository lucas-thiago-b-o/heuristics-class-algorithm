"""Regras da HC1: ordem e cluster destino sorteados."""
import random
import unittest
from heuristics_class_algorithm import hc1
from executar import insert_modules
from heuristics_class_algorithm.smc import Graph, valid
from tests.helpers import disconnected_pairs, reference_mq


class HC1Checks(unittest.TestCase):
    def test_uses_shuffled_order_and_random_destinations(self):
        class PrescribedRandom:
            def __init__(self):
                self.choices = iter([0, 0, 1, 0])
                self.stops = []

            def shuffle(self, items):
                self.before = items.copy()
                items[:] = [2, 0, 3, 1]

            def randrange(self, stop):
                self.stops.append(stop)
                value = next(self.choices)
                if not 0 <= value < stop:
                    raise AssertionError("Destino prescrito fora do intervalo sorteado")
                return value

        graph = disconnected_pairs()
        rng = PrescribedRandom()
        labels, quality, evaluations = hc1.construct(graph, rng, insert_modules)
        self.assertEqual(rng.before, [0, 1, 2, 3])
        self.assertEqual(rng.stops, [1, 2, 2, 3])
        self.assertEqual(labels, [0, 0, 0, 1])
        self.assertAlmostEqual(quality, float(reference_mq(graph, labels)), places=12)
        self.assertEqual(evaluations, 1)  # HC1 avalia MQ apenas na partição completa.

    def test_is_reproducible_and_handles_an_isolated_module(self):
        graph = Graph(tuple("ABCDE"), ((0, 1), (2, 3)))
        first = hc1.construct(graph, random.Random(27), insert_modules)
        self.assertEqual(first, hc1.construct(graph, random.Random(27), insert_modules))
        self.assertTrue(valid(graph, first[0]))
        self.assertEqual(len(first[0]), 5)
        self.assertAlmostEqual(first[1], float(reference_mq(graph, first[0])), places=12)
        self.assertEqual(first[2], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
