"""Relatório independente de rede, derivado exclusivamente do snapshot auditado."""

import json
from pathlib import Path
from scripts.auditar import auditar, ROOT

PAGINA = ROOT.parent / "docs/index.html"


def render():
    d = auditar()
    mensal = d["terremotos_por_mes"].sort_values("mes")
    if mensal.mes.dt.month.tolist()!=list(range(1,13)):
        raise ValueError("Faltam meses")
    linhas = [ [int(x.quantidade),int(x.m5_ou_mais),float(x.maior)] for x in mensal.itertuples()]
    dados = dict(
        m=linhas,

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
