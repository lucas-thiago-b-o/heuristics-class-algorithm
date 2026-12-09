# Agrupamento de Módulos de Software (SMC)

Implementação da disciplina Heurísticas Inteligentes do PPGI/UNIRIO: três
heurísticas construtivas (HC1, HC2 e HC3) e duas buscas locais (BL1 e BL2).
Também inclui Busca Local Iterada (ILS), comparada com multistart.
O objetivo é maximizar a Qualidade de Modularização, MQ. Não se reivindica
ineditismo científico das estratégias.

O projeto utiliza somente a biblioteca padrão do Python, sem dependências
para instalar com `pip`. Os resultados arquivados foram executados com
Python 3.12.14.

## Início rápido

Baixe o projeto e entre na pasta do repositório:

```bash
git clone https://github.com/lucas-thiago-b-o/heuristics-class-algorithm.git
cd heuristics-class-algorithm
```

O repositório é privado e requer autenticação com uma conta autorizada.
Se já estiver clonado, execute `git pull` dentro da pasta para atualizar.

### Windows — PowerShell

```powershell
py executar.py --instancias 1 --repeticoes 2 --iteracoes 10 --nome "primeiro teste"
py analisar_resultados.py
```

### Linux

```bash
python3 executar.py --instancias 1 --repeticoes 2 --iteracoes 10 --nome "primeiro teste"
python3 analisar_resultados.py
```

Esses exemplos usam a primeira instância de `instancias/`, fazem duas
repetições e dez ciclos de ILS: 18 medições dos construtivos/buscas e seis
execuções de ILS/multistart. Para executar todos os benchmarks fornecidos,
omita `--instancias 1`.

`--instancias 1` seleciona a primeira em ordem alfabética, não a menor.
Para testar um grafo pequeno específico, copie, por exemplo, `instancias/pequenas/compiler`
para um diretório de teste e informe esse diretório em `--instancias`.

Se o seu interpretador no Windows se chama `python` ou `python3`, substitua
`py` por esse comando. O Python executa o projeto diretamente em ambos os sistemas.

## Experimentos completos: `executar.py`

Esse é o comando principal. Em cada instância, executa HC1, HC2 e HC3 e,
por padrão, aplica BL1 e BL2 a cópias independentes de cada solução completa.
O resultado de BL1 não é usado como entrada de BL2.
Na mesma rodada, também compara HC2+ILS, HC3+ILS e multistart de HC3.
As duas partes usam a mesma seleção de instâncias, semente inicial e pasta.
Cada instância conclui as construções, buscas locais e ILS/multistart antes
de começar a próxima. A rotação dos métodos entre repetições permanece ativa.

### Resumo exibido no terminal

O cabeçalho aparece antes dos cálculos da instância. O console mostra somente
o bloco abaixo; os valores completos, sementes, dispersões e históricos
continuam nos CSVs e JSONs. Avisos e erros continuam em stderr.

```text
compiler: 13 módulos, 32 dependências
MQ HC1: <MQ média> <tempo médio>
MQ HC1 + BL1: <MQ média> <tempo médio> <variação>
MQ HC1 + BL2: <MQ média> <tempo médio> <variação>
MQ HC2: <MQ média> <tempo médio> <variação>
MQ HC2 + BL1: <MQ média> <tempo médio> <variação>
MQ HC2 + BL2: <MQ média> <tempo médio> <variação>
MQ HC3: <MQ média> <tempo médio> <variação>
MQ HC3 + BL1: <MQ média> <tempo médio> <variação>
MQ HC3 + BL2: <MQ média> <tempo médio> <variação>
MQ HC2 + ILS: <MQ média> <tempo médio> <variação>
MQ HC3 + ILS: <MQ média> <tempo médio> <variação>
MQ MS-HC3: <MQ média> <tempo médio> <variação>

Final MQ: <melhor MQ observada> <tempo total médio por repetição>
```

- Cada linha de método usa a média aritmética das repetições, sem selecionar
  apenas a melhor tentativa. Os tempos são mostrados em `ms`, `s`, `m`, `h` ou `d`.
