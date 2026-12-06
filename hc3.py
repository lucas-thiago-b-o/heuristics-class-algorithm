"""HC3: permutação aleatória dos módulos e melhor cluster destino por MQ parcial."""
from construcao import insert_modules


def construct(graph, rng):
    order = list(range(graph.n))
    rng.shuffle(order)
    return insert_modules(graph, order, rng)
