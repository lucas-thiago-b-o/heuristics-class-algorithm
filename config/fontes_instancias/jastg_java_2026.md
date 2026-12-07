# JASTG Structural Graph Benchmark (dados convertidos)

**Origem:** https://github.com/MarcosCordeiro/jastg-benchmark · [DOI](https://doi.org/10.5281/zenodo.18744313) · versão 1.0.1.
**Autores:** Marcos Cordeiro de Brito Jr.; Leandro Augusto da Silva.
**Licenca do conjunto original:** [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).
**Metodologia de extracao:** AST de projetos Java, nos no nivel de classes/interfaces; grafo original dirigido e **ponderado**, com metadados e classes internas. Veja o [artigo do dataset](https://pmc.ncbi.nlm.nih.gov/articles/PMC13653989/).

## Conversao

- Cada no: `@node nome_original`, incluindo classes sem arestas. Classes internas permanecem como nos independentes, pois o GraphML nao indica diretamente o nivel de visibilidade exigido para remove-las com seguranca.
- Cada dependencia: `origem destino`, preservando orientacao; **peso foi ignorado**, arestas duplicadas colapsadas, lacos eliminados.
- Cada arquivo inclui cabecalho com link para seu GraphML de origem.
- Cuidado: grafo Java baseado em AST e snapshot de commit diferente do conjunto historico de Moncores; **nao comparar MQ absoluto** antes de alinhar extracao, granularidade e convencoes.
- Os grandes arquivos do dataset oficial exigem memoria e tempo substanciais; a presenca no dataset nao implica viabilidade imediata de execucao do nosso ALNS.

## Arquivos importados (14)

| Projeto | Nos | Arestas |
| --- | ---: | ---: |
| jpetstore-6 | 43 | 98 |
| okhttp | 74 | 29 |
| javalin | 74 | 69 |
| retrofit | 510 | 1.363 |
| commons-io | 662 | 1.417 |
| gson | 683 | 1.545 |
| commons-lang | 960 | 1.588 |
| commons-collections | 924 | 2.532 |
| dropwizard | 1.143 | 2.152 |
| mockito | 1.791 | 3.383 |
| commons-math | 1.279 | 5.127 |
| ant | 1.770 | 5.610 |
| pdfbox | 1.418 | 6.930 |
| junit5 | 2.347 | 3.665 |

## Ainda nao importados

O dataset original possui outros sete grafos: tika, maven, pmd, eclipse-collections, kafka, flink, camel. Eles nao foram incluidos agora devido ao limite de leitura do conector, **nao** porque as instancias sejam inexistentes. Para importar o corpus completo, execute o script `experiments/import_jastg.py` em um ambiente com acesso a internet e reavalie as regras de granularidade.