- A variação compara a MQ média da linha com a da linha imediatamente anterior
  da mesma instância: `100 * (MQ atual - MQ anterior) / abs(MQ anterior)`.
  O cálculo usa valores sem arredondamento, com sinal `+` ou `-` e duas casas
  decimais. A primeira linha mostra somente MQ e tempo, pois não há anterior.
  Da segunda em diante, quando a MQ anterior é zero, mostra `n/d` para evitar
  uma divisão indefinida.
  A referência é reiniciada a cada instância. `Final MQ` não mostra percentual.
  Trata-se de uma comparação entre métodos; as linhas não representam uma
  sequência de alterações na mesma solução.
- Nas combinações HC+BL, o tempo mostrado soma construção e busca de cada
  repetição antes de calcular a média. O CSV bruto mantém somente o tempo da
  busca nas linhas de BL, como antes.
- `Final MQ` é a maior MQ observada entre todos os métodos e repetições da
  instância, inclusive MS-HC3. Seu tempo é a média, por repetição, da soma dos
  tempos medidos de todos os métodos executados, sem aquecimento, leitura ou
  gravação; não é apenas o tempo do método vencedor.
- Os critérios e valores do resumo ficam em `ambiente.json`, no campo
  `console_summary`, incluindo o método e a semente da melhor partição. Os
  rótulos dessa partição permanecem nos arquivos `particoes.json` ou
  `ils-particoes.json` correspondentes.
- Não há `Initial MQ`: o MDG não fornece uma partição original. Os percentuais
  do console comparam linhas consecutivas; as comparações com referências
  publicadas continuam no analisador.
- `MS-HC3` é multistart de HC3+BL1, sem perturbação de ILS. Os métodos
  desativados por `--sem-ils` ou `--sem-buscas-locais` não aparecem no bloco.

| Parâmetro | O que faz | Padrão |
|---|---|---|
| `--instancias [quantidade] [diretório]` | Escolhe quantos arquivos e de onde serão lidos. Veja os formatos abaixo. | Todos os arquivos de `instancias/`, na raiz do projeto. |
| `--repeticoes N` | Define as repetições de cada construtivo por instância; aceita inteiro a partir de 2. | `30` |
| `--nome "texto"` | Acrescenta um nome à pasta desta rodada. | Sem nome adicional. |
| `--saida "caminho"` | Escolhe o diretório base onde a nova pasta da rodada será criada. | `results/`, na raiz do projeto. |
| `--sem-buscas-locais` | Executa somente HC1, HC2 e HC3, sem buscas locais ou ILS. | BL1, BL2 e ILS ativados. |
| `--sem-ils` | Omite ILS e multistart; mantém os construtivos e BL1/BL2. | ILS e multistart ativados. |
| `--iteracoes N` | Define os ciclos de perturbação e busca local do ILS; aceita inteiro a partir de 0. | `200` |
| `--forca N` | Define as realocações por perturbação; aceita inteiro a partir de 1. | `max(2, round(0.10 * n))` |
| `--aceitacao` | Seleciona `melhor_ou_igual` ou `melhor`, conforme descrito na seção de ILS. | `melhor_ou_igual` |
| `-h` ou `--help` | Exibe a ajuda e encerra. | — |

No Windows, execute `py executar.py`; no Linux, `python3 executar.py`.
O prefixo `win_` ou `lnx_` das pastas depende do sistema detectado.

### As quatro formas de `--instancias`

| Formato | Seleção |
|---|---|
| `--instancias 2` | As duas primeiras da pasta `instancias/` do projeto. |
| `--instancias 2 "D:\Meus grafos"` | As duas primeiras do diretório informado. |
| `--instancias "D:\Meus grafos"` | Todas as instâncias do diretório informado. |
| `--instancias` | Todas as instâncias da pasta `instancias/` do projeto. |

Sem um caminho explícito, usa-se sempre `instancias/`, tanto com a opção
sem valores quanto omitindo a opção inteira. A quantidade altera apenas
o limite de arquivos. Caminho vazio também é aceito: `--instancias 2 ""`
equivale a `--instancias 2`, e `--instancias ""` equivale a `--instancias`.

O executor procura também nas subpastas do diretório escolhido, inclusive
nos quatro grupos de tamanho de `instancias/`. Para executar apenas um grupo:

