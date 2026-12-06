"""Vizinhança, avaliação de MQ e seleção compartilhadas por BL1 e BL2.

Avaliação incremental: ao mover o módulo v do cluster a para o cluster b,
só mudam mu e epsilon de a e de b. Sendo w[c] o número de arcos (nos dois
sentidos) entre v e os módulos de c, e d(v) o grau total de v:

    mu_a'  = mu_a - w[a]          eps_a' = eps_a - (d(v) - w[a]) + w[a]
    mu_b'  = mu_b + w[b]          eps_b' = eps_b - w[b] + (d(v) - w[b])

Logo, Delta MQ = CF(a') + CF(b') - CF(a) - CF(b), em O(1) depois de
calcular w em O(k + d(v)). Uma varredura completa custa O(m + n k), em vez de
O(n k (n + m)) com o recálculo completo da MQ.
"""
from smc import TOL, canonical, mq, valid


def relocation_neighbors(labels):
    """Um módulo muda de grupo, inclusive para um novo grupo unitário.

    Ordem: índice do módulo, destinos por rótulo, novo por último.
    Exclui movimentos que só renomeiam a mesma partição.
    """
    k = len(set(labels))
    for v, old in enumerate(labels):
        for c in range(k + 1):
            if c == old:
                continue
            candidate = labels.copy()
            candidate[v] = c
            candidate = canonical(candidate)
            if candidate != labels:
                yield candidate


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


def local_search(graph, initial, policy):
    """Encaminha a busca integral ao módulo de BL1 ou BL2."""
    if policy == "BL1":
        from bl1 import local_search as search
    elif policy == "BL2":
        from bl2 import local_search as search
    else:
        raise ValueError("Busca ou partição inicial inválida")
    return search(graph, initial)


def incremental_local_search(graph, initial, policy="BL1", adj=None):
    """Encaminha a busca incremental à estratégia escolhida."""
    if policy == "BL1":
        from bl1 import incremental_local_search as search
    elif policy == "BL2":
        from bl2 import incremental_local_search as search
    else:
        raise ValueError("Busca inválida")
    return search(graph, initial, adj)
