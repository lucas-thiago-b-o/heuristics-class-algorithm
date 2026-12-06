"""BL2: melhor melhoria na vizinhança de realocação de um módulo."""
from smc import TOL, mq, valid
from busca_local import MQState, relocation_neighbors


def local_search(graph, initial):
    """Examina toda a vizinhança antes de aceitar o melhor movimento encontrado."""
    if not valid(graph, initial):
        raise ValueError("Busca ou partição inicial inválida")
    labels = initial.copy()
    quality = mq(graph, labels)
    trace, evaluations = [quality], 1
    while True:
        best_labels, best_quality = None, quality
        for candidate in relocation_neighbors(labels):
            score = mq(graph, candidate)
            evaluations += 1
            if score > best_quality + TOL:
                best_labels, best_quality = candidate, score
        if best_labels is None:
            return labels, quality, evaluations, trace
        labels, quality = best_labels, best_quality
        trace.append(quality)


def incremental_local_search(graph, initial, adj=None):
    """Escolhe a melhor melhoria, avaliando a variação incremental de MQ."""
    state = MQState(graph, initial, adj)
    trace, evaluations = [state.quality], 0
    while True:
        best_move, best_delta = None, 0.0
        for v in range(graph.n):
            old, links = state.labels[v], state.links(v)
            for destination in range(state.k + 1):
                if destination == old or (destination == state.k and state.size[old] == 1):
                    continue
                gain = state.delta(v, destination, links)
                evaluations += 1
                if gain > best_delta + TOL:
                    best_move, best_delta = (v, destination), gain
        if best_move is None:
            return state.labels, mq(graph, state.labels), evaluations, trace
        state = state.moved(*best_move)
        trace.append(state.quality)
