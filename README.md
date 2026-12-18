# Lakehouse Sísmico | Pleno 2025

**Em que mês o USGS registrou mais terremotos e quais regiões concentraram os eventos de magnitude 5 ou superior?** O pipeline coleta o catálogo mundial do USGS, mantém a revisão mais recente de cada evento e organiza os dados por mês, magnitude e região no Databricks.

[Relatório interativo](docs/index.html) · [Validação dos dados](docs/VALIDACAO.md) · [Consultas SQL](consultas.sql) · [Como reproduzir](#como-reproduzir)

| Terremotos em 2025 | Magnitude ≥ 5 | Maior magnitude | Mês com mais registros |
|---:|---:|---:|---|
| **29.093** | **2.128** | **8,8** | **Julho · 4.159** |

## Mapa de evidências

| # | Requisito | Onde conferir |
|---:|---|---|
| 1 | Catálogo, schemas e volumes | [Provisionamento na Bronze](notebooks/bronze.py) e [arquitetura](#arquitetura-e-camadas) |
| 2 | Conferência da API até a landing | [Coleta mensal e comparação com `/count`](notebooks/coleta.py) · [12 arquivos e 29.336 registros](docs/VALIDACAO.md) |
| 3 | Bronze parametrizada | [Widgets e Auto Loader](notebooks/bronze.py) · [Parâmetros do Job](databricks.yml) |
| 4 | Contrato Silver e MERGE idempotente | [DDL, comentários e controle de versão](notebooks/silver.py) · [Zero alterações no segundo MERGE](docs/VALIDACAO.md) |
| 5 | Qualidade dos dados | [Sete verificações na Silver](notebooks/silver.py) · [Auditoria independente](scripts/auditar.py) |
| 6 | Tabelas Gold com reconciliação | [Três agregações SQL](notebooks/gold.py) · [Conferência por grupo e medida](tests/test_snapshot.py) |
| 7 | Versionamento | [Histórico da branch main](https://github.com/rzamonari/lakehouse-sismico/commits/main/) |
| 8 | Orquestração e dependências | [Bundle com três tarefas sequenciais](databricks.yml) · [Resultados da carga](docs/VALIDACAO.md) |
| 9 | Grão, chave, versão e escopo | [Decisões de engenharia](#decisões-de-engenharia) |
| 10 | Credenciais e acesso | [API pública sem chave](notebooks/coleta.py) · [OAuth na CLI](#como-reproduzir) · [Dashboard sem credenciais incorporadas](databricks.yml) |

## Arquitetura e camadas

```mermaid
flowchart LR
    A["USGS<br/>query + count"] --> B["Landing<br/>GeoJSON mensal"]
    B -->|Auto Loader| C["Bronze<br/>Arquivos Delta"]
    C -->|explode + MERGE| D["Silver<br/>Evento vigente"]
    D --> E["Gold<br/>Mês, magnitude e região"]
    E --> F["Dashboard<br/>Databricks"]
    D --> G["Parquet<br/>Auditoria local"]
    E --> G
    G --> H["Streamlit e HTML"]
```

O Unity Catalog gerencia os objetos do catálogo `pleno_sismos`. O volume `bronze.checkpoints` registra o progresso do Auto Loader por fonte e ano.

| Camada | Objeto no Unity Catalog | Reconciliação de 2025 |
|---|---|---:|
| Landing | `bronze.landing` | 12 arquivos mensais na carga inicial |
| Bronze | `bronze.usgs_raw` | 29.336 eventos nos 12 arquivos |
| Silver | `silver.eventos` | 29.093 terremotos após excluir 243 registros de outros tipos |
| Gold mensal | `gold.terremotos_por_mes` | 12 meses · 29.093 eventos |
| Gold por magnitude | `gold.terremotos_por_magnitude` | 7 faixas · 29.093 eventos |
| Gold regional | `gold.terremotos_por_regiao` | 293 grupos · 29.093 eventos |

Cada tabela Gold responde a uma pergunta sobre os mesmos terremotos. A reconciliação compara a soma de `quantidade` de cada tabela com a Silver, separadamente.

## Decisões de engenharia

- **Coleta mensal.** A consulta usa magnitude mínima de 2,5 e meses completos em UTC. Antes de gravar, compara o limite da API, o total de `/count`, o campo `metadata.count` e o tamanho de `features`.
- **Grão da Bronze.** Cada linha guarda um arquivo original, seu caminho, o ano e o instante de ingestão. O hash da lista de eventos evita uma nova gravação quando só muda o horário de geração do GeoJSON. Uma revisão gera outro arquivo.
- **Chave e versão da Silver.** A chave é `id`. A versão vem de `properties.updated`, em milissegundos. A Silver lê o histórico da Bronze e ordena as revisões por versão e caminho. O `MERGE` só atualiza a linha se a versão recebida for mais recente.
- **Escopo.** A seleção de `earthquake` acontece após a escolha da revisão vigente. Uma reclassificação explícita mais recente pode retirar um evento da Silver. A ausência em uma consulta posterior, por si só, não provoca exclusão.
- **Qualidade.** Coordenadas, data do evento, profundidade, classificação e magnitude, chave, versão e duplicidade por arquivo são verificadas antes do `MERGE`. Qualquer violação interrompe a execução. O menor valor de profundidade observado, −3,42 km, foi preservado.
- **Reprocessamento.** A Bronze usa `availableNow` e checkpoint próprio. Apagar apenas o checkpoint pode duplicar arquivos já ingeridos. A segunda aplicação imediata do mesmo `MERGE` deve alterar zero linhas.

## Resultados de 2025

![Terremotos por mês em 2025. Julho registrou 4.159 eventos, seguido de agosto com 3.056.](docs/terremotos-mensais.svg)

Julho concentrou **413 dos 2.128 eventos de magnitude 5 ou superior** do ano, cerca de 19,4%. Foi também o mês da maior magnitude registrada no recorte, 8,8.

| Grupo regional do USGS | Terremotos | Magnitude ≥ 5 |
|---|---:|---:|
| Russia | 4.094 | 508 |
| Indonesia | 1.431 | 144 |
| Japan | 1.074 | 127 |

**Limites da análise.** A região corresponde ao trecho final de `place` e pode representar um país, uma área marítima ou outra descrição geográfica. A cobertura da rede de instrumentos influencia a quantidade de registros. O ranking não mede risco geológico.

## Dashboard e relatório

O [dashboard do Databricks](dashboards/pleno.lvdash.json) tem três páginas. A primeira acompanha a frequência mensal e os eventos de magnitude 5 ou superior. A segunda compara as faixas de magnitude e as dez regiões com mais eventos desse porte. A terceira confere os totais da Silver e das três Gold.

Para explorar os dados sem acesso ao workspace, baixe e abra [`docs/index.html`](docs/index.html) no navegador. O relatório funciona offline. Alterne a magnitude mínima entre 2,5 e 5,0 para comparar a frequência mensal e os cinco grupos regionais com mais registros. O [aplicativo Streamlit](app.py) inclui filtros de mês e magnitude, mapa de epicentros e exportação em CSV. O mapa-base pode exigir conexão com a internet.

## Como reproduzir

**Execução local.** Use Python 3.12 e Node.js 22 para executar os mesmos testes da [integração contínua](.github/workflows/qualidade.yml). Os quatro arquivos Parquet necessários já estão no repositório.

```bash
git clone https://github.com/rzamonari/lakehouse-sismico.git
cd lakehouse-sismico
python -m pip install -r requirements.txt
python -m scripts.auditar
python -m unittest discover -s tests -v
node tests/relatorio.cjs
python -m streamlit run app.py --server.address localhost
```

No Windows, após instalar as dependências, também é possível iniciar o painel com [Visualizar.cmd](Visualizar.cmd).

**Execução no Databricks Free Edition.** Use a CLI com suporte a bundles, compute serverless e acesso ao Unity Catalog. A identidade do Job precisa criar os objetos ou ter permissões equivalentes nos destinos existentes.

1. Em **Workspace → Create → Git folder**, clone o repositório e selecione `main`. Na raiz do clone local, substitua o endereço abaixo pelo do workspace e autentique-se via OAuth.

   ```bash
   databricks auth login --host https://SEU-WORKSPACE --profile lakehouse
   ```

2. Valide e implante o bundle. O dashboard procura o warehouse `Serverless Starter Warehouse`. Para usar outro, defina a variável de ambiente `BUNDLE_VAR_warehouse_id` com o ID correspondente.

   ```bash
   databricks bundle validate -p lakehouse
   databricks bundle deploy -p lakehouse
   databricks bundle summary -p lakehouse
   ```

3. Execute a primeira carga. O Job `lakehouse-sismico` encadeia Bronze, Silver e Gold. Cada tarefa aguarda o sucesso da anterior. Pela interface, use **Jobs & Pipelines → lakehouse-sismico → Run now**.

   ```bash
   databricks bundle run -p lakehouse pipeline --params fonte=usgs,ano=2025,extrair=sim,exportar=nao
   ```

4. Para reprocessar uma landing completa sem consultar a API, use `extrair=nao`. O parâmetro `exportar=sim` substitui os diretórios anuais de exportação no volume `gold.portfolio`.

   ```bash
   databricks bundle run -p lakehouse pipeline --params fonte=usgs,ano=2025,extrair=nao,exportar=sim
   ```

5. Após a conclusão do Job, baixe o recorte de 2025, confira os dados e regenere o relatório. O download usa o perfil `lakehouse`.

   ```bash
   python -m scripts.baixar
   python -m scripts.auditar
   python -m scripts.relatorio
   ```

O parâmetro `ano` limita a ingestão. A Silver e a Gold consideram todos os anos ingeridos. O dashboard e a auditoria local usam 2025. Para consultar o painel, o leitor precisa de acesso ao warehouse e de `USE CATALOG`, `USE SCHEMA` e `SELECT` nos objetos consultados, incluindo `silver.eventos` na página de reconciliação.

## Estrutura do repositório

```text
lakehouse-sismico/
├── databricks.yml                 # Job e dashboard
├── notebooks/
│   ├── coleta.py                  # Cliente USGS e validação das respostas
│   ├── bronze.py                  # Volumes, Auto Loader e reconciliação
│   ├── silver.py                  # Contrato, qualidade e MERGE
│   └── gold.py                    # Agregações e exportação
├── dashboards/
│   └── pleno.lvdash.json          # Painel nativo do Databricks
├── docs/
│   ├── index.html                 # Relatório interativo
│   ├── terremotos-mensais.svg     # Frequência mensal em 2025
│   └── VALIDACAO.md               # Evidências e critérios de qualidade
├── snapshot/                      # Quatro Parquet e manifesto SHA-256
├── scripts/                       # Download, auditoria e geração dos painéis
├── tests/                         # Testes Python e JavaScript
├── .github/workflows/qualidade.yml
├── consultas.sql                  # Indicadores e histórico Delta
├── app.py                         # Streamlit
├── Visualizar.cmd                 # Inicialização no Windows
└── requirements.txt               # Dependências do ambiente local
```

## Fontes e atribuição

- **Dados sísmicos** — [U.S. Geological Survey, Earthquake Catalog](https://earthquake.usgs.gov/earthquakes/search/).
- **Consulta e contagem** — [USGS FDSN Event Web Service](https://earthquake.usgs.gov/fdsnws/event/1/).
- **Formato dos eventos** — [Especificação GeoJSON do USGS](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php).

## Autor

[Ricardo Zamonari](https://github.com/rzamonari)
