SELECT regiao, m5_ou_mais, maior FROM pleno_sismos.gold.terremotos_por_regiao
WHERE ano=2025 ORDER BY m5_ou_mais DESC, maior DESC LIMIT 10;

SELECT grau, quantidade, round(100*quantidade/sum(quantidade) OVER (),2) AS percentual
FROM pleno_sismos.gold.terremotos_por_magnitude WHERE ano=2025 ORDER BY grau;

DESCRIBE HISTORY pleno_sismos.silver.eventos;
SELECT * FROM pleno_sismos.gold.terremotos_por_mes ORDER BY mes;
SELECT count(*) FROM pleno_sismos.silver.eventos VERSION AS OF 0;