```powershell
py executar.py --instancias "instancias/pequenas"
py executar.py --instancias 2 "instancias/médias"
py executar.py --instancias "instancias/muito grandes"
```

As primeiras instâncias são escolhidas em ordem alfabética de nome, sem
distinção entre maiúsculas e minúsculas, reunindo todas as subpastas antes
de aplicar o limite. A ordem das pastas não define a ordem das execuções.
Arquivos ocultos e arquivos dentro de pastas ocultas são ignorados.
Nomes de instância repetidos entre subpastas são recusados, pois os resultados
identificam cada grafo pelo nome; nesse caso, renomeie os arquivos ou selecione
uma subpasta. Se a quantidade superar a disponível,
usa todas as encontradas. Quantidades zero ou negativas são recusadas.
O diretório escolhido, as quantidades, os caminhos relativos dos arquivos e os grafos efetivamente executados
ficam registrados em `ambiente.json`.

Com quantidade e caminho, informe a quantidade primeiro. Use aspas para
caminhos com espaços. Caminhos explícitos relativos partem da pasta atual
do terminal; a pasta padrão parte da localização do projeto. Para uma pasta
com nome apenas numérico, escreva um caminho como `./2` ou `.\2`.

A seleção considera arquivos sem extensão ou com extensão `.txt`, `.mdg`,
`.edges`, `.edgelist` ou `.dat`, no formato descrito em “Entrada e métodos”.
Nomes com sufixos de versão, como `jml-1.0b4` e `lwjgl-2.8.4`, também
são selecionados. Ignora arquivos ocultos, documentação conhecida, manifestos e scripts;
não percorre subpastas nem muda de diretório se o escolhido estiver vazio.

### Exemplos no Windows

Todos os benchmarks, com as configurações padrão:

```powershell
py executar.py
```

Três instâncias de outro diretório, com dez repetições:

```powershell
py executar.py --instancias 3 "D:\Meus grafos" --repeticoes 10 --nome "teste externo"
```

Somente os construtivos:

```powershell
py executar.py --instancias 2 --sem-buscas-locais
```

Outro diretório base para salvar e depois analisar:

```powershell
py executar.py --saida "D:\Experimentos SMC" --nome "segunda entrega"
py analisar_resultados.py --resultados "D:\Experimentos SMC"
```

No Linux, use `python3 executar.py` e caminhos como
`"/home/usuario/meus grafos"`.

### Semente automática e quantidade de medições

Cada chamada de `executar.py` faz um novo sorteio de uma semente inicial
de 32 bits pela fonte de aleatoriedade do sistema operacional. O valor é
gravado em `ambiente.json` como `first_seed`, com
`seed_source` igual a `automatic`.

O sorteio ocorre uma vez por rodada. As repetições usam valores consecutivos
a partir da semente inicial, reiniciando `random.Random` para cada método,
instância e repetição. HC1 e HC3 podem produzir outras partições em novas
rodadas. HC2 é determinística: suas repetições medem variação do tempo.

`executar.py` não aceita `--semente`, `--rcl` ou `--buscas-locais`.
A busca local já está ativada; para desativá-la, use `--sem-buscas-locais`.
Essa opção também desativa o ILS. Para manter BL1/BL2 e omitir somente a
metaheurística e o multistart, use `--sem-ils`.

Com `N` instâncias e `R` repetições, a rodada mede:

- `3 × N × R` construções;
- `6 × N × R` buscas locais, quando ativadas;
- `3 × N × R` execuções de ILS/multistart, quando ativados.

Os 129 arquivos compatíveis da coleção atual e 30 repetições resultam em
11.610 construções, 23.220 buscas locais e 11.610 execuções de ILS/multistart:
46.440 registros. Cada execução de ILS/multistart contém `iteracoes + 1`
buscas locais; esses ciclos internos não são contados como execuções independentes.
Com `--sem-ils`, são 34.830 registros; com `--sem-buscas-locais`, 11.610.
Esses totais consideram as 129 entradas compatíveis, sem limite de quantidade.
A coleção inclui grafos muito maiores que os do piloto: prefira um subconjunto
e poucas repetições no primeiro teste; uma execução completa pode ser demorada.
Uma mesma semente pode aparecer em
métodos e instâncias diferentes; isso não garante fluxos aleatórios comuns.

