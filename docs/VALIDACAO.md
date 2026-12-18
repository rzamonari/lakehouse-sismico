# Validação do Lakehouse Sísmico

## Evidência do recorte USGS de 2025

| Controle | Resultado |
|---|---:|
| Arquivos mensais da carga original | 12 |
| Itens API, landing e Bronze | 29.336 |
| Registros fora do escopo | 243 |
| Terremotos Silver | 29.093 |
| Linhas alteradas no segundo MERGE da execução original | 0 |
| Grupos por mês / magnitude / região | 12 / 7 / 293 |
| Soma de quantidade em cada Gold | 29.093 |

A Bronze preservou 232 explosões de mineração, 4 explosões, 4 outros eventos, 2 deslizamentos e 1 erupção vulcânica que ficaram fora da Silver. Uma reclassificação explícita mais recente pode remover um evento da Silver. Ausência na API não implica exclusão.

## Critérios de qualidade

O Job falha se encontrar chaves inválidas ou duplicadas no arquivo, versão ausente, coordenadas fora de faixa, data futura, magnitude inválida ou profundidade ausente ou não finita. Profundidades negativas podem ser válidas e foram preservadas. A menor observada foi −3,42 km. A região é uma aproximação pelo trecho final de place. O primeiro grupo inteiro de magnitude começa em 2,5.

O histórico Delta pode ser consultado em [consultas.sql](../consultas.sql). O segundo MERGE reaplica as mesmas revisões e deve alterar zero linhas. Os totais iniciais da API e os resultados do MERGE são evidências da execução original, não medições produzidas pela auditoria local.

## Reprodução

O comando `python -m scripts.auditar` verifica os hashes dos quatro Parquet, chaves, escopo e ano. Recalcula os grupos, incluindo contagens M5+, máximos e médias. O teste de redistribuição de contagens demonstra que uma diferença entre meses é detectada mesmo quando o total geral coincide.

Para editar o dashboard, altere scripts/painel.py e execute `python -m scripts.painel`. Para atualizar o relatório, execute `python -m scripts.relatorio`. O teste JavaScript simula os controles. A apresentação visual deve ser verificada no navegador.
