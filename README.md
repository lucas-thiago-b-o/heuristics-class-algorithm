# Heurísticas construtivas para SMC

Implementação para a disciplina Heurísticas Inteligentes do PPGI/UNIRIO. SMC significa **Agrupamento de Módulos de Software**. Não se reivindica ineditismo científico da estratégia.

## Como executar

Requer Python 3.12.14 ou posterior e apenas a biblioteca padrão.

```bash
git clone https://github.com/lucas-thiago-b-o/heuristics-class-algorithm.git
cd heuristics-class-algorithm
```

O repositório é privado e requer autenticação com acesso autorizado.

### Linux

```bash
python3 -m unittest -v
python3 executar.py --nome "segunda entrega"
python3 analisar.py
```

### Windows

No PowerShell, use o lançador Windows:

```powershell
py -m unittest -v
py executar.py -w --nome "segunda entrega"
py analisar.py
```

Se o seu interpretador se chama `python3`, o mesmo comando é:

```powershell
python3 executar.py -w --nome "segunda entrega"
```

`-w` vem **depois de `executar.py`**, pois é uma opção do projeto, não do
interpretador Python. No Windows, ela chama `executar.ps1`, que usa o mesmo
Python e encaminha os argumentos sem voltar a passar `-w`. Também é possível
executar o Python diretamente sem `-w`; o sistema é detectado automaticamente.

### Quantidade e localização das instâncias

`--instancias` aceita uma quantidade, um diretório, ambos ou nenhum valor:

| Opção | Seleção |
|---|---|
| `--instancias 2` | As duas primeiras instâncias de `instances/`, na raiz do repositório. |
| `--instancias 2 "D:\Meus grafos"` | As duas primeiras instâncias no diretório informado. |
| `--instancias "D:\Meus grafos"` | Todas as instâncias no diretório informado. |
| `--instancias` | Todas as instâncias de `instances/`, na raiz do repositório. |

Sem caminho informado, usa-se sempre a pasta `instances/` do repositório,
com ou sem quantidade e também quando a opção inteira é omitida.
Para escolher outro local, informe o caminho explicitamente. Não há troca
automática de diretório quando a pasta escolhida está vazia.
Por compatibilidade, `--instancias 2 ""` equivale a `--instancias 2`, e
`--instancias ""` equivale a `--instancias`.

As primeiras instâncias são escolhidas em ordem alfabética de nome, sem
distinção entre maiúsculas e minúsculas. Quando há quantidade e caminho,
a quantidade vem primeiro. Use aspas para caminhos com espaços. Um caminho
relativo é resolvido a partir da pasta atual do terminal; para uma pasta
com nome apenas numérico, use um prefixo como `./2`.

Se a quantidade solicitada superar a disponível, são usadas todas as
instâncias encontradas. A seleção efetiva aparece no terminal e fica
registrada em `ambiente.json`, incluindo diretório, quantidade solicitada,
disponível e selecionada. Quantidades zero ou negativas são recusadas.

A seleção considera arquivos sem extensão ou com extensão `.txt`, `.mdg`,
`.edges`, `.edgelist` ou `.dat`, no formato MDG aceito pelo leitor. Arquivos
ocultos, documentação conhecida, manifestos e scripts são desconsiderados.
Subpastas não são percorridas. Uma extensão aceita não substitui a validação
do conteúdo do arquivo.

Sem informar a opção `--instancias`, mantém-se a pasta padrão `instances/`,
onde estão os 11 benchmarks distribuídos com o projeto. Portanto, para
executar os dois primeiros benchmarks incluídos, use:

```powershell
py executar.py -w --instancias 2 --nome "dois benchmarks"
```

### Pasta de cada execução

Cada execução cria uma subpasta nova dentro de `results/`, na raiz do projeto:

- Linux: `results/lnx_202611111902/`;
- Windows: `results/win_202611111902/`.

A data e a hora são locais da máquina, no formato `AAAAMMDDHHMM`. Com
`--nome "segunda entrega"`, o exemplo fica
`results/win_202611111902_segunda-entrega/`. Espaços e caracteres inadequados
para caminhos são normalizados; o texto original do nome fica em `ambiente.json`.

Se duas execuções tiverem o mesmo sistema, minuto e nome, são criadas pastas
com sufixos `_02`, `_03`, etc. Pastas existentes nunca são reutilizadas.

`--saida` escolhe **outro diretório base**. Por exemplo:

```powershell
py executar.py -w --saida "D:\Experimentos SMC" --nome "teste HC3"
```

