"""Representação, leitura e MQ para SMC estrutural.

Módulo importado por executar.py e pelos testes, sem interface de terminal.
Para executar experimentos, use executar.py; para analisar, use analisar.py.
Requer apenas a biblioteca padrão do Python.
"""
from dataclasses import dataclass
from pathlib import Path

TOL = 1e-12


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
    """MDG dirigido sem pesos. 'node NOME' declara vértice isolado.

    Linhas 'origem destino [1]' declaram arcos. Recusa pesos diferentes de
    1; elimina autolaços e arcos duplicados. Preserva arcos recíprocos.
    """
    nodes, arcs = set(), []
    for line_number, raw in enumerate(Path(path).read_text().splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(("#", "//")):
            continue
        p = line.split()
        if len(p) == 2 and p[0] == "node":
            nodes.add(p[1])
            continue
        if len(p) not in (2, 3):
            raise ValueError(f"{path}:{line_number}: formato inválido")
        if len(p) == 3 and float(p[2]) != 1.0:
            raise ValueError(f"{path}:{line_number}: somente peso 1 é aceito")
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

