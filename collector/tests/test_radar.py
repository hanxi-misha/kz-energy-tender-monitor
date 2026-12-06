"""Offline tests: python -m unittest discover -s tests"""
import json, sys, tempfile, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import radar


class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = tempfile.mkdtemp()
        cls.out = radar.main(["--fixtures", str(HERE / "fixtures"), "--db", f"{d}/t.sqlite", "--out", f"{d}/r.json"])
        cls.by_title = {i["title"]: i for i in cls.out["items"]}

    def has(self, frag):
        return [i for i in self.out["items"] if frag in (i["title"] or "")]

    def test_keeps_real_signals(self):
        self.assertTrue(self.has("ПГУ мощностью 1000 МВт"))
        self.assertTrue(self.has("газопоршневой электростанции"))
        self.assertTrue(self.has("ТЭЦ-1 имени Б.Оразбаева"))
        self.assertTrue(self.has("запущена первая газовая турбина"))

    def test_drops_noise(self):
        for frag in ["Камаз", "Пиломатериал", "наддува", "бензиновый генератор", "маневренных колес", "автотранспортную"]:
            self.assertFalse(self.has(frag), frag)

    def test_links_and_categories(self):
        t = self.has("Система водоснабжения")[0]
        self.assertEqual((t["link"], t["category"]), ("p:turk", "epc"))
        self.assertEqual(self.has("ТЭЦ-1 имени")[0]["category"], "study")
        self.assertEqual(self.has("климатического")[0]["category"], "svc")
        self.assertEqual(self.has("газопоршневой")[0]["link"], "lead:emba_gpu")

    def test_link_rule_on_auction_title(self):
        # a made-up title, used only to exercise the alias rule
        rules = radar.Rules(radar.json.loads((HERE.parent / "config.json").read_text("utf-8")),
                            radar.json.loads((HERE.parent / "targets.json").read_text("utf-8")))
        it = {"title": "Аукцион по маневренной генерации, Шымкент, 500 МВт", "org": "KOREM", "source": "korem.kz"}
        self.assertEqual(rules.link(it), "p:shy500")

    def test_dedup_same_notice(self):
        self.assertEqual(len(self.has("Масло газотурбинное")), 1)

    def test_boilerplate_removed(self):
        self.assertFalse(self.has("Внимание!"))


if __name__ == "__main__":
    unittest.main()
