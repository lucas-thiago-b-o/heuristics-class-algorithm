# Colecao ODEM/XML convertida para MDG - smcp_instances

**33 arquivos `.mdg` remanescentes (50 convertidos originalmente; 17 copias exatas removidas).** Fonte direta: https://github.com/smcp/smcp_instances/tree/3bd759933709b3aa3d5e720ffd2b09c98d7da1d7/SMCP_Instances/data

**Commit fixado:** `3bd759933709b3aa3d5e720ffd2b09c98d7da1d7`.

A pasta original possui **51 arquivos ODEM**. Foi possivel converter **50**. O arquivo `ycomplete 2898C.odem` (2.207.036 bytes) **nao foi importado**, porque a interface conectada disponibilizou seu conteudo vazio; nao se afirma que foi validado ou transformado.

### Publicacoes relevantes

- Moncores, M. C.; Alvim, A. C. F.; Barros, M. O. (2018). *Large Neighborhood Search applied to the Software Module Clustering problem*. https://doi.org/10.1016/j.cor.2017.10.004
- Pinto, H. P.; Alvim, A. C. F.; Barros, M. O. (2014). Trabalho sobre Iterated Local Search aplicado ao SMC, citado por Moncores et al. (2018). Registro bibliografico completo deve ser verificado antes de citacao formal.

O repositorio `smcp_instances` nao vincula explicitamente todos os 51 ODEM a uma publicacao individual; nao atribuir sua extracao a um desses artigos sem verificacao adicional.

### Regra de conversao

Arquivos `.odem` contem elementos `<type name="...">` com `<depends-on name="..."/>`. Foram retidos os tipos cujo atributo `visibility` **nao e** `private`. Cada tipo selecionado e declarado com `@node NomeCompleto`, incluindo os que nao possuem dependencias internas. Somente dependencias para outros tipos preservados **no mesmo arquivo ODEM** sao convertidas em arestas, removendo lacos e repeticoes; dados externos nao presentes no inventario sao descartados.

Metadados de visibilidade e tipo original nao sao incorporados ao arquivo MDG; devem ser obtidos do ODEM de origem se forem necessarios para a analise. Grafos convertidos podem se sobrepor, mas nao ser identicos aos do corpus de 124: diferentes filtros, versoes do software e dados ausentes podem afetar a comparacao. Nao tratar como observacoes estatisticamente independentes do corpus principal sem auditoria. Licenca explicita nao verificada.