### Onde os resultados são salvos

Cada rodada cria uma pasta nova no diretório base escolhido:

```text
results/win_AAAAMMDDHHMM_nome/
results/lnx_AAAAMMDDHHMM_nome/
```

Data e hora são locais da máquina; o nome adicional é opcional. Por exemplo,
`--nome "segunda entrega"` acrescenta `_segunda-entrega`. Os nomes são
normalizados para caminhos e o texto original é mantido nos metadados.
Colisões recebem `_02`, `_03`, etc.; pastas existentes não são reutilizadas.
`--saida` altera a pasta base, mantendo a criação dessa subpasta por rodada.

| Arquivo | Conteúdo | Gerado por |
|---|---|---|
| `execucoes.csv` | MQ, tempo, semente, grupos, avaliações e movimentos de cada medição. | `executar.py` |
| `resumo.csv` | Estatísticas por instância e método. | `executar.py` |
| `particoes.json` | Partições completas e histórico de MQ nas buscas. | `executar.py` |
| `ambiente.json` | Ambiente real, semente, seleção das entradas, configurações e hashes. | `executar.py` |
| `ils-execucoes.csv` | MQ, tempo, semente e estatísticas de cada execução de ILS/multistart. | `executar.py` |
| `ils-resumo.csv` | MQ média, DP, melhor/pior valor e tempo, sem referências externas. | `executar.py` |
| `ils-particoes.json` | Partições finais e histórico das melhorias do ILS. | `executar.py` |
| `ils-ambiente.json` | Ambiente, instâncias, sementes, parâmetros e hashes da fase ILS. | `executar.py` |
| `comparacoes.csv` | Pares construção–busca, ganhos, tempos totais e referências disponíveis. | `analisar_resultados.py` |
| `resumo-buscas.csv` | Estatísticas das seis combinações de construção e busca. | `analisar_resultados.py` |
| `indicadores.json` | Contagens descritivas das comparações. | `analisar_resultados.py` |
| `ils-comparacoes.csv` | Medições ILS/multistart com referência, gap e acerto, quando disponíveis. | `analisar_resultados.py` |
| `ils-resumo-comparacoes.csv` | Resumo do ILS/multistart com gaps e acertos das referências disponíveis. | `analisar_resultados.py` |

## Analisar uma rodada: `analisar_resultados.py`

```powershell
py analisar_resultados.py
```

Sem parâmetros, seleciona a rodada concluída mais recente em `results/`.
Uma rodada concluída possui os quatro arquivos produzidos por `executar.py`.
A análise é gravada na própria pasta da rodada.
As pastas publicadas `resultados-*` são ignoradas nessa seleção automática;
para analisá-las, informe a pasta da rodada em `--resultados`.

| Parâmetro | O que faz | Padrão |
|---|---|---|
| `--resultados "caminho"` | Aceita uma pasta de rodada ou uma pasta base; nesta última, seleciona a rodada concluída mais recente. | Rodada mais recente em `results/` do projeto. |
| `-h` ou `--help` | Exibe a ajuda e encerra. | — |

Se usou `--saida`, informe essa pasta base em `--resultados` para analisar
os resultados daquele local. Também pode indicar uma rodada específica:

```powershell
py analisar_resultados.py --resultados "D:\Experimentos SMC\win_202611131600_segunda-entrega"
```

O analisador usa a quantidade de instâncias e repetições dos metadados;
funciona com subconjuntos e instâncias próprias. Ele requer BL1 e BL2.
Rodadas feitas com `--sem-buscas-locais` já possuem as estatísticas dos
construtivos em `resumo.csv`.
Quando a rodada contém ILS/multistart, o analisador também verifica suas
medições, sementes, orçamento e históricos e gera os dois arquivos de
comparação dessa etapa. Rodadas anteriores sem ILS continuam aceitas.
Os oito arquivos brutos do executor são preservados pela análise.

Gaps e coincidências com referências publicadas só são calculados quando
nome e hash identificam um benchmark documentado em `config/proveniencia.json`.
Para outros arquivos, esses campos ficam vazios nos CSVs e aparecem como
`n/d` no terminal. MQ, ganhos e tempos continuam disponíveis.

