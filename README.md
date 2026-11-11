# Heurísticas construtivas para SMC

Implementação para a disciplina Heurísticas Inteligentes do PPGI/UNIRIO. SMC significa **Agrupamento de Módulos de Software**. Não se reivindica ineditismo científico da estratégia.

## Como Executar (Linux)

Requer Python 3.12.14 ou posterior e apenas a biblioteca padrão.

```bash
git clone https://github.com/lucas-thiago-b-o/heuristics-class-algorithm.git
cd heuristics-class-algorithm
python3 --version
python3 -m unittest -v
python3 executar.py
```

O repositório é privado: o Git precisa de autenticação com acesso autorizado. Caso faltem Git ou Python, instale com `sudo apt install git python3`. Os resultados ficam em `resultados-locais/`; para nova execução, escolha outra pasta com `--saida`. Pastas não vazias não são sobrescritas.

## Métodos

- **HC1**: ordem aleatória dos módulos e inserção aleatória em um grupo
  existente ou novo. Não amostra uniformemente o conjunto de partições.
- **HC2**: ordem por grau total crescente, com desempate por nome; insere cada
  módulo no destino com maior MQ no subgrafo dos módulos já inseridos.
- **HC3**: sorteia o próximo módulo entre os três de menor grau ainda não
  inseridos e usa a mesma escolha de destino da HC2. O parâmetro `--rcl`
  controla o tamanho da lista; com 1, produz o comportamento da HC2.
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

## Reproduzir o piloto do relatório

```bash
python3 executar.py --repeticoes 30 --semente 1000 --rcl 3 --saida meu-piloto
```

São 11 instâncias × 3 construções × 30 repetições = **990 medições**.
`resultados-referencia/` contém o piloto realmente executado em 28/09/2026:

- `execucoes.csv`: MQ, tempo em milissegundos, semente, número de grupos e
  avaliações de MQ de cada execução;
- `resumo.csv`: média, desvio-padrão amostral, mediana, melhor e pior MQ,
  tempo mediano, avaliações médias e quantidade de partições distintas;
- `particoes.json`: partições completas, com rótulos canônicos;
- `ambiente.json`: versões, recursos visíveis, relógio, parâmetros, nomes
  dos módulos e hashes do código e dos dados.

HC2 é determinística: suas 30 repetições medem variação do tempo, e não
qualidade independente. O piloto tem um aquecimento excluído por método e
instância. A ordem das três construções é rotacionada. O tempo inclui
ordenação, construção, normalização e avaliação final; exclui leitura dos
arquivos, inicialização do gerador, validação e gravação. O gerador é
`random.Random` do Python, com sementes 1000 a 1029. As contagens são chamadas
de MQ, não instruções de máquina. Tempos variam conforme máquina e carga;
para conferir reprodução, priorize partições e MQ na mesma versão do Python.

As 30 tentativas são uma escolha operacional do piloto, sem cálculo de poder.
As mesmas sementes entre métodos não garantem números aleatórios comuns.
Não há teste de hipótese nem p-valor calculado neste pacote.

## Experimentos da segunda entrega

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
e os cinco testes em `test_smc.py`. A origem das instâncias está documentada
em `proveniencia.json`. A pasta inclui seu próprio `SHA256SUMS`.

Para reproduzir sem sobrescrever os resultados arquivados:

```bash
python3 -m unittest -v
python3 executar.py --repeticoes 30 --semente 1000 --rcl 3 --buscas-locais --saida resultados-reproducao
python3 analisar.py --resultados resultados-reproducao
```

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

Os 11 arquivos são cópias inalteradas de instâncias disponibilizadas
no repositório de Monçores. `proveniencia.json` registra
endereço, revisão, caminho e hashes. O compartilhamento do benchmark não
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

- Alvim, aulas HITA 02 (construção gulosa), HITA 03, pp. 50–53 (lista restrita
  e aleatorização), e HPC 04, pp. 40–44 (primeira e melhor melhoria).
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

Os cinco testes verificam: MQ com valor conhecido; leitura e pré-processamento;
MQ parcial; comparação com frações exatas em todas as partições de 24 grafos
pequenos; viabilidade; monotonicidade e ótimo local; reprodução por semente;
equivalência entre HC2 e HC3 com lista de tamanho 1.
Enumeração exata é usada somente nos testes de até seis módulos.

Para conferir a integridade dos resultados desta entrega:

```bash
cd resultados-segunda-entrega
sha256sum -c SHA256SUMS
```

