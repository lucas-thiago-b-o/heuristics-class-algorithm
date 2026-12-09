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
- Dados e registros: `results/resultados-segunda-entrega/`. Os dados anteriores foram
  preservados em `results/resultados-historicos/hc3-rcl3-20261111/`.
- Tempos foram medidos no ambiente Linux descrito em `ambiente.json`.
  O encaminhamento ao PowerShell foi verificado por simulação; o lançador
  nativo Windows não foi executado neste ambiente.

## Opções de execução e semente automática — 11/11/2026

- 16 testes passaram após a remoção da opção redundante de ativação da busca.
- BL1 e BL2 permanecem ativadas por padrão; `--sem-buscas-locais` permite
  executar apenas os construtivos.
- Sem `--semente`, a semente inicial é sorteada e registrada em `ambiente.json`.
- O teste de reprodução reutiliza essa semente explicitamente e confirma
  igualdade de partições, MQ, avaliações e movimentos, desconsiderando tempos.
- As medições publicadas no relatório permanecem associadas à semente
  explícita 1000 e ao código identificado nos respectivos metadados.

## Execução com semente exclusivamente automática — 11/11/2026

- Removida a opção de semente do comando de execução.
- A semente inicial é sempre sorteada e registrada no terminal e nos metadados;
  as repetições usam valores consecutivos a partir dela.
- Os testes verificam uma seleção por rodada, o registro e uso dessas sementes,
  a rejeição das opções removidas e a busca local ativada por padrão.
- Os dados publicados e o código utilizado no relatório foram preservados;
  novas rodadas usam novos sorteios, conforme as instruções do README.

## Seleção de instâncias e análise de subconjuntos — 11/11/2026

- 22 testes passaram, incluindo seis testes de seleção e análise.
- A opção de instâncias aceita quantidade, diretório, ambos ou nenhum valor.
  Sem caminho nessa opção, usa a raiz; sem a opção, mantém `instances/`.
- Verificadas as quatro formas na execução, com caminhos contendo espaços,
  ordenação alfabética, quantidades excedentes e inválidas e diretórios ausentes.
- A análise utiliza as dimensões registradas nos metadados. Foi verificada uma
  rodada com duas instâncias próprias e três repetições: 54 medições e 36 pares.
- Referências publicadas exigem coincidência de nome e hash; uma instância
  própria chamada `compiler` não recebe a referência do benchmark homônimo.
- O encaminhamento ao PowerShell preserva quantidade e caminho das instâncias;
  o lançador foi testado por simulação, sem execução nativa no Windows.

## Caminho de instâncias vazio — 11/11/2026

- Os 24 testes passaram.
- A seleção aceita caminho vazio com ou sem quantidade.
- Caminho vazio e caminho omitido são equivalentes: procuram na raiz e,
  na ausência de arquivos de entrada, usam a pasta `instances/`.
- Um diretório explícito continua restrito àquele local, sem busca alternativa.
- Foi executada uma rodada com caminho vazio, dois benchmarks e duas
  repetições: 36 medições, com registro da seleção nos metadados.

## Diretório definido pela forma da opção — 11/11/2026

- Os 24 testes passaram após a correção dessas regras.
- Quantidade sem caminho seleciona a pasta `instances/` da raiz do projeto.
- A opção sem valores seleciona diretamente a raiz do repositório.
- Um caminho informado seleciona aquele diretório, com ou sem quantidade.
- A seleção não troca de diretório quando não há arquivos no local escolhido.
- Os testes utilizam arquivos diferentes na raiz e na pasta `instances/`,
  verificando as quatro formas e o diretório efetivamente registrado.

## Pasta padrão unificada — 11/11/2026

- Os 24 testes passaram.
- Sem caminho explícito, todas as formas de execução usam `instances/`,
  localizada na raiz do repositório. A quantidade limita apenas os arquivos.
- Caminhos informados selecionam aquele diretório, com ou sem quantidade.
- Testes usam arquivos distintos na raiz e na pasta de entradas, comprovando
  que a seleção padrão permanece em `instances/`, mesmo havendo entradas na raiz.

## Módulo de funções sem comando individual — 14/11/2026

- Os 24 testes passaram. A comparação estrutural confirmou que todas as
  funções e classes de SMC permanecem idênticas às da versão anterior.
- Removida a interface de terminal de `smc.py`, incluindo as opções individuais
  de método, busca local e semente. Suas funções continuam importadas por `executar.py`.
- A execução de uma ou várias instâncias usa o comando principal; a análise
  dos dados continua em `analisar.py`.
- Os testes de seleção e execução incluem o caso de uma instância, com
  os três construtivos e as duas buscas locais padrão.

## Resultados publicados em results/ — 14/11/2026

