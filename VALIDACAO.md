# Registro de validação em 28/09/2026

- `python -m unittest -v`: cinco testes passaram.
- MQ comparada com formulação independente por conjuntos e frações exatas
  em todas as partições de 24 grafos com 1 a 6 módulos.
- Piloto de construções: 990 medições, 11 instâncias, 3 métodos e 30 sementes;
  todas as partições completas, viáveis e com MQ recalculada de forma integral.
- Integração de `--buscas-locais --repeticoes 2`: 66 construções e 132 buscas
  completadas, cada busca partindo da construção correspondente. Esta é uma
  checagem funcional, e não uma comparação científica final das buscas.
- Hashes de código e instâncias conferidos contra `ambiente.json`.
- A validação não prova ótimo global nas instâncias do piloto nem garante
  qualidade arquitetural para desenvolvedores.
