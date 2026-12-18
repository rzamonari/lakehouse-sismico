# Evidências e limites do Pleno

## O que foi conferido

O Job de 2025 foi reexecutado para cada fonte com extrair=nao e exportar=sim. A mesma landing alimentou Bronze, Silver e Gold. A exportação foi auditada em pandas a partir dos Parquet. A página de reconciliação do Databricks consulta as tabelas Delta atuais. Resultados locais permanecem fixos até a próxima exportação.

| Controle | Câmbio | Terremotos |
|---|---:|---:|
| Itens na Bronze da carga inicial | 252 | 29.336 |
| Excluídos por escopo | 0 | 243 |
| Registros Silver | 252 | 29.093 |
| Linhas alteradas na reaplicação imediata do MERGE | 0 | 0 |
| Violações de qualidade na execução inicial | 0 | 0 |
| Grupos das três Gold | 12 + 4 + 4 | 12 + 7 + 293 |
| Diferenças de grupos ou medidas na auditoria | 0 | 0 |

Os controles de carga inicial vêm dos logs de execução. A cópia local começa na Silver e não contém a Bronze. Para reproduzir a conciliação da API, executar o Job com extrair=sim. Revisões posteriores podem mudar os totais. O SGS não oferece total independente neste endpoint. O USGS permite comparar com /count.

## Estimativa da próxima cotação

Dados ordenados por dia publicado. Para cada uma das 64 cotações do quarto trimestre de 2025, o cálculo usa apenas dias anteriores. A primeira previsão pode usar setembro. Após observar um dia, seu valor pode entrar na estimativa do seguinte. Não houve ajuste de hiperparâmetros ou treinamento de modelo.

| Método | Erro absoluto médio (R$/US$) | Raiz do erro quadrático médio (R$/US$) |
|---|---:|---:|
| Última observação | 0,02363 | 0,03149 |
| Média dos 5 dias anteriores | 0,03765 | 0,04843 |
| Média dos 20 dias anteriores | 0,05482 | 0,07235 |

Para uma compra de US$ 10 mil, o primeiro método apresentou diferença absoluta média de R$ 236,34 entre estimativa e valor observado. Isso mede incerteza de orçamento. Não representa lucro ou economia. Um único trimestre e uma série histórica possivelmente revisada são insuficientes para generalizar o desempenho.

## Referência e escolhas

O [repositório Cyber Risk Lakehouse](https://github.com/Nayanearaujo/cyber-risk-lakehouse) e o [relatório publicado](https://nayanearaujo.github.io/cyber-risk-lakehouse/) inspiraram a separação entre decisão, validação técnica e limitações.

| Dimensão | Referência | Pleno |
|---|---|---|
| Decisão | Priorizar vulnerabilidades | Planejar caixa para compras em dólar |
| Orquestração | Oito tarefas do domínio de risco | Três tarefas reutilizadas por fonte, execução parametrizada |
| Visualização | Dashboard nativo e relatório com imagens | Dashboard nativo, HTML com cálculos locais e Streamlit com mapa |
| Avaliação temporal | Classificação com MLflow, ablação e calibração | Três regras históricas comparadas por MAE e RMSE |
| Evidências | Capturas de execução e histórico | Logs do workspace, oito arquivos com hashes e auditoria automatizada |
| Publicação | GitHub Pages público | HTML pronto para Pages, sem publicação externa |

As duas APIs do Pleno são públicas e não exigem chave. A classificação de vulnerabilidades não tem alvo equivalente neste estudo. O projeto não implementa MLflow, registro de modelos, monitoramento de drift ou intervalos de confiança. O estudo sísmico não estima risco geológico.

## Reprodução

Na raiz, instalar requirements.txt com Python 3.12. Executar `python -m scripts.auditar`, `python -m unittest discover -s tests` e `node tests/relatorio.cjs`. O teste JavaScript usa controles simulados, sem inspeção visual de navegador. Os testes locais não substituem o deploy. Para editar as consultas, alterar scripts/painel.py e regenerar com `python -m scripts.painel`. Para atualizar o HTML, alterar scripts/relatorio.html ou scripts/relatorio.py e executar `python -m scripts.relatorio`.

O bundle foi validado e implantado. As oito consultas foram executadas e retornaram 12, 4, 4, 4, 12, 12, 4 e 4 linhas respectivamente, sem medidas nulas. Esta verificação confirma o retorno SQL. Renderização, compartilhamento e permissões de outros usuários devem ser verificados no workspace de destino.
