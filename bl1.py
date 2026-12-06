"""BL1: primeira melhoria na vizinhança de realocação de um módulo."""
from smc import TOL, mq, valid
from busca_local import MQState, relocation_neighbors


def local_search(graph, initial):
    """Aceita o primeiro vizinho que melhora a MQ e reinicia a varredura."""
    if not valid(graph, initial):
        raise ValueError("Busca ou partição inicial inválida")
    labels = initial.copy()
    quality = mq(graph, labels)
    trace, evaluations = [quality], 1
    while True:
        chosen = None
        for candidate in relocation_neighbors(labels):
            score = mq(graph, candidate)
            evaluations += 1
            if score > quality + TOL:
                chosen = candidate, score
                break
        if chosen is None:
            return labels, quality, evaluations, trace
        labels, quality = chosen
        trace.append(quality)


def incremental_local_search(graph, initial, adj=None):
    """Aplica a mesma primeira melhoria, avaliando a variação incremental de MQ."""
    state = MQState(graph, initial, adj)
    trace, evaluations = [state.quality], 0
    while True:
        chosen = None
        for v in range(graph.n):
            old, links = state.labels[v], state.links(v)
            for destination in range(state.k + 1):
                if destination == old or (destination == state.k and state.size[old] == 1):
                    continue
                gain = state.delta(v, destination, links)
                evaluations += 1
                if gain > TOL:
                    chosen = v, destination
                    break
            if chosen is not None:
                break
        if chosen is None:
            return state.labels, mq(graph, state.labels), evaluations, trace
        state = state.moved(*chosen)
        trace.append(state.quality)
