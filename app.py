"""Portfólio analítico local, sem conexão com o Databricks."""

import streamlit as st
from scripts.auditar import auditar

st.set_page_config(page_title="Lakehouse Sísmico | 2025", layout="wide")
st.markdown(
    """<style>.block-container{max-width:1450px;padding-top:3rem}
[data-testid="stMetric"]{border-top:3px solid #129483;padding:12px 0}
[data-testid="stMetricValue"]{font-weight:650}</style>""",
    unsafe_allow_html=True,
)
dados = auditar()
st.sidebar.caption("PLENO   /   LAKEHOUSE")
tema = st.sidebar.radio("Explorar", ["Terremotos", "Auditoria"])
st.sidebar.divider()
meses = "Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez".split()


def br(x, n=0):
    return f"{x:,.{n}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def indicadores(*itens):
    for col, (nome, valor) in zip(st.columns(len(itens)), itens):
        col.metric(nome, valor)


def tabela(df, nome):
    st.dataframe(df, hide_index=True, width="stretch")
    st.download_button(
        "Baixar CSV",
        df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        nome + ".csv",
        "text/csv",
    )


if tema == "Auditoria":
    st.title("Conferência das camadas")
    st.success(
        "Integridade dos quatro arquivos confirmada. Todos os grupos e medidas da Gold conferem com a Silver."
    )
    st.dataframe(
        [
            {
                "Tabela": k,
                "Camada": "Silver" if k == "eventos" else "Gold",
                "Linhas": len(v),
                "Registros representados": int(v.quantidade.sum())
                if "quantidade" in v
                else len(v),
            }
            for k, v in dados.items()
        ],
        hide_index=True,
        width="stretch",
    )
    st.caption(
        "Cada agregação representa o mesmo universo. Não some contagens de tabelas diferentes."
    )
    nome = st.selectbox("Inspecionar tabela", list(dados))
    tabela(dados[nome], nome)
    st.stop()

inicio, fim = st.sidebar.select_slider(
    "Período de 2025", options=meses, value=("Jan", "Dez")
)
st.sidebar.caption(
    "Recorte histórico • Unity Catalog\n\nOs filtros recalculam os indicadores sobre a Silver exportada. Abra Auditoria para consultar as Gold integrais."
)


def filtrar(df, col):
    return (
        df[df[col].dt.month.between(meses.index(inicio) + 1, meses.index(fim) + 1)]
        .sort_values(col)
        .copy()
    )


st.caption("USGS    /    CATÁLOGO DE EVENTOS    •    2025")
st.title("Atividade sísmica")
e = filtrar(dados["eventos"], "ocorrido_em")
corte = st.sidebar.slider("Magnitude mínima", 2.5, 9.0, 2.5, 0.1)
e = e[e.magnitude >= corte].copy()
if e.empty:
    st.info(
        "Nenhum evento no recorte. Reduza a magnitude mínima ou amplie o período."
    )
    st.stop()
indicadores(
    ("Terremotos", br(len(e))),
    ("Magnitude ≥ 5", br((e.magnitude >= 5).sum())),
    ("Maior magnitude", br(e.magnitude.max(), 1)),
    ("Profundidade mediana", br(e.profundidade.median(), 1) + " km"),
)
t1, t2, t3 = st.tabs(["Frequência", "Epicentros", "Eventos"])
with t1:
    a, b = st.columns(2)
    a.subheader("Eventos por mês")
    a.bar_chart(
        e.ocorrido_em.dt.strftime("%m").value_counts().sort_index(), color="#117f78"
    )
    b.subheader("Magnitude por grau inteiro")
    b.bar_chart(
        e.magnitude.astype(int).value_counts().sort_index(), color="#527db7"
    )
    st.caption(
        "O primeiro grau começa no corte de magnitude selecionado. Datas em UTC."
    )
with t2:
    st.map(e[["latitude", "longitude"]], zoom=1, size=10000, color="#e86a43")
    st.caption(
        "O mapa-base requer internet. A densidade de registros depende da cobertura instrumental e não mede risco."
    )
    st.bar_chart(
        e.localidade.str.split(",").str[-1].str.strip().value_counts().head(10),
        horizontal=True,
    )
with t3:
    tabela(e.sort_values("magnitude", ascending=False), "terremotos")

