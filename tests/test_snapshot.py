import unittest
from streamlit.testing.v1 import AppTest
from scripts.auditar import auditar, verificar, ROOT


class Snapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = auditar()

    def test_integridade(self):
        self.assertEqual(len(self.d), 8)
        self.assertTrue((self.d["eventos"].profundidade < 0).any())

    def test_grupos_trocados_preservando_total(self):
        d = self.d.copy()
        t = d["cambio_mensal"] = d["cambio_mensal"].copy()
        t.loc[0, "quantidade"] += 1
        t.loc[1, "quantidade"] -= 1
        with self.assertRaises(AssertionError):
            verificar(d)

    def test_chave_duplicada(self):
        d = self.d.copy()
        e = d["eventos"] = d["eventos"].copy()
        e.loc[0, "id"] = e.loc[1, "id"]
        with self.assertRaises(ValueError):
            verificar(d)

    def test_painel(self):
        app = AppTest.from_file(str(ROOT.parent / "app.py"), default_timeout=45).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[3].value, "252")
        app.select_slider[0].set_range("Jan", "Jan").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[3].value, "22")
        app.radio[0].set_value("Terremotos").run()
        self.assertFalse(app.exception)
        app.slider[0].set_value(9.0).run()
        self.assertTrue(app.info)
        app.radio[0].set_value("Auditoria").run()
        self.assertFalse(app.exception)
        self.assertTrue(app.success)