Nas linhas `HCx+BLy`, `execucoes.csv` mede apenas o tempo da busca local.
O analisador soma construção e busca de cada repetição antes de calcular
a mediana dos tempos totais. O histórico `trace` registra MQ por movimento
aceito, não por candidato nem por segundo.

## Organização do código

Os dois comandos de uso são:

- `executar.py`: executa o algoritmo e salva os experimentos.
- `analisar_resultados.py`: lê os resultados salvos e gera as comparações.

`executar.py` coordena a execução do algoritmo e o registro dos experimentos.
Também seleciona os HCs e mantém a função de inserção compartilhada,
fornecida aos módulos das heurísticas como argumento.
A criação das pastas e a seleção de rodadas estão no próprio `executar.py`.
O executor não importa o analisador nem lê referências da literatura;
`analisar_resultados.py` realiza essas comparações depois da execução.

Os sete módulos dos algoritmos ficam no pacote `algoritmos/`.
O arquivo `__init__.py` identifica esse diretório como um pacote Python.
Exemplo de importação a partir da raiz:

```python
from algoritmos import hc1, hc2, hc3
```

| Módulo | Responsabilidade |
|---|---|
| `algoritmos/hc1.py` | HC1: ordem aleatória e cluster destino sorteado. |
| `algoritmos/hc2.py` | HC2: grau crescente e inserção gulosa. |
| `algoritmos/hc3.py` | HC3: ordem aleatória e inserção gulosa. |
| `algoritmos/bl1.py` | Busca local por primeira melhoria, com avaliação integral e incremental. |
| `algoritmos/bl2.py` | Busca local por melhor melhoria, com avaliação integral e incremental. |
| `algoritmos/ils.py` | Perturbação, aceitação, ILS e multistart. |
| `tests/` | Testes dos HCs, buscas locais, ILS, comandos e organização dos resultados. |

Os módulos dos algoritmos não possuem comandos próprios de terminal.
A vizinhança e o estado incremental de MQ ficam junto às operações de
grafo e MQ em `algoritmos/smc.py`, compartilhados por BL1 e BL2.

Uma única instância também é executada pelo comando principal:

```powershell
py executar.py --instancias 1
py analisar_resultados.py
```

Os mesmos parâmetros, a semente automática e as buscas locais padrão valem
para uma ou várias instâncias. No Linux, use `python3`.

## Entrada e métodos

O leitor aceita um MDG dirigido e sem pesos. Cada linha declara um arco ou
um módulo isolado, usando nomes sem espaços:

```text
A B
B C 1
node D
@node E
```

Linhas vazias e linhas iniciadas por `#` ou `//` são ignoradas. `node` e `@node` são
marcadores reservados para declaração de vértices, inclusive isolados. Pesos diferentes de 1 são recusados. Arcos duplicados
são deduplicados, laços removidos e arcos recíprocos preservados.

| Método | Regra |
|---|---|
| HC1 | Embaralha os módulos e sorteia o destino entre os grupos existentes e um grupo novo. |
| HC2 | Processa por grau total crescente, com desempate por nome, e escolhe o destino com maior MQ parcial. |
| HC3 | Embaralha todos os módulos e escolhe o destino com maior MQ parcial. |
| BL1 | Aceita a primeira melhoria na vizinhança de realocação de um módulo. |
| BL2 | Examina a vizinhança e aceita a melhor melhoria encontrada. |

HC1 sorteia destinos uniformemente, sem amostrar uniformemente todas as
partições. HC2 e HC3 preferem um grupo novo no empate de MQ e depois o menor
rótulo existente. Na construção, módulos já inseridos não são realocados.
A MQ parcial considera somente arcos entre módulos já inseridos.

As buscas podem criar um grupo unitário ou esvaziar um grupo de origem,
eliminando grupos vazios pela normalização. Aceitam melhoria estrita acima
de `1e-12` e terminam quando nenhum vizinho melhora. As estratégias não
garantem ótimo global nem qualidade arquitetural para desenvolvedores.

A pasta `instancias/` contém **129 grafos compatíveis**:

| Subpasta | Número de módulos | Instâncias |
|---|---:|---:|
| `pequenas/` | 1 a 50 | 32 |
| `médias/` | 51 a 200 | 44 |
| `grandes/` | 201 a 1.000 | 43 |
| `muito grandes/` | Acima de 1.000 | 10 |

