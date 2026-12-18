"""Audita o recorte fixo do portfólio sem acesso ao workspace."""

from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import sys
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1] / "snapshot"
TABELAS = [
    "cotacoes",
    "eventos",
    "cambio_mensal",
    "cambio_trimestral",
    "cambio_por_faixa",
    "terremotos_por_mes",
    "terremotos_por_magnitude",
    "terremotos_por_regiao",
]


def ler(pasta=ROOT):
    dados = {}
    for nome in TABELAS:
        frame = pd.read_parquet(pasta / (nome + ".parquet"))
        for col in ("dia", "mes", "ocorrido_em", "versao"):
            if col in frame:
                frame[col] = pd.to_datetime(frame[col], utc=True).dt.tz_localize(None)
        for col in ("valor", "media", "custo_brl", "minimo", "maximo", "piso_brl"):
            if col in frame:
                frame[col] = frame[col].astype(float)
        dados[nome] = frame
    return dados


def exigir(ok, motivo):
    if not ok:
        raise ValueError(motivo)


def verificar(d):
    c, e = d["cotacoes"].copy(), d["eventos"].copy()
    for df, key, tempo in [(c, "dia", "dia"), (e, "id", "ocorrido_em")]:
        exigir(len(df) > 0 and df[key].is_unique and df[key].notna().all(), key)
        exigir(df[tempo].dt.year.eq(2025).all() and df.versao.notna().all(), tempo)
    exigir((c.valor > 0).all() and np.isfinite(c.valor).all(), "valor")
    exigir(e.tipo.eq("earthquake").all() and e.magnitude.ge(2.5).all(), "escopo")
    exigir(
        e.latitude.abs().le(90).all() and e.longitude.abs().le(180).all(), "coordenadas"
    )
    exigir(np.isfinite(e[["magnitude", "profundidade"]]).all().all(), "medidas")
    exigir(e.id.str.strip().ne("").all(), "id vazio")
    c["mes"] = c.dia.dt.to_period("M").dt.to_timestamp()
    c["trimestre"] = c.dia.dt.quarter
    c["piso_brl"] = np.floor(c.valor * 4) / 4
    e["mes"] = e.ocorrido_em.dt.to_period("M").dt.to_timestamp()
    e["regiao"] = e.localidade.str.split(",").str[-1].str.strip().fillna("Sem local")
    e["grau"] = np.floor(e.magnitude).astype(int)
    e["forte"] = e.magnitude >= 5

    def comparar(nome, frame, chave, **medidas):
        esperado = frame.groupby(chave, as_index=False).agg(
            quantidade=(chave, "size"), **medidas
        )
        obtido = d[nome]
        if "ano" in obtido:
            exigir(obtido.ano.eq(2025).all(), nome)
            obtido = obtido.drop(columns="ano")
        exigir(set(obtido.columns) == set(esperado.columns), nome)
        pd.testing.assert_frame_equal(
            esperado,
            obtido[esperado.columns].sort_values(chave).reset_index(drop=True),
            check_dtype=False,
            check_exact=False,
            rtol=1e-10,
            atol=1e-8,
            obj=nome,
        )

    comparar(
        "cambio_mensal",
        c,
        "mes",
        media=("valor", "mean"),
        minimo=("valor", "min"),
        maximo=("valor", "max"),
    )
    comparar(
        "cambio_trimestral",
        c,
        "trimestre",
        media=("valor", "mean"),
        custo_brl=("valor", lambda x: x.sum() * 10000),
    )
    comparar("cambio_por_faixa", c, "piso_brl", media=("valor", "mean"))
    comparar(
        "terremotos_por_mes",
        e,
        "mes",
        media=("magnitude", "mean"),
        maior=("magnitude", "max"),
        m5_ou_mais=("forte", "sum"),
    )
    comparar(
        "terremotos_por_regiao",
        e,
        "regiao",
        maior=("magnitude", "max"),
        m5_ou_mais=("forte", "sum"),
        profundidade_media=("profundidade", "mean"),
    )
    comparar("terremotos_por_magnitude", e, "grau", maior=("magnitude", "max"))


def auditar(pasta=ROOT, gerar=False):
    d = ler(pasta)
    verificar(d)
    arquivos = {
        nome: {
            "linhas": len(df),
            "sha256": hashlib.sha256(
                (pasta / (nome + ".parquet")).read_bytes()
            ).hexdigest(),
        }
        for nome, df in d.items()
    }
    manifesto = pasta / "manifest.json"
    if gerar:
        manifesto.write_text(
            json.dumps(
                dict(
                    ano=2025,
                    origem="Unity Catalog (SGS 1 e USGS)",
                    auditado_utc=datetime.now(timezone.utc).isoformat(),
                    tabelas=arquivos,
                ),
                indent=2,
            ),
            encoding="utf8",
        )
    exigir(
        json.loads(manifesto.read_text(encoding="utf8"))["tabelas"] == arquivos,
        "Hash ou contagem divergente",
    )
    return d


if __name__ == "__main__":
    dados = auditar(gerar="--gerar" in sys.argv)
    print({nome: len(df) for nome, df in dados.items()})
    print("Silver e seis Gold reconciliadas por grupo e medida.")
