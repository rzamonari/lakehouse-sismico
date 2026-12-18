import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from notebooks.coleta import baixar, executar, janela


class Coleta(unittest.TestCase):
    def test_calendario(self):
        self.assertEqual(janela(2024, 2)[1].day, 29)
        self.assertEqual(str(janela(2025, 12)[1]), "2025-12-31")

    @patch("notebooks.coleta.obter")
    def test_count_divergente(self, obter):
        evento = {"properties":{"time":1735689600000}}
        obj = {"type":"FeatureCollection","metadata":{"count":1},"features":[evento]}
        obter.side_effect = [json.dumps({"count":2,"maxAllowed":20000}), json.dumps(obj)]
        with self.assertRaisesRegex(ValueError,"API=2"):
            baixar(Mock(),"usgs",*janela(2025,1))

    @patch("notebooks.coleta.obter")
    def test_replay(self, obter):
        def responder(http,url,p):
            from datetime import datetime,timezone
            ts=int(datetime.fromisoformat(p["starttime"]).replace(tzinfo=timezone.utc).timestamp()*1000)
            if url.endswith("/count"):
                return b'{"count":1,"maxAllowed":20000}'
            return json.dumps({"type":"FeatureCollection","metadata":{"count":1},"features":[{"properties":{"time":ts}}]}).encode()
        obter.side_effect=responder
        with tempfile.TemporaryDirectory() as d:
            a=executar(d,"usgs",2025,True)
            self.assertEqual(len(a),12)
            self.assertEqual(a,executar(d,"usgs",2025,True))
            f=Path(next(iter(a)))
            f.write_bytes(f.read_bytes().replace(b'"time":',b'"mag": 3, "time":'))
            with self.assertRaises(ValueError):
                executar(d,"usgs",2025,False)
