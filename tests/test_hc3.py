"""Regras da HC3: permutação completa e escolha gulosa do cluster destino."""
import unittest
from unittest.mock import patch
import executar
from heuristics_class_algorithm import hc3
from executar import insert_modules
from heuristics_class_algorithm.smc import Graph, valid
from tests.helpers import disconnected_pairs


class HC3Checks(unittest.TestCase):
    def test_processes_the_complete_shuffled_order(self):
        order = [4, 2, 0, 3, 1]

        class FullOrder:
            def shuffle(self, items):
                self.before = list(items)
                items[:] = order

        rng = FullOrder()
        graph = Graph(tuple("ABCDE"), ((0, 1), (2, 3)))
        seen, sequence = set(), []
        original_mq = executar.mq

        def record(graph, labels, partial=False):
            if partial:
                inserted = {i for i, label in enumerate(labels) if label != -1}
                sequence.extend(sorted(inserted - seen))
                seen.update(inserted)
            return original_mq(graph, labels, partial=partial)

        with patch("executar.mq", side_effect=record):
            labels, quality, _ = hc3.construct(graph, rng, insert_modules)
        self.assertEqual(rng.before, list(range(graph.n)))
        self.assertEqual(sequence, order)
        self.assertTrue(valid(graph, labels))
        self.assertEqual(quality, 2.0)

    def test_cluster_choice_is_greedy_after_shuffling(self):
        class FixedOrder:
            def shuffle(self, items):
                items[:] = [0, 1, 2, 3]

            def randrange(self, stop):
                raise AssertionError("HC3 deve escolher o cluster por MQ, sem sorteio")

        graph = disconnected_pairs()
        labels, quality, evaluations = hc3.construct(graph, FixedOrder(), insert_modules)
        self.assertEqual(labels, [0, 0, 1, 1])
        self.assertEqual(quality, 2.0)
        self.assertEqual(evaluations, 9)


if __name__ == "__main__":
    unittest.main(verbosity=2)
