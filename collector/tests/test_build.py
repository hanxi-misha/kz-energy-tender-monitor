"""Client builds must contain only the client's own sectors."""
import json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import build_sites


class ClientBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.sectors = build_sites.sectors()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def check(self, tid):
        d = build_sites.build(tid, self.out)
        t = json.loads((ROOT / "tenants" / f"{tid}.json").read_text("utf-8"))
        own = set(t["sectors"])
        keys = {self.sectors[s]["site_key"] for s in own}
        files = {p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file()}
        self.assertNotIn("radar.json", files)
        self.assertEqual({f for f in files if f.startswith("sec/")}, {f"sec/{k}.js" for k in keys})
        self.assertTrue({f for f in files if f.startswith("data/")} <= {f"data/{s}.json" for s in own})
        self.assertTrue({f for f in files if f.startswith("feeds/")} <= {f"feeds/{s}.xml" for s in own})
        page = (d / "index.html").read_text("utf-8")
        self.assertEqual(set(build_sites.SEC_TAG.findall(page)), keys)
        titles = set()
        for f in (d / "data").glob("*.json"):
            items = json.loads(f.read_text("utf-8"))["items"]
            self.assertEqual({i["sector"] for i in items} - own, set())
            titles |= {i["title"] for i in items}
        zh = json.loads((d / "i18n" / "titles_zh.json").read_text("utf-8"))
        self.assertTrue(set(zh) <= titles)
        return d, own

    def test_every_tenant_builds_cleanly(self):
        for f in sorted((ROOT / "tenants").glob("*.json")):
            with self.subTest(tenant=f.stem):
                self.check(f.stem)

    def test_single_sector_client_has_no_other_sector_content(self):
        d, own = self.check("client-grid")
        blob = "\n".join(p.read_text("utf-8") for p in d.rglob("*") if p.suffix in (".html", ".js", ".json", ".xml"))
        for marker in ["PGU Turkestan", "KIOGE-2026", "каротаж", "ГИС (каротаж)", "测井", "燃机", "sec:gas", 'id="v-overview"']:
            self.assertNotIn(marker, blob, marker)

    def test_logging_client_has_no_grid_or_gas_content(self):
        d, _ = self.check("client-logging")
        blob = "\n".join(p.read_text("utf-8") for p in d.rglob("*") if p.suffix in (".html", ".js", ".json", ".xml"))
        for marker in ["PGU Turkestan", "储能", "Накопители", "KEGOC", "燃机", "sec:gas"]:
            self.assertNotIn(marker, blob, marker)

    def test_unknown_tenant_is_refused(self):
        with self.assertRaises(SystemExit):
            build_sites.build("no-such-client", self.out)


if __name__ == "__main__":
    unittest.main()