O tamanho é o número de módulos lido pelo algoritmo, incluindo os isolados
declarados. Essas faixas são uma convenção de organização deste projeto;
não representam um padrão da literatura nem medem, sozinhas, a dificuldade
da busca. A quantidade de dependências e a trajetória também afetam o custo.
Os caminhos atuais, as faixas e as contagens estão em `config/proveniencia.json`.
O comando padrão seleciona os quatro grupos, preservando a ordenação global
por nome. Por exemplo, `compiler` está em `instancias/pequenas/compiler`.

| Origem | Quantidade |
|---|---:|
| Originais não ponderados do ZIP de Monçores | 78 |
| Variantes históricas DominguezRios do `alns-smc` | 4 |
| Coleção JASTG já convertida para MDG no `alns-smc` | 14 |
| Coleção ODEM/Java já convertida para MDG no `alns-smc` | 33 |
| **Total** | **129** |

Os 46 originais com pesos não unitários foram removidos, sem alteração de
seu conteúdo ou conversão para o modelo não ponderado. As 73 branches do
repositório `lucas-thiago-b-o/alns-smc` foram examinadas nas revisões
registradas no campo `source_audit` de `config/proveniencia.json`.
A consulta encontrou
300 conteúdos MDG distintos: 51 foram importados, 79 já representavam grafos
presentes, 124 eram conversões antigas da coleção de Monçores e 46 tinham
pesos incompatíveis. As conversões antigas não foram importadas, inclusive
as versões sem pesos das 46 instâncias removidas.

As 51 entradas adicionais preservam exatamente os bytes encontrados no
`alns-smc`, incluindo cabeçalhos e atribuições. O leitor aceita `@node` para
preservar as declarações de vértices isolados desses arquivos. A deduplicação
compara nomes de vértices e arcos dirigidos, incluindo isolados; considera o
grafo lido pelo algoritmo, sem tratar diferenças de comentários ou de quebras
de linha como novas instâncias.

Essas coleções adicionais já tinham sido convertidas em MDG no outro
projeto, com regras próprias de extração e de tratamento de pesos. Elas
servem como entradas suplementares; versões distintas do mesmo sistema
não são necessariamente observações independentes. As fontes e regras
dessas conversões estão no campo `collection_sources` de
`config/proveniencia.json`. Os dados
compartilhados não implicam adoção do algoritmo da fonte ou equivalência
automática com suas métricas publicadas.

Origem, inventário, dimensões e hashes estão em `config/proveniencia.json`.
Os 11 grafos do piloto preservam seus bytes anteriores. O grafo artificial
`aaa-fake-06` e os arquivos XML `.odem` não foram importados. O analisador
atribui referências somente aos 11 benchmarks com valores já documentados,
exigindo nome e hash reconhecidos. Não foram inventadas referências para
os demais grafos.

Para diretórios externos, o executor continua recusando pesos não unitários:
avisa e registra as entradas excluídas nos metadados. O limite de
`--instancias N` é aplicado antes dessa verificação. Se nenhuma entrada for
compatível, encerra antes de criar a pasta da rodada; outros erros de formato
também interrompem a execução.

## Busca Local Iterada (ILS)

Metaheurística da entrega final, implementada em `algoritmos/ils.py` e chamada por
`executar.py`. As estratégias estão em `algoritmos/bl1.py` e `algoritmos/bl2.py`, com o estado
compartilhado da avaliação incremental de MQ em `algoritmos/smc.py`:
ao avaliar a realocação de um módulo, consideram-se os fatores dos clusters
de origem e destino. A busca
incremental reproduz exatamente as partições de BL1/BL2 (verificado em
`tests/test_ils.py`); o ganho de tempo depende da instância e da máquina.

Cada rodada executa três métodos com o mesmo número de buscas locais
(`iteracoes + 1`, BL1 incremental):

| Método | Regra |
|---|---|
| HC2+ILS | HC2, busca local e `iteracoes` ciclos de perturbação + busca local. |
| HC3+ILS | Idem, partindo de HC3. |
| MS-HC3 | Multistart: `iteracoes + 1` construções HC3, cada uma seguida de busca local. |

