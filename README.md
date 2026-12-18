# Lakehouse Sísmico e Cambial | Pleno 2025

Este repositório reúne o pipeline medalhão de terremotos no Databricks e o projeto de câmbio. Os notebooks originais das aulas estão na raiz ([Bronze](bronze_ingestao.py), [Silver](03_silver.py) e [Gold](04_gold.py)). O Job do Pleno executa os arquivos de [notebooks/](notebooks/) com o parâmetro `fonte=usgs` para terremotos ou `fonte=sgs1` para câmbio.

**Como o preço e o número de dias cotados afetam o caixa de uma empresa que compra dólares diariamente?** Em 2025, o primeiro trimestre teve o maior preço médio, mas o terceiro exigiu mais caixa na simulação. A análise complementar de terremotos usa o mesmo pipeline e permanece separada do estudo de câmbio.

| Forma de consulta | Acesso e atualização |
|---|---|
| [Relatório executivo](docs/index.html) | Baixe e abra o HTML no navegador. Funciona sem login ou internet. Para hospedar, selecione main e /docs em Settings → Pages no GitHub. |
| [Dashboard Databricks](dashboards/pleno.lvdash.json) | Quatro páginas e oito consultas às tabelas de 2025. Após o deploy, obtenha o endereço com `databricks bundle summary -p lakehouse`. |
| [Streamlit](app.py) | Filtros, mapa, simulação, auditoria e exportação de CSV sobre os Parquet locais. |
| [Validação e limitações](docs/VALIDACAO.md) | Evidências das conferências, método temporal, escopo e comparação com a referência. |

**Abra o painel** com Python 3.12 e os comandos abaixo. No Windows, após instalar as dependências, também é possível clicar duas vezes em **Visualizar.cmd**. Os oito Parquet acompanham o projeto. Não é preciso iniciar o Databricks. A base cartográfica pode exigir internet.

```bash
python -m pip install -r requirements.txt
python -m scripts.auditar
python -m streamlit run app.py --server.address localhost
```

Em **Câmbio**, escolha os meses e o valor diário em dólares. **Terremotos** permite filtrar por magnitude, ver epicentros e baixar os eventos. **Auditoria** mostra a Silver e as Gold completas. O painel usa dados históricos exportados, sem atualização em tempo real.

```mermaid
flowchart LR
    A[API mensal] --> B[Volume landing]
    B --> C[Auto Loader]
    C --> D[Bronze Delta]
    D --> E[Silver validada]
    E --> F[3 Gold por fonte]
    E --> G[Parquet]
    F --> G
    G --> H[Auditoria local]
    H --> I[Streamlit]
```

## 1. Arquitetura e premissas

