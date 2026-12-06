"""Busca Local Iterada e multistart para SMC.

Reutiliza os construtivos e a BL1 incremental, mantendo a MQ e as regras
de perturbação e aceitação. A execução é coordenada por executar.py.
"""
from .smc import TOL, canonical, adjacency


def incremental_local_search(graph, initial, policy="BL1", adj=None):
    """Encaminha a busca incremental à estratégia escolhida."""
    if policy == "BL1":
        from .bl1 import incremental_local_search as search
    elif policy == "BL2":
        from .bl2 import incremental_local_search as search
    else:
        raise ValueError("Busca inválida")
    return search(graph, initial, adj)


def perturb(labels, strength, rng):
    """Aplica `strength` realocações aleatórias que alteram a partição.

    Cada uma sorteia um módulo e um cluster destino entre os existentes e
    um novo; sorteios que não mudam a partição são refeitos.
    """
    labels = labels.copy()
    n = len(labels)
    if n < 2:
        return labels
    for _ in range(strength):
        while True:
            k = max(labels) + 1
            v, b = rng.randrange(n), rng.randrange(k + 1)
            singleton = labels.count(labels[v]) == 1
            if b != labels[v] and not (b == k and singleton):
                break
        labels[v] = b
        labels = canonical(labels)
    return labels


def default_strength(n):
    """Número de realocações por perturbação: 10% dos módulos, no mínimo 2."""
    return max(2, round(0.10 * n))


def ils(graph, initial, rng, iterations=200, strength=None, acceptance="melhor_ou_igual",
        policy="BL1"):
    """ILS: busca local, depois perturbação + busca local por `iterations` vezes.

    acceptance:
      - "melhor_ou_igual": a nova solução substitui a corrente se não for pior
        (permite caminhar em platôs);
      - "melhor": a perturbação parte sempre da melhor solução encontrada.
    Orçamento: iterations + 1 buscas locais. Retorna a melhor partição, sua
    MQ (por smc.mq) e estatísticas da execução.
    """
    if acceptance not in ("melhor_ou_igual", "melhor") or iterations < 0:
        raise ValueError("Parâmetros do ILS inválidos")
    strength = default_strength(graph.n) if strength is None else strength
    if strength < 1:
        raise ValueError("A perturbação deve ter força >= 1")
    adj = adjacency(graph)
    current, current_q, evaluations, _ = incremental_local_search(graph, initial, policy, adj)
    best, best_q = current, current_q
    history, accepted, improvements = [best_q], 0, 0
    for _ in range(iterations):
        start = perturb(current if acceptance == "melhor_ou_igual" else best, strength, rng)
        candidate, candidate_q, used, _ = incremental_local_search(graph, start, policy, adj)
        evaluations += used
        if candidate_q > best_q + TOL:
            best, best_q = candidate, candidate_q
            improvements += 1
            history.append(best_q)
        if candidate_q >= current_q - TOL:
            current, current_q = candidate, candidate_q
            accepted += 1
    stats = dict(iterations=iterations, local_searches=iterations + 1, strength=strength,
                 accepted=accepted, improvements=improvements, delta_evaluations=evaluations)
    return best, best_q, stats, history


def multistart(graph, rng, starts, construct_fn, constructor="HC3", policy="BL1"):
    """Multistart com `starts` construções + buscas locais.

    Recebe a função de construção do executor, sem importar esse módulo.
    """
    adj = adjacency(graph)
    best, best_q, evaluations = None, float("-inf"), 0
    for _ in range(starts):
        labels, _, _ = construct_fn(graph, constructor, rng)
        result, quality, used, _ = incremental_local_search(graph, labels, policy, adj)
        evaluations += used
        if quality > best_q + TOL:
            best, best_q = result, quality
    return best, best_q, dict(local_searches=starts, delta_evaluations=evaluations)