A perturbação faz `forca` realocações aleatórias de módulos (padrão: 10% de
`n`, no mínimo 2). Com `--aceitacao melhor_ou_igual` (padrão), a nova solução
substitui a corrente se não for pior; com `melhor`, a perturbação parte
sempre da melhor solução encontrada.

```bash
python3 executar.py --instancias 2 --repeticoes 2 --iteracoes 20 --nome teste
python3 -m unittest -v
```

| Parâmetro | Padrão |
|---|---|
| `--instancias [quantidade] [diretório]` | Todas de `instancias/`, como em `executar.py`. |
| `--repeticoes N` | `30` |
| `--iteracoes N` | `200` |
| `--forca N` | 10% dos módulos, mínimo 2. |
| `--aceitacao` | `melhor_ou_igual` |
| `--saida`, `--nome` | Pasta compartilhada com as demais etapas da rodada. |

Cada chamada de `executar.py` sorteia automaticamente uma semente inicial,
compartilhada com as demais etapas da rodada.
A semente fica registrada em `ils-ambiente.json` e nos resultados de cada
execução; não há opção de semente manual no comando.

Os arquivos `ils-execucoes.csv`, `ils-resumo.csv`, `ils-particoes.json` e
`ils-ambiente.json` contêm medições e estatísticas internas. Gaps e acertos
com valores publicados são calculados apenas por `analisar_resultados.py`,
sem executar novamente os algoritmos.

### Estudo dos parâmetros do ILS

`executar_parametros_ils.py` executa HC3+ILS combinando as forças 2, 3,
10% e 20% do número de módulos (mínimo 2 nas regras percentuais) com os
critérios `melhor` e `melhor_ou_igual`. Cada repetição compartilha a semente
e a construção inicial entre as configurações. Um teste curto:

```bash
python executar_parametros_ils.py --instancias 1 --repeticoes 2 --iteracoes 50 --semente 3027678080
```

O estudo usa 30 repetições e 500 iterações por padrão. `--forcas` e
`--aceitacoes` selecionam as configurações; `--instancias`, `--saida` e
`--nome` seguem as convenções de seleção e armazenamento do executor.
Neste script de estudo, `--semente` permite reproduzir uma rodada; quando
omitida, a semente inicial é sorteada. O executor geral mantém seu sorteio
automático.

O CSV `ils-parametros-execucoes.csv` registra MQ nos pontos 0, 50, 100,
200 e 500, quando alcançados, e a primeira coincidência com uma referência
reconhecida por nome e hash (iteração e tempo). Os pontos além do orçamento
ficam vazios. O arquivo `ils-parametros-ambiente.json` registra configurações,
sementes, fontes do código e instâncias. Arquivos com pesos não unitários
são excluídos da execução e registrados nos metadados, sem conversão.

## Verificação e protocolo

```powershell
py -m unittest discover -s tests -v
```

No Linux: `python3 -m unittest discover -s tests -v`. Todos os testes estão
em `tests/`; `python3 -m unittest -v` também os descobre a partir da raiz.
O conjunto inclui testes específicos dos HCs, BL1/BL2, SMC, ILS, comando
unificado, organização de saídas, seleção de entradas, separação da análise
e integridade dos 129 arquivos da coleção, sem duplicatas de grafo.
Inclui confronto de MQ com frações exatas em todas
as partições de 24 grafos pequenos, viabilidade, monotonicidade, ótimo
local, reprodução dos construtivos por semente e seleção das entradas.
A execução nativa Windows não foi realizada neste ambiente; o projeto usa
a biblioteca padrão do Python e é executado diretamente pelo interpretador.

Para executar apenas os testes específicos dos cinco algoritmos:

```powershell
py -m unittest tests.test_hc1 tests.test_hc2 tests.test_hc3 tests.test_bl1 tests.test_bl2 -v
```

`tests/test_executar.py` verifica a interface de linha de comando de
`executar.py`: sorteio e uso da semente, arquivos gerados, execução completa,
desativação das etapas e rejeição da opção de semente manual.

