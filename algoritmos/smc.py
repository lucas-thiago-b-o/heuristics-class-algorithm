"""Representação, leitura, vizinhança e avaliação de MQ para SMC estrutural.

Módulo importado por executar.py e pelos testes, sem interface de terminal.
Para executar experimentos, use executar.py; para analisar, use analisar_resultados.py.
Requer apenas a biblioteca padrão do Python.
"""
from dataclasses import dataclass
from pathlib import Path

TOL = 1e-12


class UnsupportedWeightError(ValueError):
    """A instância contém pesos incompatíveis com o modelo não ponderado."""


@dataclass(frozen=True)
class Graph:
    names: tuple[str, ...]
    edges: tuple[tuple[int, int], ...]
    loops_removed: int = 0
    duplicates_removed: int = 0

    @property
    def n(self):
        return len(self.names)

    def degrees(self):
        d = [0] * self.n
        for u, v in self.edges:
            d[u] += 1
            d[v] += 1
        return d


def read_graph(path):
    """MDG dirigido sem pesos. 'node NOME' ou '@node NOME' declara vértice isolado.

    Linhas 'origem destino [1]' declaram arcos. Recusa pesos diferentes de
    1; elimina autolaços e arcos duplicados. Preserva arcos recíprocos.
    """
    nodes, arcs = set(), []
    for line_number, raw in enumerate(Path(path).read_text().splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(("#", "//")):
            continue
        p = line.split()
        if len(p) == 2 and p[0] in {"node", "@node"}:
            nodes.add(p[1])
            continue
        if len(p) not in (2, 3):
            raise ValueError(f"{path}:{line_number}: formato inválido")
        if len(p) == 3 and float(p[2]) != 1.0:
            raise UnsupportedWeightError(f"{path}:{line_number}: somente peso 1 é aceito")
        nodes.update(p[:2])
        arcs.append(tuple(p[:2]))
    if not nodes:
        raise ValueError("O grafo deve conter pelo menos um módulo")
    names = tuple(sorted(nodes))
    idx = {v: i for i, v in enumerate(names)}
    nonloops = [(idx[u], idx[v]) for u, v in arcs if u != v]
    edges = tuple(sorted(set(nonloops)))
    return Graph(names, edges, len(arcs) - len(nonloops), len(nonloops) - len(edges))


def canonical(labels):
    mapping = {}
    return [mapping.setdefault(c, len(mapping)) for c in labels]


def valid(graph, labels):
    return (len(labels) == graph.n and all(type(c) is int and c >= 0 for c in labels)
            and labels == canonical(labels))


def mq(graph, labels, partial=False):
    """MQ = soma_i 2*internas_i / (2*internas_i + externas_i).

    Na construção, -1 identifica um módulo ainda ausente. Se partial=True,
    considera apenas arcos cujas DUAS extremidades já foram inseridas:
    trata-se do subgrafo induzido, não do valor final no grafo completo.
    """
    if len(labels) != graph.n or any(c < -1 for c in labels):
        raise ValueError("Vetor de rótulos inválido")
    if not partial and any(c == -1 for c in labels):
        raise ValueError("A avaliação final exige uma partição completa")
    internal, external = {}, {}
    for u, v in graph.edges:
        a, b = labels[u], labels[v]
        if a == -1 or b == -1:
            continue
        if a == b:
            internal[a] = internal.get(a, 0) + 1
        else:
            external[a] = external.get(a, 0) + 1
            external[b] = external.get(b, 0) + 1
    return sum(2 * count / (2 * count + external.get(c, 0))
               for c, count in internal.items())


# Avaliação incremental: ao mover o módulo v do cluster a para o cluster b,
# só mudam mu e epsilon de a e de b. Sendo w[c] o número de arcos (nos dois
# sentidos) entre v e os módulos de c, e d(v) o grau total de v:
#
#     mu_a'  = mu_a - w[a]          eps_a' = eps_a - (d(v) - w[a]) + w[a]
#     mu_b'  = mu_b + w[b]          eps_b' = eps_b - w[b] + (d(v) - w[b])
#
# Logo, Delta MQ = CF(a') + CF(b') - CF(a) - CF(b), em O(1) depois de
# calcular w em O(k + d(v)). Uma varredura completa custa O(m + n k), em vez de
# O(n k (n + m)) com o recálculo completo da MQ.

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
