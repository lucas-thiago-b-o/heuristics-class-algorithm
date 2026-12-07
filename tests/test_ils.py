"""Verificações da MQ incremental, da busca incremental e do ILS."""
import random
import unittest
from pathlib import Path
from heuristics_class_algorithm.smc import Graph, canonical, mq, read_graph, valid
from executar import construct
from heuristics_class_algorithm.smc import MQState
from executar import local_search
from heuristics_class_algorithm.ils import incremental_local_search
from heuristics_class_algorithm.ils import default_strength, ils, multistart, perturb
from tests.helpers import partitions, reference_mq

ROOT = Path(__file__).resolve().parents[1]


def random_graph(n, density, rng):
    return Graph(tuple(map(str, range(n))),
                 tuple((u, v) for u in range(n) for v in range(n) if u != v and rng.random() < density))


class ILSChecks(unittest.TestCase):
    def test_delta_matches_full_recomputation(self):
        """Todo Delta MQ coincide com MQ(depois) - MQ(antes) recalculadas por smc.mq."""
        rng = random.Random(9)
        for n in range(2, 8):
            for density in [0.2, 0.5, 0.9]:
                g = random_graph(n, density, rng)
                for _ in range(5):
                    labels = canonical([rng.randrange(n) for _ in range(n)])
                    state = MQState(g, labels)
                    self.assertAlmostEqual(state.quality, mq(g, labels), places=12)
                    for v in range(n):
                        w = state.links(v)
                        for b in range(state.k + 1):
                            if b == labels[v]:
                                continue
                            after = labels.copy()
                            after[v] = b
                            expected = mq(g, canonical(after)) - mq(g, labels)
                            self.assertAlmostEqual(state.delta(v, b, w), expected, places=12)

    def test_incremental_search_reproduces_original_on_small_graphs(self):
        rng = random.Random(31)
        for n in range(1, 7):
            for density in [0, 0.3, 0.7, 1]:
                g = random_graph(n, density, rng)
                for h in ["HC1", "HC2", "HC3"]:
                    start, _, _ = construct(g, h, random.Random(n))
                    for policy in ["BL1", "BL2"]:
                        old = local_search(g, start, policy)
                        new = incremental_local_search(g, start, policy)
                        self.assertEqual(old[0], new[0])
                        self.assertAlmostEqual(old[1], new[1], places=12)
                        self.assertEqual(len(old[3]), len(new[3]))

    def test_incremental_search_reproduces_original_on_benchmarks(self):
        """Mesma partição final e mesmo número de movimentos nas 11 instâncias."""
        for name in ["apache_zip", "bison", "boxer", "compiler", "ispell", "jodamoney",
                     "jstl", "mtunis", "nos", "rcs", "star"]:
            path = ROOT / "instances" / name
            g = read_graph(path)
            for h in ["HC1", "HC2", "HC3"]:
                start, _, _ = construct(g, h, random.Random(7))
                for policy in ["BL1", "BL2"]:
                    old = local_search(g, start, policy)
                    new = incremental_local_search(g, start, policy)
                    with self.subTest(instance=path.name, start=h, policy=policy):
                        self.assertEqual(old[0], new[0])
                        self.assertEqual(len(old[3]), len(new[3]))

    def test_perturbation_changes_partition_and_stays_valid(self):
        rng = random.Random(3)
        g = random_graph(8, 0.4, rng)
        labels = [0, 0, 0, 1, 1, 2, 2, 2]
        for strength in [1, 2, 4]:
            for _ in range(50):
                result = perturb(labels, strength, rng)
                self.assertTrue(valid(g, result))
                if strength == 1:
                    self.assertNotEqual(result, labels)
        self.assertEqual(perturb([0], 3, rng), [0])
        self.assertEqual(default_strength(13), 2)
        self.assertEqual(default_strength(37), 4)

    def test_ils_is_valid_monotone_bounded_and_reproducible(self):
        rng = random.Random(5)
        for n in range(1, 7):
            for density in [0.3, 0.8]:
                g = random_graph(n, density, rng)
                exact = float(max(reference_mq(g, z) for z in partitions(n)))
                start, _, _ = construct(g, "HC2", random.Random(0))
                first_ls = incremental_local_search(g, start)[1]
                for acceptance in ["melhor_ou_igual", "melhor"]:
                    run = ils(g, start, random.Random(11), iterations=30, acceptance=acceptance)
                    best, quality, stats, history = run
                    self.assertTrue(valid(g, best))
                    self.assertAlmostEqual(quality, mq(g, best), places=12)
                    self.assertGreaterEqual(quality, first_ls - 1e-12)
                    self.assertLessEqual(quality, exact + 1e-10)
                    self.assertTrue(all(b > a + 1e-12 for a, b in zip(history, history[1:])))
                    self.assertEqual(stats["local_searches"], 31)
                    self.assertEqual(run, ils(g, start, random.Random(11), iterations=30,
                                              acceptance=acceptance))

    def test_ils_finds_optimum_of_small_graphs(self):
        """Em grafos de até seis módulos, 50 iterações alcançam o ótimo exato."""
        rng = random.Random(17)
        for n in range(2, 7):
            g = random_graph(n, 0.5, rng)
            exact = float(max(reference_mq(g, z) for z in partitions(n)))
            start, _, _ = construct(g, "HC1", random.Random(2))
            self.assertAlmostEqual(ils(g, start, random.Random(4), iterations=50)[1], exact,
                                   places=10)

    def test_multistart_uses_requested_budget(self):
        g = read_graph(ROOT / "instances" / "compiler")
        best, quality, stats = multistart(g, random.Random(1), 5, construct)
        self.assertTrue(valid(g, best))
        self.assertAlmostEqual(quality, mq(g, best), places=12)
        self.assertEqual(stats["local_searches"], 5)
        self.assertEqual((best, quality), multistart(g, random.Random(1), 5, construct)[:2])


if __name__ == "__main__":
    unittest.main(verbosity=2)
