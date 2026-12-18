"""Relatório independente de rede, derivado exclusivamente do snapshot auditado."""

import json
from html import escape
from pathlib import Path
from scripts.auditar import auditar, ROOT

PAGINA = ROOT.parent / "docs/index.html"
GRAFICO = PAGINA.with_name("terremotos-mensais.svg")


def grafico():
    mensal = auditar()["terremotos_por_mes"].sort_values("mes")
    meses = "Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez".split()
    valores = mensal.quantidade.tolist()
    pico = max(valores)
    partes = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 330" role="img">',
        "<title>Terremotos por mês em 2025, com magnitude a partir de 2,5</title>",
        '<rect width="960" height="330" rx="12" fill="#101c2b"/>',
        '<g font-family="Arial,sans-serif" fill="#edf5ff">',
        '<text x="30" y="40" font-size="23" font-weight="bold">Terremotos por mês</text>',
        '<text x="930" y="39" text-anchor="end" font-size="16" fill="#b4c8df">USGS  /  2025  ·  M ≥ 2,5</text>',
        '<path d="M30 270H930 M30 185H930 M30 100H930" stroke="#304256"/>',
        '<g text-anchor="middle" font-size="16">',
    ]
    for i, (mes, valor) in enumerate(zip(meses, valores, strict=True)):
        x = 67 + 75 * i
        altura = round(valor * 170 / pico)
        cor = "#5ce1ba" if valor == pico else "#609bd8"
        rotulo = f"{valor:,}".replace(",", ".")
        partes.extend(
            [
                f'<rect x="{x - 22}" y="{270 - altura}" width="44" height="{altura}" rx="4" fill="{cor}"/>',
                f'<text x="{x}" y="{258 - altura}" font-weight="bold">{rotulo}</text>',
                f'<text x="{x}" y="299" fill="#c3d6ee">{mes}</text>',
            ]
        )
    return "\n".join(partes + ["</g></g></svg>", ""])


def render():
    d = auditar()
    mensal = d["terremotos_por_mes"].sort_values("mes")
    if mensal.mes.dt.month.tolist() != list(range(1, 13)):
        raise ValueError("Faltam meses")
    linhas = [
        [int(x.quantidade), int(x.m5_ou_mais), float(x.maior)]
        for x in mensal.itertuples()
    ]
    dados = dict(
        m=linhas,
        regioes=[
            [
                [escape(str(r.regiao)), int(getattr(r, coluna))]
                for r in d["terremotos_por_regiao"]
                .sort_values([coluna, "regiao"], ascending=[False, True])
                .head(5)
                .itertuples()
            ]
            for coluna in ("quantidade", "m5_ou_mais")
        ],
        data=json.loads((ROOT / "manifest.json").read_text())["auditado_utc"][:10],
        tabelas=[
            [k, len(v), int(v.quantidade.sum()) if "quantidade" in v else len(v)]
            for k, v in d.items()
        ],
    )
    return (
        Path(__file__)
        .with_name("relatorio.html")
        .read_text(encoding="utf8")
        .replace("__DADOS__", json.dumps(dados, allow_nan=False))
    )


if __name__ == "__main__":
    PAGINA.parent.mkdir(exist_ok=True)
    PAGINA.write_text(render(), encoding="utf8")
    GRAFICO.write_text(grafico(), encoding="utf8")
