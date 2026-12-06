"""Iterated Local Search (ILS) para SMC, com avaliação incremental de MQ.

Módulo de funções, sem interface de terminal; o experimento fica em
executar_ils.py. Reutiliza a leitura, a normalização e a MQ de smc.py,
que permanece inalterado para preservar a reprodução das rodadas anteriores.

Avaliação incremental: ao mover o módulo v do cluster a para o cluster b,
só mudam mu e epsilon de a e de b. Sendo w[c] o número de arcos (nos dois
sentidos) entre v e os módulos de c, e d(v) o grau total de v:

    mu_a'  = mu_a - w[a]          eps_a' = eps_a - (d(v) - w[a]) + w[a]
    mu_b'  = mu_b + w[b]          eps_b' = eps_b - w[b] + (d(v) - w[b])

Logo, Delta MQ = CF(a') + CF(b') - CF(a) - CF(b), em O(1) depois de
calcular w em O(d(v)). Uma varredura completa custa O(m + n k), em vez de
O(n k (n + m)) com o recálculo completo de smc.local_search.
"""
from smc import TOL, canonical, construct, mq, valid


def cluster_factor(internal, external):
    return 0.0 if internal == 0 else 2 * internal / (2 * internal + external)


def adjacency(graph):
    """Lista de vizinhos com multiplicidade: um arco recíproco conta duas vezes."""
    adj = [[] for _ in range(graph.n)]
    for u, v in graph.edges:
        adj[u].append(v)
        adj[v].append(u)
    return adj


class MQState:
    """Partição canônica com mu, epsilon e tamanho de cada cluster."""

    def __init__(self, graph, labels, adj=None):
        if not valid(graph, labels):
            raise ValueError("Partição inválida")
        self.graph = graph
        self.adj = adjacency(graph) if adj is None else adj
        self.labels = list(labels)
        k = max(self.labels) + 1
        self.internal, self.external, self.size = [0] * k, [0] * k, [0] * k
        for c in self.labels:
            self.size[c] += 1
        for u, v in graph.edges:
            a, b = self.labels[u], self.labels[v]
            if a == b:
                self.internal[a] += 1
            else:
                self.external[a] += 1
                self.external[b] += 1
        self.quality = sum(cluster_factor(i, e) for i, e in zip(self.internal, self.external))

    @property
    def k(self):
        return len(self.size)

    def links(self, v):
        """w[c]: arcos entre v e os demais módulos de cada cluster c."""
        w = [0] * (self.k + 1)
        for u in self.adj[v]:
            w[self.labels[u]] += 1
        return w

    def delta(self, v, b, w):
        """Variação exata de MQ ao mover v para b (b == k cria um cluster novo)."""
        a, d = self.labels[v], len(self.adj[v])
        ia, ea = self.internal[a], self.external[a]
        ib, eb = (self.internal[b], self.external[b]) if b < self.k else (0, 0)
        new_a = cluster_factor(ia - w[a], ea - (d - w[a]) + w[a])
        new_b = cluster_factor(ib + w[b], eb - w[b] + (d - w[b]))
        return new_a + new_b - cluster_factor(ia, ea) - cluster_factor(ib, eb)

    def moved(self, v, b):
        """Nova partição canônica após mover v para b (recalculada em O(n + m))."""
        labels = self.labels.copy()
        labels[v] = b
        return MQState(self.graph, canonical(labels), self.adj)


def incremental_local_search(graph, initial, policy="BL1", adj=None):
    """Mesma vizinhança, ordem e aceitação de smc.local_search, com Delta MQ.

    Ordem: módulos por índice; clusters destino por rótulo, cluster novo por
    último. Exclui o único movimento que não altera a partição (módulo
    sozinho para um cluster novo). Retorna rótulos, MQ (recalculada por
    smc.mq), número de Delta avaliados e histórico de MQ.
    """
    if policy not in ("BL1", "BL2"):
        raise ValueError("Busca inválida")
    state = MQState(graph, initial, adj)
    trace, evaluations = [state.quality], 0
    while True:
        best_move, best_delta = None, 0.0
        for v in range(graph.n):
            old, w = state.labels[v], state.links(v)
            for b in range(state.k + 1):
                if b == old or (b == state.k and state.size[old] == 1):
                    continue
                gain = state.delta(v, b, w)
                evaluations += 1
                if gain > best_delta + TOL:
                    best_move, best_delta = (v, b), gain
                    if policy == "BL1":
                        break
            if policy == "BL1" and best_move is not None:
                break
        if best_move is None:
            return state.labels, mq(graph, state.labels), evaluations, trace
        state = state.moved(*best_move)
        trace.append(state.quality)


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


def multistart(graph, rng, starts, constructor="HC3", policy="BL1"):
    """Referência com o mesmo orçamento: `starts` construções + buscas locais."""
    adj = adjacency(graph)
    best, best_q, evaluations = None, float("-inf"), 0
    for _ in range(starts):
        labels, _, _ = construct(graph, constructor, rng)
        result, quality, used, _ = incremental_local_search(graph, labels, policy, adj)
        evaluations += used
        if quality > best_q + TOL:
            best, best_q = result, quality
    return best, best_q, dict(local_searches=starts, delta_evaluations=evaluations)
