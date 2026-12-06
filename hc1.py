"""HC1: ordem aleatória e cluster destino sorteado uniformemente."""
from construcao import insert_modules


def construct(graph, rng):
    """Preserva a ordenação anterior ao sorteio usada no experimento original."""
    degree = graph.degrees()
    order = sorted(range(graph.n), key=lambda v: (degree[v], graph.names[v]))
    rng.shuffle(order)
    return insert_modules(graph, order, rng, random_destination=True)
