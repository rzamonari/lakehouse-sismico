# Lakehouse Sísmico | Pleno 2025

Quais meses concentraram mais terremotos e onde ocorreram mais eventos de magnitude 5 ou superior? O projeto acompanha o catálogo mundial do [USGS](https://earthquake.usgs.gov/fdsnws/event/1/) desde a coleta até as consultas analíticas no Databricks.

**Em julho de 2025 ocorreram 4.159 terremotos no recorte, dos quais 413 tiveram magnitude pelo menos 5.** A frequência observada depende da cobertura instrumental e não mede risco geológico.

[Relatório interativo](docs/index.html) · [Validação](docs/VALIDACAO.md) · [Consultas SQL](consultas.sql) · [Bundle](databricks.yml)

## Explorar sem Databricks

Baixe e abra `docs/index.html` no navegador para alternar o corte de magnitude. O relatório funciona offline. Para explorar os epicentros, selecionar meses e baixar os registros em CSV, use o Streamlit com Python 3.12. O mapa-base pode exigir internet.

```bash
python -m pip install -r requirements.txt
python -m scripts.auditar
python -m streamlit run app.py --server.address localhost
```

No Windows, após instalar as dependências, também é possível abrir `Visualizar.cmd`.

## Arquitetura

```mermaid
flowchart LR
    A[USGS query e count] --> B[Landing mensal]
    B --> C[Auto Loader]
    C --> D[Bronze Delta]
    D --> E[Silver Delta]
    E --> F[Gold mensal]
    E --> G[Gold por magnitude]
    E --> H[Gold por região]
```

O Unity Catalog gerencia as tabelas Delta e volumes no catálogo **pleno_sismos**. O Job executa os arquivos de [notebooks/](notebooks/). Os notebooks originais das aulas permanecem na raiz como referência e não fazem parte desse Job.

| Etapa | Grão e decisão |
|---|---|
| [Coleta](notebooks/coleta.py) | 12 meses UTC completos, magnitude mínima 2,5. Compara /count, limite da API, metadata.count e tamanho de features. |
| [Bronze](notebooks/bronze.py) | Um arquivo bruto por linha em bronze.usgs_raw. Auto Loader binaryFile com availableNow e checkpoint por ano. Confere caminho, quantidade e SHA-256. |
| [Silver](notebooks/silver.py) | Uma revisão vigente por id em silver.eventos. Extrai propriedades e coordenadas, ordena por updated e seleciona earthquake. MERGE aceita apenas versões mais novas. |
| [Gold](notebooks/gold.py) | Tabelas terremotos_por_mes, terremotos_por_magnitude e terremotos_por_regiao. A soma das quantidades de cada tabela deve coincidir com a Silver. |

O volume bronze.landing conserva o GeoJSON original. O hash dos itens evita uma nova gravação quando muda apenas o horário de geração da resposta. Uma revisão gera novo arquivo. O checkpoint fica em bronze.checkpoints. Não remova o checkpoint isoladamente. A Silver e a Gold consideram todos os anos ingeridos. O painel e a exportação local usam 2025.

## Executar no Databricks Free Edition

1. Em Workspace → Create → Git folder, clone `https://github.com/rzamonari/lakehouse-sismico.git` e selecione main.
2. Use uma identidade com acesso ao compute serverless e permissão para criar o catálogo, schemas, volumes e tabelas ou privilégios equivalentes nos destinos existentes. O dashboard procura o SQL Warehouse Serverless Starter Warehouse. Para outro warehouse, informe o ID em BUNDLE_VAR_warehouse_id.
3. Na raiz do clone local, autentique a CLI via OAuth e implante o bundle **lakehouse-sismico**.

```bash
databricks auth login --host https://SEU-WORKSPACE --profile lakehouse
databricks bundle validate -p lakehouse
databricks bundle deploy -p lakehouse
databricks bundle run -p lakehouse pipeline --params fonte=usgs,ano=2025,extrair=sim,exportar=nao
databricks bundle summary -p lakehouse
```

Pela interface, abra Jobs & Pipelines → lakehouse-sismico → Run now. Para montar o fluxo manualmente, use os notebooks bronze → silver → gold da pasta notebooks, compute serverless e dependência de sucesso entre etapas. Mantenha coleta.py ao lado da Bronze. A opção extrair=nao reaproveita uma landing completa. Evite execuções concorrentes que escrevam nas mesmas tabelas.

O dashboard tem três páginas de atividade, perfil e reconciliação. O leitor precisa de acesso ao warehouse, USE CATALOG, USE SCHEMA e SELECT nos objetos consultados. A reconciliação lê também silver.eventos.

## Atualizar o recorte local e testar

Para renovar o recorte, execute o Job com exportar=sim. Isso substitui os diretórios anuais de exportação no volume gold.portfolio. Após o sucesso do Job, execute os comandos abaixo. O download usa o perfil lakehouse. O último teste requer Node.js.

```bash
python -m scripts.baixar
python -m scripts.auditar
python -m scripts.relatorio
python -m unittest discover -s tests
node tests/relatorio.cjs
```

Os quatro arquivos Parquet em [snapshot/](snapshot/) são suficientes para uso local. A auditoria recalcula as três Gold a partir da Silver e confere o manifesto. Ao trocar de recorte, revise os números documentados e os testes de regressão de 2025. O GitHub Actions executa os testes sem credenciais do Databricks.

Referência didática: [Lakehouse Sísmico — Empregadados](https://ckoliveiraa.github.io/lakehouse-sismico/).