- As quatro pastas de resultados publicados foram movidas para `results/`,
  preservando integralmente os dados, metadados, registros e manifestos.
- A seleção automática da análise ignora os conjuntos `resultados-*`, para
  continuar escolhendo a rodada local mais recente. A seleção explícita em
  `--resultados` aceita o caminho completo de qualquer rodada publicada.
- Os 25 testes passaram, incluindo a verificação de que a data de um arquivo
  publicado não interfere na escolha automática de uma rodada local.
- As heurísticas, buscas locais, sementes e medições arquivadas não foram alteradas.

## Organização modular e execução unificada — 06/12/2026

- HC1, HC2 e HC3 foram separados em módulos próprios; BL1 e BL2, com a
  avaliação incremental, foram reunidas em `busca_local.py`.
- `executar.py` coordena os construtivos, as duas buscas e o ILS por padrão,
  com um único sorteio de semente e uma pasta compartilhada por rodada.
- As verificações cobrem a execução completa, a desativação apenas do ILS
  e a execução somente dos construtivos.
- Os 36 testes passaram. A comparação com a versão anterior conferiu
  99 casos nas 11 instâncias, preservando partições, MQ, avaliações,
  históricos e estatísticas. Os tempos não foram comparados nessa checagem.

## Inserção compartilhada no executor — 06/12/2026

- A seleção dos HCs e a função de inserção compartilhada estão em
  `executar.py`. Os três módulos recebem essa função como argumento,
  sem importar o executor ou duplicar a lógica de inserção.
- O multistart também recebe a função de construção do executor.
- Removidos `construcao.py` e o arquivo redundante `LEIA-ME.md`.
- Os 36 testes passaram. Os mesmos 99 casos de comparação nas 11 instâncias
  preservaram partições, MQ, avaliações, históricos e estatísticas.

## Buscas locais separadas e testes em pasta própria — 06/12/2026

- BL1 e BL2 possuem módulos próprios, incluindo suas versões integral e
  incremental. A vizinhança e o estado de MQ permanecem compartilhados.
- Todos os testes estão em `tests/`. Há arquivos específicos para HC1,
  HC2, HC3, BL1 e BL2, com verificações das regras de cada estratégia.
- Os 45 testes passaram. Foram preservados os resultados determinísticos
  dos 99 casos de comparação nas 11 instâncias.

## Apenas dois módulos de busca local — 06/12/2026

- As buscas permanecem em `bl1.py` e `bl2.py`. As funções compartilhadas de
  vizinhança e MQ estão em `smc.py`; removido `busca_local.py`.
- O teste da interface unificada foi renomeado para `tests/test_executar.py`.
- Os 45 testes passaram, mantendo os resultados dos 99 casos de comparação
  nas 11 instâncias.

## Algoritmos em pacote Python — 06/12/2026

- Os módulos SMC, HC1, HC2, HC3, BL1, BL2 e ILS estão no pacote
  `heuristics_class_algorithm/`, com imports relativos entre os algoritmos.
- Os comandos e os testes permanecem na raiz e em `tests/`, respectivamente.
- Os hashes dos fontes registram os caminhos relativos completos, incluindo
  o pacote e seu `__init__.py`.
- Os 45 testes passaram. Os 99 casos de comparação nas 11 instâncias
  mantiveram os resultados determinísticos da organização anterior.

## Execução separada da análise e coleção completa — 06/12/2026

- Renomeado o comando para `analisar_resultados.py`; a organização das
  pastas foi incorporada a `executar.py` e `resultados.py` foi removido.
- O executor grava medições e estatísticas internas, sem ler referências
  externas. O analisador calcula gaps e acertos de BL1/BL2 e ILS/multistart,
  preservando os arquivos brutos e aceitando rodadas anteriores sem ILS.
- `proveniencia.json` e o manifesto atual estão em `config/`; os caminhos
  de `config/SHA256SUMS` são relativos à raiz do repositório.
- Importados os 124 grafos de `instances/_all/` do ZIP fornecido: os 11
  grafos anteriores são equivalentes e foram preservados em LF; foram
  adicionados 113 arquivos, com os bytes originais do ZIP.
- A leitura integral identificou 78 arquivos compatíveis e 46 com pesos
  não unitários. Os ponderados são preservados e registrados como não
  executados, com aviso; os pesos não são descartados nem convertidos.
- A revisão do ZIP não está identificada. O inventário registra o hash do
  arquivo recebido; não atribui a revisão da seleção anterior ao novo conjunto.
- Os 51 testes passaram, incluindo integridade dos 124 arquivos, seleção
  dos nomes com versão, execução sem o analisador ou a configuração, análise
  de ILS, referências por nome e hash e exclusão explícita dos ponderados.
