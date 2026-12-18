import json
import unittest

from scripts.painel import ARQ, montar
from scripts.relatorio import GRAFICO, PAGINA, grafico, render


class Publicacao(unittest.TestCase):
    def test_dashboard(self):
        d = json.loads(ARQ.read_text(encoding="utf8"))
        self.assertEqual(d, montar())
        self.assertEqual(len(d["pages"]), 3)
        datasets = {x["name"] for x in d["datasets"]}
        self.assertEqual(len(datasets), 5)
        for pagina in d["pages"]:
            for item in pagina["layout"][1:]:
                q = item["widget"]["queries"][0]["query"]
                self.assertIn(q["datasetName"], datasets)

    def test_html_atualizado(self):
        self.assertEqual(PAGINA.read_text(encoding="utf8"), render())

    def test_grafico_mensal(self):
        self.assertEqual(GRAFICO.read_text(encoding="utf8"), grafico())
