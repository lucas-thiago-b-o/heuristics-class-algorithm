"""HC3: permutação aleatória dos módulos e melhor cluster destino por MQ parcial."""


def construct(graph, rng, insert_modules):
    order = list(range(graph.n))
    rng.shuffle(order)
    return insert_modules(graph, order, rng)
