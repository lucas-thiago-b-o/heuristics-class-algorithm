# Variantes historicas de MDG - DominguezRios

**4 arquivos `.mdg` remanescentes (10 originais, 6 copias exatas removidas).** Fonte direta: https://github.com/MiguelAngelDominguezRios/Software-Module-Clustering/tree/4f26ae5b1420723573701f462aaa668a896a72e5/Instances

**Commit fixado:** `4f26ae5b1420723573701f462aaa668a896a72e5`.

O conjunto original incluia `bison`, `grappa`, `grappa2`, `incl`, `ispell`, `ispell2`, `mdg15`, `mtunis`, `rcs` e `rcs2`. Alguns foram eliminados apos verificacao de identidade com grafos de outras colecoes. Os sufixos `2` sao preservados por serem parte da identificacao na origem; eles **nao** garantem versao temporal, projeto diferente ou observacao independente.

### Referencia cientifica contextual

- Mitchell, B. S.; Mancoridis, S. (2006). *On the Automatic Modularization of Software Systems Using the Bunch Tool*. *IEEE Transactions on Software Engineering*, 32(3), 193-208. https://doi.org/10.1109/TSE.2006.31

**Observacao de proveniencia:** o README da fonte e minimo e nao associa formalmente cada arquivo a esse artigo. Ele e citado como fundamentacao metodologica sobre MDG e SMC, **nao** como publicacao primaria comprovada dessas dez variantes.

### Conversao / restricao experimental

Arestas dirigidas sem peso; o terceiro campo de `mdg15` foi ignorado, pois utiliza dados ponderados. Sao removidas duplicatas e autodependencias. Esta colecao e destinada a testes suplementares e comparacoes de integridade; varias instancias se repetem em colecoes anteriores. Nao adicionar aos testes de hipotese como novas observacoes sem confirmar independencia. Licenca nao explicitada na origem.
