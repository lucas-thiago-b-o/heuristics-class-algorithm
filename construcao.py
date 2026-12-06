"""Operações compartilhadas e seleção dos três métodos construtivos."""
from smc import TOL, canonical, mq


def insert_modules(graph, order, rng, *, random_destination=False):
    """Insere cada módulo uma vez, com destino aleatório ou guloso por MQ parcial."""
    remaining = list(order)
    labels = [-1] * graph.n
    k, evaluations = 0, 0
    for _ in range(graph.n):
        v = remaining.pop(0)
        if random_destination:
            chosen = rng.randrange(k + 1)
        else:
            # Novo primeiro para preservar o desempate dos construtivos.
            chosen, best = k, float("-inf")
            for c in [k] + list(range(k)):
                labels[v] = c
                value = mq(graph, labels, partial=True)
                evaluations += 1
                if value > best + TOL:
                    chosen, best = c, value
        labels[v] = chosen
        if chosen == k:
            k += 1
    labels = canonical(labels)
    return labels, mq(graph, labels), evaluations + 1


def construct(graph, method, rng):
    """Chama o módulo de HC1, HC2 ou HC3, mantendo a interface dos experimentos."""
    if method == "HC1":
        from hc1 import construct as constructor
    elif method == "HC2":
        from hc2 import construct as constructor
    elif method == "HC3":
        from hc3 import construct as constructor
    else:
        raise ValueError("Método desconhecido")
    return constructor(graph, rng)
