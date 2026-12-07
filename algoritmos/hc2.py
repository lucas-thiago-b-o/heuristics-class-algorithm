"""HC2: grau total crescente e melhor cluster destino por MQ parcial."""


def construct(graph, rng, insert_modules):
    """Desempata a ordem pelo nome e o destino pelas regras da inserção gulosa."""
    degree = graph.degrees()
    order = sorted(range(graph.n), key=lambda v: (degree[v], graph.names[v]))
    return insert_modules(graph, order, rng)