- Os 99 casos de comparação nas 11 instâncias anteriores preservaram
  partições, MQ, avaliações, históricos e estatísticas; tempos não comparados.
- Não foi executada uma nova matriz científica completa da coleção ampliada.
  Os resultados históricos e os módulos HC1/HC2/HC3/BL1/BL2/ILS foram preservados.

## Execução direta em Python — 06/12/2026

- Removido `executar.ps1` e o encaminhamento do executor ao PowerShell.
- Windows usa `py executar.py`; Linux usa `python3 executar.py`.
- Removidas as opções `-w` e `--windows`, os testes do lançador e sua entrada
  na lista de fontes. A detecção do sistema e os prefixos das saídas permanecem.
- Os 49 testes passaram, incluindo a execução completa em um grafo pequeno
  e a rejeição das opções removidas. A execução nativa Windows não foi realizada.

## Revisão: pacote algoritmos e união das coleções compatíveis

- Renomeado o pacote `heuristics_class_algorithm/` para `algoritmos/`,
  incluindo imports, testes, documentação e hashes do código nas execuções.
- Excluído `executar.ps1` e retirado o encaminhamento por `-w`/`--windows`.
  A execução usa diretamente o interpretador Python nos dois sistemas.
- Removidos os 46 arquivos originais com pesos não unitários. Os 78
  compatíveis preservam seus bytes; o inventário anterior do ZIP fica
  documentado em `archive_selection`, sem distribuir os ponderados.
- Examinadas as pontas das 73 branches remotas de `alns-smc`, fixando
  cada commit consultado. Todos os 300 blobs MDG distintos foram lidos e
  tiveram o hash Git conferido. Sem truncamento de árvores ou de arquivos.
- Classificação: 51 novos, 79 duplicatas de grafo, 124 conversões antigas
  não importadas e 46 originais ponderados incompatíveis. Total: 129 grafos.
- Não foram reintroduzidas as conversões sem pesos das 46 instâncias
  removidas. Nenhum byte das 51 entradas importadas foi alterado.
- O leitor aceita `@node` como declaração de vértice, preservando os
  isolados sem criar um vértice artificial chamado `@node`.
- Proveniência por arquivo, caminhos, branches, commits, hashes e motivos
  de exclusão em `config/proveniencia.json`, com auditoria completa no
  campo `source_audit` e fontes, referências e regras de conversão no
  campo `collection_sources`.
- Verificação desta revisão: 50 testes aprovados; 129 arquivos lidos sem
  pesos não unitários nem grafos duplicados; hashes Git das 51 importações
  idênticos aos blobs de origem.
- Regressão de 99 casos nas 11 instâncias do piloto: partições, MQ,
  avaliações, movimentos e históricos idênticos ao código anterior.
- Execução e análise completas em cinco instâncias (original, legado,
  JASTG e ODEM, incluindo isolados): duas repetições e dois ciclos de ILS;
  90 medições dos construtivos/buscas e 30 de ILS/multistart. Essas medições
  são verificações funcionais, não novos resultados científicos.
- Nenhuma campanha completa nas 129 instâncias foi realizada.

## Organização das instâncias por tamanho

- Renomeada a pasta atual para `instancias/`, com quatro subpastas pelo
  número de módulos lidos, incluindo isolados declarados: `pequenas/`
  (1–50, 32 arquivos), `médias/` (51–200, 44), `grandes/` (201–1.000, 43)
  e `muito grandes/` (mais de 1.000, 10). São faixas organizacionais do projeto.
- Os 129 arquivos preservam os mesmos bytes e hashes. Os caminhos e as
  classes atuais estão na proveniência; as fontes e os caminhos históricos
  do ZIP e do outro repositório foram preservados.
- O executor e o estudo de parâmetros usam seleção recursiva, com ordenação
  global por nome antes do limite. É possível escolher somente uma subpasta.
  Nomes repetidos entre subpastas são recusados para evitar confusão nos dados.
- Os metadados das novas rodadas registram o caminho relativo de cada arquivo
  ao diretório selecionado, inclusive das entradas excluídas.
- Os 63 testes passaram no Linux. As verificações incluem integridade e faixas
  do corpus, seleção recursiva, limite global, duplicatas, subpastas ocultas,
  caminhos com acentos e espaços e o estudo de parâmetros.
- Execução e análise completas de `apache_zip` e `bison`, selecionadas de
  `instancias/pequenas/`: duas repetições e dois ciclos de ILS, com 36 medições
  de HC/BL e 12 de ILS/multistart. Trata-se de verificação funcional.
- As entradas com `instances/` nas seções anteriores e nos resultados
  arquivados descrevem a organização usada nas respectivas revisões históricas.