O resultado fica em uma nova subpasta, como
`D:\Experimentos SMC\win_202611111902_teste-HC3\`.
No Linux, use um caminho como `--saida /home/usuario/experimentos-smc`.
O caminho completo da nova pasta é informado ao iniciar e terminar a execução.

### Analisar uma execução

`analisar.py` sem opções procura a execução concluída mais recente em
`results/`. Ele grava a análise nessa mesma pasta, junto das medições.
Para escolher uma execução específica, informe sua pasta:

```bash
python3 analisar.py --resultados results/lnx_202611111902_segunda-entrega
```

Também se pode passar um diretório base em `--resultados`; nesse caso é
selecionada sua execução concluída mais recente. Isso permite analisar uma
pasta personalizada indicada anteriormente em `--saida`.

A análise utiliza as instâncias e a quantidade de repetições registradas
nos metadados; funciona também com seleções menores e instâncias próprias.
Ela requer ambas as buscas locais. Gaps e coincidências com referências
da literatura são calculados somente quando nome e hash identificam um
dos benchmarks documentados. Para outros arquivos, esses campos ficam
vazios nos CSVs e aparecem como `n/d` no terminal; MQ, ganhos e tempos
continuam sendo apresentados.


### Busca local automática

`executar.py` aplica **BL1 e BL2 por padrão** a cada solução completa produzida
por HC1, HC2 ou HC3. As duas buscas recebem cópias independentes da mesma
solução inicial; uma busca não recebe o resultado da outra.

Para executar somente os construtivos, utilize `--sem-buscas-locais`.

### Semente automática

Cada rodada sorteia uma semente inicial de 32 bits usando
a fonte de aleatoriedade do sistema operacional. O valor aparece no terminal
e fica em `ambiente.json`, no campo `first_seed`; `seed_source` registra
`automatic`. As repetições usam essa semente e os inteiros
consecutivos. A semente não é sorteada novamente para cada método.

Não há opção de semente no comando de execução. Seu registro permite
identificar os sorteios utilizados e conferir os dados posteriormente.
Novas rodadas podem produzir outras partições e valores de MQ nos métodos
estocásticos; HC2 mantém suas decisões determinísticas.


## Métodos

- **HC1**: ordem aleatória dos módulos e inserção aleatória em um grupo
  existente ou novo. Não amostra uniformemente o conjunto de partições.
- **HC2**: ordem por grau total crescente, com desempate por nome; insere cada
  módulo no destino com maior MQ no subgrafo dos módulos já inseridos.
- **HC3**: embaralha uniformemente a lista completa de módulos e segue essa
  ordem. Para cada módulo, escolhe o destino com maior MQ parcial, com os
  mesmos desempates de HC2. Não possui parâmetro de lista restrita.
- **BL1**: primeira melhoria por realocação de um módulo.
- **BL2**: melhor melhoria na mesma vizinhança de realocação.

HC2 e HC3 preferem um grupo novo em caso de empate de MQ; depois, o menor
rótulo existente. Os módulos já inseridos não mudam de grupo durante a
construção. A MQ parcial ignora arcos com extremidades ainda não inseridas;
somente a MQ final é comparada nas tabelas. Uma decisão gulosa parcial pode
ser ruim para a partição completa. São heurísticas sem garantia de ótimo.

As buscas locais recebem cópias independentes da MESMA solução inicial.
Movimentos podem criar um grupo unitário ou esvaziar o grupo de origem, que
é removido pela normalização dos rótulos. Aceitam melhoria estrita acima de
1e-12 e param quando nenhum vizinho melhora. Não incluem destruição/reparo,
adaptação, reinícios ou uma meta-heurística completa.

## Protocolo experimental

São 11 instâncias × 3 construções × 30 repetições = **990 construções**.
Com as duas buscas locais padrão, são mais **1.980 buscas**, totalizando
**2.970 medições**.

HC2 é determinística: suas 30 repetições medem variação do tempo, e não
qualidade independente. Há um aquecimento excluído por método e instância,
incluindo as buscas. A ordem das construções é rotacionada e a de BL1 e BL2,
alternada. O tempo de construção inclui ordenação ou embaralhamento,
inserção, normalização e avaliação final; exclui leitura dos arquivos,
inicialização do gerador, validação e gravação. O gerador é `random.Random`
do Python. A execução publicada no relatório usou explicitamente as sementes
1000 a 1029; novas rodadas sempre sorteiam a semente inicial.

As contagens são chamadas de MQ, não instruções de máquina. Tempos variam
conforme máquina e carga; para conferir reprodução, priorize partições e MQ
na mesma versão do Python. As 30 tentativas são uma escolha operacional,
sem cálculo de poder. As mesmas sementes entre métodos não garantem
números aleatórios comuns. Não há teste de hipótese nem p-valor calculado.

## Experimentos arquivados da segunda entrega (11/11/2026)

A matriz completa foi executada em 11/11/2026: **990 construções e 1.980
buscas locais, totalizando 2.970 medições**. Para cada solução construída,
BL1 e BL2 recebem cópias independentes do mesmo ponto de partida.

`resultados-segunda-entrega/` contém os resultados usados no relatório:

- `execucoes.csv` e `resumo.csv`: medições individuais e sínteses por método;
- `comparacoes.csv` e `resumo-buscas.csv`: MQ inicial e final, ganhos, tempos
  da construção e da busca, tempos totais e gaps das seis combinações;
- `particoes.json`: partições e histórico de MQ por movimento aceito;
- `ambiente.json`: ambiente real da execução, parâmetros e hashes;
- `testes.txt` e `verificacao.txt`: registros dos testes e das verificações;
- `indicadores.json`: contagens descritivas das comparações.

As implementações avaliadas estão em `smc.py`, o protocolo em `executar.py`
e os seis testes de SMC em `test_smc.py`. A organização de saídas e o lançador
Windows são verificados em `test_resultados.py`. A origem das instâncias está documentada
em `proveniencia.json`. A seleção das entradas e a análise de conjuntos
variáveis são verificadas em `test_instancias.py`. A pasta de resultados
inclui seu próprio `SHA256SUMS`.

Para executar uma nova rodada com a mesma quantidade de repetições e métodos,
sem sobrescrever os resultados arquivados:

```bash
python3 -m unittest -v
python3 executar.py --repeticoes 30 --nome "nova rodada"
python3 analisar.py
```

Esse comando usa novas sementes e não reproduz necessariamente as partições
publicadas. Para reprodução dos sorteios do relatório, a versão utilizada
permanece disponível no commit `5ba762e28ab8a92c4f8f6366dfe72a7c10512885`, com
o protocolo e os parâmetros documentados naquela versão. Para analisar os
dados publicados sem executar novos sorteios, use
`python3 analisar.py --resultados resultados-segunda-entrega`.

Os tempos das linhas `HCx+BLy` em `execucoes.csv` medem apenas a busca
local. `analisar.py` soma o tempo da construção correspondente em cada
repetição e calcula a mediana dos totais. Os gaps usam os valores da coluna
CG da Tabela A.1 de Monçores, Alvim e Barros (2018), com tolerância de
5,1e-6 para a referência arredondada. O histórico `trace` registra MQ por
movimento aceito, não por candidato nem por segundo.

O ambiente da execução está registrado em `ambiente.json`; tempos
dependem da máquina e da carga. A análise é descritiva e não calcula
p-valores nem representa as repetições determinísticas como partidas
distintas.

Uma execução individual:

```bash
python3 smc.py instances/jodamoney --method HC3 --seed 1000 --local BL1
```

## Pseudocódigo das buscas locais

BL1 e BL2 usam a mesma vizinhança N(s): mover um módulo para outro grupo
ou para um grupo novo; eliminar grupos vazios e normalizar rótulos.

```text
BL1(s):
    enquanto houver um vizinho com MQ maior que MQ(s) + 1e-12:
        percorrer N(s) por módulo e destino em ordem fixa
        aceitar o primeiro vizinho que melhora e reiniciar a varredura
    devolver s

