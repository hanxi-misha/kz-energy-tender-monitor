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
        cls.cfg = radar.load_config()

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
        rules = radar.Rules(radar.load_config(),
                            radar.json.loads((HERE.parent / "targets.json").read_text("utf-8")))
        it = {"title": "Аукцион по маневренной генерации, Шымкент, 500 МВт", "org": "KOREM", "source": "korem.kz"}
        self.assertEqual(rules.link(it), "p:shy500")

    def test_dedup_same_notice(self):
        self.assertEqual(len(self.has("Масло газотурбинное")), 1)

    def test_gas_items_stay_in_gas_sector(self):
        for frag in ["ПГУ мощностью 1000 МВт", "газопоршневой электростанции", "Масло газотурбинное"]:
            self.assertEqual(self.has(frag)[0]["sector"], "gas_turbine", frag)

    def test_logging_keeps_oilfield_services(self):
        for frag in ["промысловому каротажу", "геофизических и гидродинамических", "участке Тайсойган",
                     "геолого-технологических исследований (ГТИ)", "ГКМ Рожковское", "ПГИС на месторождении"]:
            got = self.has(frag)
            self.assertTrue(got, frag)
            self.assertEqual(got[0]["sector"], "well_logging", frag)

    def test_logging_drops_mining_water_and_noise(self):
        for frag in ["тест без дат", "РПП-12", "карьера Долинное", "Подъемник каротажный", "Тряпки", "сейсморазведочных данных"]:
            self.assertFalse(self.has(frag), frag)

    def test_logging_categories_and_tizilim_fields(self):
        it = self.has("промысловому каротажу")[0]
        self.assertEqual((it["category"], it["source"], it["ref"]), ("integrated", "tizilim.gov.kz", "2026.ОК-45050"))
        self.assertEqual((it["date"], it["deadline"]), ("2026-11-23", "2026-12-22"))
        self.assertEqual(self.has("ГТИ")[0]["category"], "mudlog")
        self.assertEqual(self.has("гидродинамических")[0]["category"], "welltest")
        self.assertEqual(self.has("Рожковское")[0]["category"], "cased")
        # two notices of one buyer with the same title are merged and counted
        self.assertEqual(self.has("гидродинамических")[0]["repeats"], 1)

    def test_feed_keeps_new_open_logging_tenders(self):
        import tempfile, xml.etree.ElementTree as ET
        from datetime import datetime, timezone
        now = datetime(2026, 12, 8, 6, 0, tzinfo=timezone.utc)
        base = {"sector": "well_logging", "is_new": True, "status": "Опубликован", "deadline": "2026-12-20",
                "first_seen": "2026-12-08T06:00:00+00:00", "date": "2026-12-07", "url": "https://tizilim.gov.kz/",
                "org": "ТОО «Тест»", "amount_kzt": 5e7, "category": "cased", "ref": "2026.ОК-1", "source": "tizilim.gov.kz"}
        items = [dict(base, key="a", title="Открытая <перфорация> & ГИС"),
                 dict(base, key="b", title="Закрыта", deadline="2026-12-01"),
                 dict(base, key="c", title="Старая", is_new=False),
                 dict(base, key="d", title="Газ", sector="gas_turbine")]
        with tempfile.TemporaryDirectory() as d:
            radar.write_feeds(self.cfg, items, Path(d), now)
            log = ET.parse(Path(d) / "well_logging.xml").getroot()
            self.assertEqual([i.findtext("title") for i in log.iter("item")], ["Открытая <перфорация> & ГИС"])
            self.assertIn("№ 2026.ОК-1", log.find(".//item/description").text)
            gas = ET.parse(Path(d) / "gas_turbine.xml").getroot()
            self.assertEqual([i.findtext("guid") for i in gas.iter("item")], ["d"])

    def test_grid_sector_keeps_storage_and_automation(self):
        want = {"системы накопления электроэнергии (BESS)": "bess", "АСУ ТП подстанции 500 кВ": "subauto",
                "РЗА и ПА на ПС 110 кВ": "protect", "SCADA/EMS Национального диспетчерского": "ems",
                "Внедрение АСКУЭ": "metering"}
        for frag, cat in want.items():
            got = self.has(frag)
            self.assertTrue(got, frag)
            self.assertEqual((got[0]["sector"], got[0]["category"]), ("storage_grid", cat), frag)

    def test_grid_single_core_term_is_enough(self):
        cfg = radar.load_config()
        g = radar.Rules(cfg, json.loads((HERE.parent / "targets.json").read_text("utf-8")), "storage_grid")
        for title, org in [("Услуги по техническому обслуживанию систем SCADA", "ТОО \"Урал Ойл энд Газ\""),
                           ("Ревизия устройств релейной защиты, электроавтоматики вторичных цепей, электроизмерений (РЗиА) Карагайлинской ОФ", "ТОО \"Корпорация Казахмыс\""),
                           ("Батареи аккумуляторные ( среди ТП)", "Акционерное общество \"Казахстанская компания по управлению электрическими сетями\" (KEGOC)")]:
            it = {"title": title, "org": org, "source": "zakup.gov.kz", "key": "x", "amount_kzt": 2265140}
            s, _ = g.score(it)
            self.assertTrue(g.passes(it, s), title)

    def test_grid_storage_projects_and_metering(self):
        want = {"солнечной электростанции мощностью 10 МВт с системой накопления": "bess",
                "Поставка счетчиков электрической энергии": "metering",
                "Гибридная энергоустановка для автономного": "res"}
        for frag, cat in want.items():
            got = self.has(frag)
            self.assertTrue(got, frag)
            self.assertEqual((got[0]["sector"], got[0]["category"]), ("storage_grid", cat), frag)
        self.assertTrue(self.has("СЭС мощностью 67.2 кВт"))
        for frag in ["Светильники уличного освещения", "Солнечный водонагреватель", "Услуги СЭС (Вокзал)", "Медосмотр СЭС", "Расходомер-счетчик"]:
            self.assertFalse(self.has(frag), frag)

    def test_grid_batteries_only_from_power_buyers(self):
        g = radar.Rules(radar.load_config(), json.loads((HERE.parent / "targets.json").read_text("utf-8")), "storage_grid")
        for title, org in [("2026-255-198 Аккумуляторные батареи (12V200Ah)", "АО \"Кселл\""),
                           ("Аккумуляторная батарея 6 СТ 190 для ОТО ПЧ", "ГУ \"Департамент по чрезвычайным ситуациям\""),
                           ("Аккумуляторная батарея свинцовая стартерная 6СТ -190", "АО \"Астана-Энергия\"")]:
            it = {"title": title, "org": org, "source": "zakup.gov.kz", "key": "x", "amount_kzt": 5000000}
            s, _ = g.score(it)
            self.assertFalse(g.passes(it, s), title)

    def test_grid_sector_drops_car_batteries_office_ups_and_pipelines(self):
        for frag in ["для автомобиля", "ИБП для офисных", "магистрального нефтепровода", "Услуги по обучению", "передаче данных GPRS"]:
            self.assertFalse(self.has(frag), frag)

    def test_sector_files_hold_one_sector_each(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            radar.write_sector_files(self.cfg, self.out, Path(d))
            for name in self.cfg["sectors"]:
                part = json.loads((Path(d) / f"{name}.json").read_text("utf-8"))
                self.assertEqual(part["sector"], name)
                self.assertTrue(part["items"], name)
                self.assertEqual({i["sector"] for i in part["items"]}, {name})
                self.assertEqual(part["count"], len(part["items"]))

    def test_every_sector_file_is_complete(self):
        for name, sc in self.cfg["sectors"].items():
            for k in ("site_key", "labels", "feed", "min_score", "queries", "terms", "categories"):
                self.assertIn(k, sc, f"{name}: {k}")
            self.assertEqual(set(sc["labels"]), {"zh", "ru", "en"}, name)

    def test_failed_source_keeps_previous_items(self):
        import tempfile, argparse
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "radar.json"
            out.write_text(json.dumps(self.out, ensure_ascii=False), "utf-8")
            before = {i["key"] for i in self.out["items"] if i["source"] == "zakup.gov.kz"}
            real = radar.SOURCES["zakup"]
            def broken(*a, **k):
                raise RuntimeError("fetch failed: name resolution")
            radar.SOURCES["zakup"] = broken
            try:
                args = argparse.Namespace(fixtures=str(HERE / "fixtures"), db=str(Path(d) / "t.sqlite"),
                                          out=str(out), days=None, limit=1000, only=None)
                res = radar.run(args)
            finally:
                radar.SOURCES["zakup"] = real
            after = {i["key"] for i in res["items"] if i["source"] == "zakup.gov.kz"}
            self.assertTrue(before)
            self.assertEqual(before, after)
            self.assertTrue(any(e.startswith("zakup:") for e in res["errors"]))
            self.assertTrue(any("previous run" in e for e in res["errors"]))
            self.assertFalse(any("_rep" in i for i in res["items"]))

    def test_samruk_portal_notices_are_collected(self):
        got = self.has("газовый каротаж в разведочных")
        self.assertTrue(got)
        self.assertEqual((got[0]["sector"], got[0]["source"]), ("well_logging", "zakup.sk.kz"))
        scada = self.has("Услуги по техническому обслуживанию систем SCADA")
        self.assertTrue(scada)
        self.assertEqual(scada[0]["sector"], "storage_grid")
        self.assertFalse(self.has("мойке автотранспорта"))

    def test_same_notice_from_two_sources_is_kept_once_with_buyer(self):
        mirror = {"key": "zakup:3:1", "title": "x", "org": "АО KEGOC", "source": "zakup.gov.kz"}
        portal = {"key": "zakup:3:1", "title": "x", "org": "", "source": "zakup.sk.kz"}
        carried = {"key": "zakup:3:1", "title": "old", "org": "", "source": "zakup.sk.kz", "_rep": 0}
        out = radar.dedupe([mirror, portal, carried])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["org"], "АО KEGOC")
        self.assertEqual(out[0]["title"], "x")

    def test_caspy_grid_dispatch_tender_collected(self):
        got = self.has("системы диспетчерского и технологического управления")
        self.assertTrue(got)
        it = got[0]
        self.assertEqual((it["sector"], it["source"], it["ref"]), ("storage_grid", "ccx.kz", "CASPY.2026.ОК-50748"))
        self.assertEqual((it["org"], it["amount_kzt"], it["deadline"]), ("АО Батыс транзит", 84966000.0, "2026-12-29"))
        self.assertFalse(self.has("Бензин АИ-92"))
        self.assertFalse(self.has("Аренда офиса"))

    def test_boilerplate_removed(self):
        self.assertFalse(self.has("Внимание!"))


if __name__ == "__main__":
    unittest.main()
