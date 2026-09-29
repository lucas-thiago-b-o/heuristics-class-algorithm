"""Construções por inserção e buscas locais para SMC estrutural.

Implementação elaborada para este trabalho em 28/09/2026. Não implementa
CAMQ, LNS_SMC ou FCA. Ver LEIA-ME.md para fundamentos e limitações.
Requer apenas a biblioteca padrão do Python 3.10 ou posterior.
"""
from dataclasses import dataclass
from pathlib import Path
import random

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


def construct(graph, method, rng, rcl_size=3):
    """HC1 aleatória; HC2 gulosa; HC3 gulosa com ordem aleatorizada.

    HC2: próximo vértice por grau total crescente e nome lexicográfico.
    HC3: sorteia o próximo vértice entre os r menores graus restantes.
    Nas duas: melhor destino (grupo existente ou novo) por MQ parcial.
    Empate de destino: prefere grupo novo, depois menor rótulo existente.
    HC1: permutação aleatória; destino uniforme entre existentes e novo.
    As três executam exatamente n inserções, sem fusão nem realocação.
    """
    if method not in ("HC1", "HC2", "HC3"):
        raise ValueError("Método desconhecido")
    if rcl_size < 1:
        raise ValueError("rcl_size deve ser positivo")
    degree = graph.degrees()
    remaining = sorted(range(graph.n), key=lambda v: (degree[v], graph.names[v]))
    if method == "HC1":
        rng.shuffle(remaining)
    labels = [-1] * graph.n
    k, evaluations = 0, 0
    for _ in range(graph.n):
        pos = rng.randrange(min(rcl_size, len(remaining))) if method == "HC3" else 0
        v = remaining.pop(pos)
        if method == "HC1":
            chosen = rng.randrange(k + 1)
        else:
            # Novo primeiro para fixar o desempate sem usar sorteio oculto.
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


def local_search(graph, initial, policy):
    """BL1 primeira melhoria; BL2 melhor melhoria na MESMA vizinhança.

    As buscas partem de cópias da solução inicial. Terminam quando uma
    varredura completa não encontra melhoria maior que TOL. Sem pioras,
    perturbação, reinício ou mecanismo adaptativo.
    """
    if policy not in ("BL1", "BL2") or not valid(graph, initial):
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
                if policy == "BL1":
                    break
        if best_labels is None:
            return labels, quality, evaluations, trace
        labels, quality = best_labels, best_quality
        trace.append(quality)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("instance", type=Path)
    p.add_argument("--method", choices=["HC1", "HC2", "HC3"], default="HC3")
    p.add_argument("--seed", type=int, default=1000)
    p.add_argument("--rcl", type=int, default=3)
    p.add_argument("--local", choices=["BL1", "BL2"])
    args = p.parse_args()
    graph = read_graph(args.instance)
    labels, value, count = construct(graph, args.method, random.Random(args.seed), args.rcl)
    if args.local:
        labels, value, count, trace = local_search(graph, labels, args.local)
    import json
    print(json.dumps({"mq": value, "labels": labels, "names": graph.names,
                      "k": len(set(labels)), "evaluations": count}, ensure_ascii=False, indent=2))
