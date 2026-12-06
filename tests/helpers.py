"""Formulação independente de MQ e exemplos compartilhados pelos testes."""
from fractions import Fraction
from heuristics_class_algorithm.smc import Graph


def partitions(n, prefix=()):
    if len(prefix) == n:
        yield list(prefix)
    else:
        for c in range(max(prefix, default=-1) + 2):
            yield from partitions(n, prefix+(c,))


def reference_mq(graph, labels):
    """Formulação independente por conjuntos e frações exatas."""
    result = Fraction(0)
    for c in set(labels):
        members = {i for i, x in enumerate(labels) if x == c}
        internal = sum(u in members and v in members for u,v in graph.edges)
        boundary = sum((u in members) != (v in members) for u,v in graph.edges)
        if internal:
            result += Fraction(2*internal, 2*internal + boundary)
    return result


def disconnected_pairs():
    """Dois pares com arcos recíprocos e nenhuma dependência entre os pares."""
    return Graph(tuple("ABCD"), ((0, 1), (1, 0), (2, 3), (3, 2)))


def search_decision_example():
    """Primeira melhoria tem MQ 2/3; a melhor da mesma vizinhança tem MQ 14/15."""
    graph = Graph(tuple("ABCDE"), ((0, 3), (0, 4), (1, 3), (1, 4),
                                    (2, 3), (3, 0), (4, 1), (4, 3)))
    return graph, [0, 0, 1, 1, 2]


def check_local_optimum(test, graph, initial, search):
    """Confere viabilidade, preservação da entrada, MQ e ausência de realocação melhor."""
    from heuristics_class_algorithm.smc import TOL, canonical, valid
    original = initial.copy()
    labels, quality, evaluations, trace = search(graph, initial)
    test.assertEqual(initial, original)
    test.assertTrue(valid(graph, labels))
    test.assertAlmostEqual(quality, float(reference_mq(graph, labels)), places=12)
    test.assertGreaterEqual(quality, float(reference_mq(graph, initial)) - TOL)
    test.assertTrue(all(b > a + TOL for a, b in zip(trace, trace[1:])))
    test.assertGreaterEqual(evaluations, 0)
    for vertex in range(graph.n):
        for cluster in range(max(labels) + 2):
            neighbor = labels.copy()
            neighbor[vertex] = cluster
            neighbor = canonical(neighbor)
            test.assertLessEqual(float(reference_mq(graph, neighbor)), quality + TOL)
    return labels, quality, evaluations, trace