Na etapa dos construtivos e BL1/BL2, há um aquecimento excluído por método
e instância, incluindo as buscas. Na etapa ILS, aquece-se HC3+ILS com até
cinco ciclos por instância, sem incluir essas medições nos resultados.
A ordem dos construtivos é rotacionada e a de BL1/BL2, alternada.
O tempo de construção inclui ordenação/embaralhamento, inserção,
normalização e MQ final; exclui leitura dos arquivos, inicialização dos
geradores, validação e gravação. Tempos dependem da máquina e da carga.
As avaliações dos construtivos e BL1/BL2 são chamadas de MQ, não instruções
de máquina. No ILS, `delta_evaluations` conta apenas candidatos avaliados
incrementalmente na busca local; não inclui as avaliações dos construtivos.

As 30 repetições são uma escolha operacional, sem cálculo de poder.
A análise é descritiva: não calcula p-valores nem trata as repetições
determinísticas de HC2 como soluções independentes.

## Resultados publicados e históricos

| Pasta | Conteúdo |
|---|---|
| `results/resultados-semente-automatica-20261113/` | Rodada do relatório de 13/11/2026, com semente inicial definida por sorteio aleatório. |
| `results/resultados-segunda-entrega/` | Rodada de 11/11/2026 com HC3 por permutação completa. |
| `results/resultados-historicos/hc3-rcl3-20261111/` | Rodada histórica com a antiga ordem restrita de HC3. |
| `results/resultados-referencia/` | Piloto histórico de construtivos de 28/09/2026. |

Para analisar os dados do relatório mais recente sem executar novos sorteios:

```powershell
py analisar_resultados.py --resultados results/resultados-semente-automatica-20261113
```

Essa rodada utilizou o código do commit
`0273e91894dea36db9ff4d1a344ac1d857f3bc4c`: 11 instâncias, 30 repetições,
990 construções e 1.980 buscas. Seus 24 testes passaram; as 2.970 partições
também tiveram MQ recalculada independentemente com frações exatas.
Consulte `ambiente.json`, `testes.txt`, `verificacao.txt` e `auditoria.json`
na pasta publicada para os registros e o ambiente real da execução.
Os valores das sementes permanecem nos arquivos dos resultados; cada nova
chamada de `executar.py` faz um novo sorteio.

Os registros de 11/11 com HC3 por permutação completa correspondem ao commit
`5ba762e28ab8a92c4f8f6366dfe72a7c10512885`. Os conjuntos com a antiga ordem
restrita são compatíveis com o commit
`e275f4d10ab71ae2b0eb3f9f2538edcc7f37f349`. O código e os parâmetros da versão
de cada experimento devem ser considerados ao reproduzir seus sorteios.

Os metadados ficam em `config/`: uma convenção deste projeto, pois Python
não exige uma pasta equivalente a `resources`/`properties` do Spring Boot.
`config/proveniencia.json` reúne a origem dos dados, a auditoria das
branches (`source_audit`) e as fontes e conversões das coleções
(`collection_sources`). O manifesto
`config/SHA256SUMS` cobre código, testes, documentação e as 129 instâncias e os registros de suas fontes.
Os caminhos do manifesto são relativos à raiz do repositório.
As pastas históricas com manifesto próprio continuam verificando seus
respectivos dados. Preserve as quebras de linha para conferir os bytes.
Na raiz do projeto, no Linux:

```bash
sha256sum -c config/SHA256SUMS
```

## Referências

- Alvim, aulas HITA 02 (construção gulosa), HITA 03 (aleatorização) e HPC 04,
  pp. 40–44 (primeira e melhor melhoria).
- Mitchell e Mancoridis (2006), Bunch: partições, MQ e realocação de módulos.
  https://doi.org/10.1109/TSE.2006.31
- Teymourian, Izadkhah e Isazadeh (2022), FCA: motivação para observar a ordem
  dos módulos. O uso de grau crescente aqui é uma simplificação própria.
  https://doi.org/10.1109/TSE.2020.3022212
- Yuste, Pardo e Duarte (2024), vizinhanças em SMC, com objetivo FCB distinto
  de MQ. https://doi.org/10.1016/j.cor.2024.106584
- Monçores, Alvim e Barros (2018), trabalho relacionado e origem dos dados.
  https://doi.org/10.1016/j.cor.2017.10.004