BL2(s):
    repetir:
        percorrer toda N(s) e selecionar o vizinho de maior MQ
        se não houver ganho maior que 1e-12: devolver s
        aceitar esse vizinho (primeiro da ordem em caso de empate)
```

## Dados e procedência

Os 11 grafos foram obtidos do repositório de Monçores. `proveniencia.json`
registra endereço, revisão, caminho e hashes dos arquivos de origem (CRLF),
além dos hashes da distribuição atual (LF). A conversão de finais de linha
preserva os módulos e os arcos. `ambiente.json` registra os hashes dos
arquivos efetivamente executados. O compartilhamento do benchmark não
implica uso do algoritmo do autor. Não redistribuímos seu código.

O leitor aceita MDG **dirigido e sem pesos**: `origem destino`, ou
`origem destino 1`. `node NOME` declara um módulo isolado; esse marcador é
reservado. Arcos duplicados são deduplicados, laços removidos, arcos
recíprocos preservados. Pesos diferentes de 1 são recusados. A instância `regexp` não integra o conjunto por conter pesos não unitários.
Os 11 arquivos escolhidos não sofreram remoção de laços nem duplicatas.

A amostra é pequena e heterogênea, com 13 a 37 módulos, e não representa
apenas sistemas Java. No projeto de mestrado, será necessário construir
um conjunto Java apropriado, incluindo a lista de classes sem dependências,
versões dos sistemas e regras de extração do MDG. Não há co-change neste
experimento estrutural.

## Referências e delimitação da contribuição

- Alvim, aulas HITA 02 (construção gulosa), HITA 03 (aleatorização), e
  HPC 04, pp. 40–44 (primeira e melhor melhoria).
- Mitchell e Mancoridis (2006), Bunch: modelagem por partições, MQ e
  realocação de módulos. DOI: https://doi.org/10.1109/TSE.2006.31
- Teymourian, Izadkhah e Isazadeh (2022), FCA: motivação para observar a
  ordem dos vértices e evitar começar pelos mais conectados. Usar apenas
  grau crescente é uma simplificação definida aqui, não implementa FCA.
  DOI: https://doi.org/10.1109/TSE.2020.3022212
- Yuste, Pardo e Duarte (2024): referência para estudar vizinhanças em SMC;
  seu objetivo FCB difere de MQ. Não implementamos GVNS.
  DOI: https://doi.org/10.1016/j.cor.2024.106584
- Monçores, Alvim e Barros (2018): trabalho relacionado e origem dos dados.
  DOI: https://doi.org/10.1016/j.cor.2017.10.004

Este pacote não implementa CAMQ, LNS_SMC ou a meta-heurística de qualquer
desses artigos. MQ, vetores de grupos, inserção e melhoria local são ideias
conhecidas. A contribuição desta etapa é a especificação, implementação e
avaliação de uma combinação simples para a disciplina.

## Verificação

Os seis testes de SMC verificam: MQ com valor conhecido; leitura e pré-processamento;
MQ parcial; comparação com frações exatas em todas as partições de 24 grafos
pequenos; viabilidade; monotonicidade e ótimo local; reprodução por semente;
determinismo de HC2; processamento da ordem completa embaralhada em HC3.
Enumeração exata é usada somente nos testes de até seis módulos.

Dez testes adicionais verificam busca local ativada por padrão e desativação
explícita, nomes por sistema, diretório personalizado,
normalização de nomes, colisões sem sobrescrita, seleção da execução concluída
mais recente, sorteio e registro da semente por rodada, rejeição das opções
removidas, metadados e
encaminhamento do lançador Windows. A chamada ao
PowerShell é simulada nos testes Python; o lançador nativo requer Windows.

Oito testes em `test_instancias.py` verificam as formas de seleção,
ordenação, filtros, limites e erros de entrada, seleção efetivamente medida,
análise de subconjuntos com outras quantidades de repetições e identificação
segura das referências pelo nome e hash. Incluem caminho vazio e uso consistente
de `instances/` quando o caminho é omitido. São 24 testes no total.

Para conferir a integridade dos resultados desta entrega:

```bash
cd resultados-segunda-entrega
sha256sum -c SHA256SUMS
```


## Registros históricos

`resultados-referencia/` preserva o piloto de 28/09/2026.
`resultados-historicos/hc3-rcl3-20261111/` preserva as medições da segunda
entrega anteriores à adoção da permutação completa. Nesses dois conjuntos,
HC3 usava uma ordem aleatória restrita aos três módulos de menor grau
pendentes. Eles não são os dados da versão atual do relatório. O código
compatível está no commit `e275f4d10ab71ae2b0eb3f9f2538edcc7f37f349`.

`resultados-segunda-entrega/` contém a execução atual, identificada nos
metadados como `lnx_202611111939_hc3-ordem-livre`, realizada com HC3 por
permutação completa. Seu `SHA256SUMS` verifica os dados publicados. O
`SHA256SUMS` da raiz cobre os scripts, testes, documentação e instâncias
atuais; não inclui os resultados históricos. Para conferir essas somas,
use um checkout com conversão automática de finais de linha desativada.

## Relatório com semente automática — 13/11/2026

`resultados-semente-automatica-20261113/` contém as medições usadas no relatório
da rodada com semente automática: 11 instâncias, 30 repetições por construtivo,
990 construções e 1.980 buscas locais, totalizando 2.970 medições.

A semente inicial foi sorteada pelo sistema: **3274583617**. As repetições
usaram valores consecutivos até **3274583646**, conforme os CSVs e os metadados.
A execução utilizou o código do commit `0273e91894dea36db9ff4d1a344ac1d857f3bc4c`
e o ambiente Linux real registrado em `ambiente.json`.

Os 24 testes passaram. A análise validou as 1.980 comparações pareadas e os
históricos de melhoria. Uma conferência independente recalculou a MQ das
2.970 partições com frações exatas. Os detalhes estão em `auditoria.json`.

Para analisar os dados publicados:

```bash
python3 analisar.py --resultados resultados-semente-automatica-20261113
```

No Windows, use `py analisar.py` com o mesmo argumento. Uma nova execução de
`executar.py` sempre sorteia outra semente; o comando não aceita uma semente
informada pelo usuário. Os tempos e os resultados estocásticos de uma nova
rodada podem ser diferentes dos publicados.