O [projeto final](https://ckoliveiraa.github.io/lakehouse-sismico/projeto-final.html) exclui USGS e EMSC. A entrega avaliativa usa **sgs1**, série 1 do [Banco Central](https://dadosabertos.bcb.gov.br/dataset/1-taxa-de-cambio---livre---dolar-americano-venda---diario). Para uma equipe de compras em dólar, em quais meses a cotação média de venda foi maior e quantos dias ficaram em cada faixa de preço? A média atribui peso igual a cada dia publicado. Fins de semana sem publicação não entram no denominador.

A trilha complementar **usgs** reproduz a coleta do [catálogo sísmico](https://earthquake.usgs.gov/fdsnws/event/1/). Onde concentrar a revisão de terremotos M5+ e como as magnitudes se distribuem? Os indicadores descrevem o catálogo observado. Cobertura instrumental e rótulos de localização impedem inferir risco regional diretamente.

Os catálogos próprios pleno_cambio e pleno_sismos isolam as fontes e preservam o catálogo de aula. Tabelas e volumes gerenciados pelo Unity Catalog, sem LOCATION ou credenciais externas. A identidade do Job precisa criar catálogos e objetos ou receber privilégios equivalentes nos destinos existentes. Para BI, conceder USE CATALOG, USE SCHEMA e SELECT apenas na Gold. Restringir READ VOLUME no volume portfolio aos responsáveis pela exportação, pois inclui detalhe da Silver.

## 2. Repositório

```text
├── databricks.yml             Job serverless e dependências
├── dashboards/                dashboard nativo versionado
├── docs/                      relatório offline e validação
├── .github/workflows/         verificação de push e pull request
├── app.py                     painel Streamlit
├── Visualizar.cmd             inicializador Windows
├── scripts/                   download via CLI e auditoria independente
├── snapshot/                  Parquet e manifesto SHA-256
├── tests/test_snapshot.py     qualidade, reconciliação e interface
├── notebooks/
│   ├── coleta.py              módulo Python importado pela Bronze
│   ├── bronze.py              provisionamento, coleta e ingestão
│   ├── silver.py              contrato, qualidade e MERGE
│   └── gold.py                indicadores e totais de controle
├── consultas.sql              consumo, histórico e time travel
├── requirements.txt           cliente HTTP para teste local
├── tests/test_coleta.py       testes sem rede
└── README.md
```

## 3. Operação e implementação

### Git Folder e Job

1. No Databricks, conectar a conta GitHub em Settings → Linked accounts. Em Workspace → Create → Git folder, clonar `https://github.com/rzamonari/lakehouse-sismico.git` e selecionar main. Para evoluir, criar uma branch no Git Folder, fazer commits por etapa, abrir PR e integrar na main.
2. Usar Databricks CLI com suporte a bundles e login OAuth. Na raiz do clone, executar os comandos abaixo. O perfil deve apontar ao workspace Free Edition pretendido. A CLI lê as credenciais fora do repositório.
3. Em Jobs & Pipelines, abrir o Job com sufixo pleno-lakehouse, conferir os parâmetros em Run now with different parameters e acompanhar a saída de cada task. Para reproduzir manualmente na UI, criar Job com compute serverless, concorrência 1, parâmetros ano=2025, fonte=sgs1 e extrair=sim. Criar três tasks Notebook a partir da pasta notebooks no Git Folder, bronze → silver → gold, cada uma dependente do sucesso da anterior. Os parâmetros do Job são propagados aos widgets. Manter coleta.py ao lado de bronze.py. Evitar dois Jobs escrevendo no mesmo destino.

```bash
databricks auth login --host https://SEU-WORKSPACE --profile lakehouse
databricks bundle validate -p lakehouse
databricks bundle deploy -p lakehouse
databricks bundle run -p lakehouse pipeline --params fonte=sgs1,ano=2025,extrair=sim
databricks bundle run -p lakehouse pipeline --params fonte=sgs1,ano=2025,extrair=nao
databricks bundle run -p lakehouse pipeline --params fonte=usgs,ano=2025,extrair=sim
```

Usar anos completos. extrair=nao exige os doze meses na landing e dispensa rede. A primeira execução requer acesso HTTPS às APIs. Se o workspace restringir a rede, executar localmente python notebooks/coleta.py sgs1 2025 e enviar a pasta dados/sgs1/ano=2025 inteira para /Volumes/pleno_cambio/bronze/landing/sgs1/ano=2025 após criar o volume. Para USGS trocar a fonte e o catálogo. Não sobrepor arquivos já ingeridos.

### Renovar a cópia de 2025

O recurso de dashboard usa o SQL Warehouse chamado Serverless Starter Warehouse. Em outro workspace, defina BUNDLE_VAR_warehouse_id com o ID correspondente antes do deploy. As credenciais não são incorporadas. O leitor precisa de acesso ao warehouse e de USE CATALOG, USE SCHEMA e SELECT nas tabelas consultadas. As páginas analíticas leem a Gold. A página de reconciliação requer também as duas Silver. Não conceda acesso ao detalhe da Silver para leitores que só precisam do relatório público.

O parâmetro exportar vale nao por padrão. Com sim, o Job substitui os diretórios anuais dedicados em /Volumes/<catálogo>/gold/portfolio/2025. Execute uma fonte por vez e aguarde sucesso nas duas antes de baixar. Use extrair=sim para consultar novamente as APIs se desejar atualizar também a landing.

```bash
databricks bundle run -p lakehouse pipeline --params fonte=sgs1,ano=2025,extrair=nao,exportar=sim
databricks bundle run -p lakehouse pipeline --params fonte=usgs,ano=2025,extrair=nao,exportar=sim
python -m scripts.baixar
python -m scripts.auditar
python -m scripts.relatorio
python -m unittest discover -s tests
node tests/relatorio.cjs
```

O script usa o perfil lakehouse. Valida o download temporário antes de substituir a cópia local. A auditoria recalcula em pandas cada grupo e medida das seis Gold, verifica chaves, datas, escopo e limites físicos e compara hashes com o manifesto. O hash detecta mudanças desde a geração e não autentica a origem. Os caminhos internos dos arquivos da Silver são omitidos da cópia. A Gold trimestral simula US$ 10 mil por dia cotado. A nova Gold mensal sísmica inclui frequência, média, máximo e contagem M5+.

### Landing e Bronze

A fatia parametrizada é fonte e ano. Para SGS, a fonte seleciona a série 1. O módulo solicita 12 janelas mensais independentes com dataInicial e dataFinal inclusivas. O SGS retorna uma lista sem total separado. Comparamos seu comprimento com o arquivo relido e a Bronze. Essa conferência não detecta omissões da própria API. USGS usa minmagnitude=2.5, time-asc e fim às 23:59:59.999 UTC. Compara /count, maxAllowed, metadata.count e tamanho de features. Mês vazio, excesso do limite ou divergência interrompem a carga. Subdividir a janela se exceder o limite. Há retentativas com espera progressiva para 429 e falhas transitórias.

Em /Volumes/<catálogo>/bronze/landing/<fonte>/ano=AAAA/mes=MM, cada nome contém captura UTC e SHA-256 dos itens. Só alterações em relação à última lista geram novo arquivo. O corpo original fica intacto. A Bronze usa binaryFile, uma linha por arquivo com bytes, caminho, ano e instante de ingestão. O checkpoint em bronze/checkpoints/<fonte>/<ano> controla availableNow. Compara caminhos, hashes dos bytes e registros por arquivo. Não remover checkpoint isoladamente. Se uma gravação for interrompida, verificar o arquivo incompleto antes de retomar e preservar os já processados.

### Silver e Gold

O contrato SQL documenta tipos e colunas. A Silver explode arrays e lê todo o histórico da fonte, escolha adequada à escala anual do curso. O parâmetro ano limita a ingestão. Silver e Gold acumulam todos os anos ingeridos.

| Fonte | Chave e versão | Escopo e consumo |
|---|---|---|
| SGS 1 | dia, versão da captura UTC pois a API não informa revisão | Todos os dias publicados. Média, mínimo e máximo mensais e faixas de R$ 0,25 com teto exclusivo |
| USGS | id, versão properties.updated em milissegundos | Apenas earthquake após ordenar revisões. Grau inteiro por floor e região aproximada pelo último trecho de place após vírgula |

Em empate, o caminho desempata a seleção. A versão igual nunca sobrescreve o destino. O SGS versiona o snapshot mensal inteiro. Uma alteração pode atualizar também dias sem mudança de preço. O pipeline não infere exclusões por ausência na API. Uma reclassificação explícita mais recente para outro tipo remove o terremoto da Silver. Profundidades negativas são preservadas. As Gold são reconstruídas com CREATE OR REPLACE e COMMENT. Ver consultas.sql para exemplos.

## 4. Validação e recuperação

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests
```

Os testes cobrem calendário bissexto, datas fora da fatia, duplicatas, resposta vazia, divergência de /count, corrupção e replay. Na Silver o notebook imprime as violações e falha antes do MERGE se qualquer uma for positiva.

- Ambas as fontes exigem chave preenchida, versão presente e chave única dentro do arquivo. Repetições entre snapshots são esperadas.
- SGS exige valor decimal positivo e dia até hoje. A faixa observada de R$ 5,2729 a R$ 6,2086 em 2025 não vira limite permanente.
- USGS exige latitude e longitude válidas, instante existente e não futuro, tipo presente e magnitude a partir de 2,5. A profundidade mínima observada foi −3,42 km.

O controle verifica chaves únicas no destino e na origem, versões e cardinalidade após o MERGE. A segunda aplicação imediata deve alterar zero linhas. Cada Gold deve somar a quantidade da Silver. Uma falha bloqueia as tasks seguintes. Corrigir a causa e repetir o Job. As transações Delta são por tabela. Consultar DESCRIBE HISTORY e a versão retida antes de investigar uma regressão. A versão 0 pode representar apenas a criação da tabela.

### Evidência de execução em 2025 (ano dos dados)

Resultados observados nos notebooks de produção do exercício, com extrair=sim. Os totais podem mudar se as fontes revisarem 2025.

| Indicador | SGS 1 | USGS |
|---|---:|---:|
| Arquivos mensais | 12 | 12 |
| Itens API = landing = Bronze | 252 | 29.336 |
| Revisões excedentes | 0 | 0 |
| Fora do escopo | 0 | 243 |
| Silver | 252 | 29.093 |
| Soma de quantidade em cada Gold | 252 | 29.093 |
| Linhas alteradas no segundo MERGE | 0 | 0 |

As três tasks concluíram em ambos os fluxos. Cada regra listada na seção 4 registrou zero violações. Os 243 itens excluídos eram 232 explosões de mineração, 4 explosões, 4 outros eventos, 2 deslizamentos e 1 erupção vulcânica. Na conferência local do câmbio, janeiro teve a maior média diária (R$ 6,0218) e novembro a menor (R$ 5,3409), arredondadas a quatro casas.

A primeira execução SGS falhou na interpretação da captura com 20 dígitos. A correção converte os primeiros 14 dígitos em timestamp e adiciona os seis dígitos de microssegundos. O novo run reutilizou a Bronze e fechou com 12 arquivos.

## 5. Checklist de submissão

### Comparação com o modelo do curso

O [modelo sísmico de referência](https://github.com/alexscosta90/lakehouse-sismico) combina USGS e EMSC, com chave composta por catálogo e evento. Este projeto mantém câmbio e sismos separados, pois uma cotação diária e um evento geológico não compartilham grão ou chave. Cada execução processa uma fonte. O cenário de compras em dólar é a análise avaliativa. A comparação entre catálogos sísmicos e a camada de densidade do modelo ficam fora desse escopo.

Na nova exportação, as seis Gold contêm 332 grupos ao todo. O pico mensal da USGS foi julho, com 4.159 terremotos, dos quais 413 atingiram magnitude 5 ou superior. Na simulação cambial, o terceiro trimestre teve o maior desembolso (R$ 3.596.237 em 66 dias), apesar de o primeiro ter a maior cotação média (R$ 5,8522 em 61 dias). Para comparar preços, use a média. Para dimensionar caixa, leve em conta também a quantidade de dias de compra.

Os 11 testes Python cobrem coleta, integridade, chave duplicada, troca de contagens que preserva o total, navegação no Streamlit, painel nativo, relatório e avaliação temporal. O teste adicional em Node.js verifica os filtros do HTML. O GitHub Actions executa essas verificações sem credenciais do Databricks. O fluxo não publica o projeto.

- [ ] Confirmar com o suporte a aceitação após o prazo oficial de 11/12/2026.
- [ ] Submeter a trilha SGS 1 com pergunta de compras, decisões e totais. Identificar USGS como exercício complementar.
- [ ] Conferir acesso público sem login e sincronizar o Git Folder.
- [ ] Anexar print do run SGS com as três tasks verdes, saídas de qualidade e segundo MERGE, conferências e relato da falha corrigida.
- [ ] Preencher o formulário da plataforma com o link público.

Referências do curso e transcrição fornecida, em especial a discussão final sobre a entrega. [Aula 1](https://ckoliveiraa.github.io/lakehouse-sismico/aula-1.html) para governança, [aula 2](https://ckoliveiraa.github.io/lakehouse-sismico/aula-2.html) para ingestão, [aula 3](https://ckoliveiraa.github.io/lakehouse-sismico/aula-3.html) para contratos e [aula 4](https://ckoliveiraa.github.io/lakehouse-sismico/aula-4.html) para indicadores e Job.
