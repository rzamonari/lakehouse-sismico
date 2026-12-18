# Databricks notebook source
dbutils.widgets.text("fonte", "sgs1")
dbutils.widgets.text("ano", "2025")
fonte = dbutils.widgets.get("fonte")
ano = int(dbutils.widgets.get("ano"))
cat = {"sgs1": "pleno_cambio", "usgs": "pleno_sismos"}[fonte]
bronze = f"{cat}.bronze.{fonte}_raw"
silver = f"{cat}.silver.{'cotacoes' if fonte == 'sgs1' else 'eventos'}"
sql = spark.sql
sql("SET TIME ZONE 'UTC'")

if fonte == "sgs1":
    modelos = [
        ("cambio_trimestral", "Quanto custaria comprar US$ 10 mil por dia publicado no trimestre?",
         "year(dia) ano, quarter(dia) trimestre", "avg(valor) media, sum(valor)*10000 custo_brl"),
        ("cambio_mensal", "Em quais meses o dólar custou mais em média?",
         "trunc(dia,'MM') mes", "avg(valor) media, min(valor) minimo, max(valor) maximo"),
        ("cambio_por_faixa", "Quantos dias ficaram em cada faixa de R$ 0,25?",
         "year(dia) ano, floor(valor*4)/4 piso_brl", "avg(valor) media")]
else:
    modelos = [
        ("terremotos_por_mes", "Como evoluíram frequência e intensidade mensal?",
         "trunc(ocorrido_em,'MM') mes", "avg(magnitude) media, max(magnitude) maior, count_if(magnitude >= 5) m5_ou_mais"),
        ("terremotos_por_magnitude", "Como se distribuem as magnitudes desde 2,5?",
         "year(ocorrido_em) ano, floor(magnitude) grau", "max(magnitude) maior"),
        ("terremotos_por_regiao", "Onde houve mais terremotos M5+ segundo o texto place?",
         """year(ocorrido_em) ano, coalesce(trim(element_at(split(localidade,','),-1)),'Sem local') regiao""",
         "count_if(magnitude >= 5) m5_ou_mais, max(magnitude) maior, avg(profundidade) profundidade_media")]

n = sql(f"SELECT count(*) FROM {silver}").first()[0]
for nome, pergunta, dimensoes, medidas in modelos:
    tabela = f"{cat}.gold.{nome}"
    sql(f"""CREATE OR REPLACE TABLE {tabela} USING DELTA COMMENT '{pergunta}'
            AS SELECT {dimensoes}, count(*) quantidade, {medidas}
            FROM {silver} GROUP BY ALL""")
    soma = sql(f"SELECT sum(quantidade) FROM {tabela}").first()[0]
    print(tabela, soma, "Silver", n)
    if soma != n:
        raise ValueError(pergunta)

# Exportação explícita para o portfólio, separada do checkpoint e da landing.
dbutils.widgets.dropdown("exportar", "nao", ["nao", "sim"])
if dbutils.widgets.get("exportar") == "sim":
    sql(f"CREATE VOLUME IF NOT EXISTS {cat}.gold.portfolio")
    data = "dia" if fonte == "sgs1" else "ocorrido_em"
    for tabela in [silver] + [f"{cat}.gold.{m[0]}" for m in modelos]:
        df = spark.table(tabela)
        filtro = f"year({data})" if tabela == silver else ("ano" if "ano" in df.columns else "year(mes)")
        destino = f"/Volumes/{cat}/gold/portfolio/{ano}/{tabela.split('.')[-1]}"
        (df.where(f"{filtro} = {ano}").drop("arquivo").coalesce(1)
         .write.mode("overwrite").parquet(destino))
