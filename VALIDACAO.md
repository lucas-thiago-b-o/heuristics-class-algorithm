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

## Verificação da versão com HC3 por permutação completa — 11/11/2026

- 15 testes passaram: seis de SMC e nove de execução e organização de saídas.
- HC3 foi verificado com uma ordem embaralhada prescrita sobre a lista completa;
  HC2 é determinística e as três construções reproduzem resultados por semente.
- Matriz completa executada: 990 construções e 1.980 buscas, 2.970 medições.
- Análise verificou 1.980 pares construção–busca e históricos estritamente crescentes.
- Cada busca melhorou 857 dos 990 pontos de partida, sem piorar os demais.
- Dados e registros: `resultados-segunda-entrega/`. Os dados anteriores foram
  preservados em `resultados-historicos/hc3-rcl3-20261111/`.
- Tempos foram medidos no ambiente Linux descrito em `ambiente.json`.
  O encaminhamento ao PowerShell foi verificado por simulação; o lançador
  nativo Windows não foi executado neste ambiente.
