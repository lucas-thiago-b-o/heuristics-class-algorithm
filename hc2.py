"""HC2: grau total crescente e melhor cluster destino por MQ parcial."""
from construcao import insert_modules


def construct(graph, rng):
    """Desempata a ordem pelo nome e o destino pelas regras da inserção gulosa."""
    degree = graph.degrees()
    order = sorted(range(graph.n), key=lambda v: (degree[v], graph.names[v]))
    return insert_modules(graph, order, rng)
