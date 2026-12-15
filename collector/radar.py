#!/usr/bin/env python3
"""Kazakhstan energy tender radar (one engine, many sectors).

Collects procurement notices and news from:
  * zakup.gov.kz  - unified procurement platform public API (state procurement,
                    Samruk-Kazyna, Mitwork, quasi-state EPZ) - no login needed
  * tizilim.gov.kz- subsoil users' procurement register, public API (private
                    oil and gas operators buy here since 2025-07-01)
  * korem.kz      - auction operator news (flexible-capacity auctions)
  * gov.kz        - Ministry of Energy and regional akimat press releases

Each sector is one file in sectors/<id>.json (keyword rules, categories, feed
and site labels); config.json holds the shared sources. Each item is scored
against the rules of every sector and kept under the sector where it scores best (if it passes that sector's
threshold). It is tagged with a sector-specific category, linked to a tracked
project or plant (targets.json, gas sector), stored in SQLite for
de-duplication and first-seen dates, and written to the website as one file per
sector (site/data/<sector>.json, site/feeds/<sector>.xml) plus radar.json with
everything (owner site only; per-client builds copy only their sectors).

Standard library only. Python 3.9+.

  python radar.py                       # live run
  python radar.py --fixtures tests/fixtures   # offline run on saved samples
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
UA = "Mozilla/5.0 (compatible; kz-energy-radar/1.0; +https://github.com/)"
RU_MONTHS = {m: i + 1 for i, m in enumerate(
    "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split())}


# --------------------------------------------------------------------------- config
def load_config(folder: Path = HERE) -> dict:
    """config.json (shared sources) + every sectors/*.json, ordered by "order"."""
    cfg = json.loads((folder / "config.json").read_text("utf-8"))
    files = sorted((folder / "sectors").glob("*.json"))
    secs = [json.loads(f.read_text("utf-8")) for f in files]
    for sc, f in zip(secs, files):
        if sc.get("id") != f.stem:
            raise ValueError(f"{f.name}: id must equal the file name")
    secs.sort(key=lambda x: (x.get("order", 99), x["id"]))
    cfg["sectors"] = {sc["id"]: sc for sc in secs if sc.get("enabled", True)}
    return cfg


# --------------------------------------------------------------------------- http
def fetch(url: str, *, as_json: bool = False, tries: int = 3, pause: float = 0.6, post: dict | None = None):
    last = None
    for i in range(tries):
        try:
            headers = {"User-Agent": UA,
                       "Accept": "application/json" if as_json else "text/html,*/*",
                       "Accept-Language": "ru,en;q=0.8"}
            data = None
            if post is not None:
                data = json.dumps(post).encode("utf-8")
                headers["Content-Type"] = "application/json"
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read().decode("utf-8", "replace")
            time.sleep(pause)
            return json.loads(body) if as_json else body
        except Exception as e:  # network errors, 5xx, bad json
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"fetch failed: {url}: {last}")


# --------------------------------------------------------------------------- sources
def src_zakup(cfg: dict, since: datetime, fixtures: Path | None) -> list[dict]:
    c = cfg["sources"]["zakup"]
    rows: dict[str, dict] = {}

    def pages(q: str):
        if fixtures:
            yield json.loads((fixtures / "zakup_announcements.json").read_text("utf-8"))
            return
        for p in range(c["max_pages"]):
            qs = urllib.parse.urlencode({"limit": c["page_size"], "offset": p * c["page_size"], "q": q})
            data = fetch(f'{c["base"]}?{qs}', as_json=True)
            yield data
            res = data.get("results") or []
            oldest = min((parse_iso(r.get("publish_date")) for r in res if r.get("publish_date")), default=None)
            if not data.get("next") or (oldest and oldest < since):
                break

    for q in (["fixture"] if fixtures else sector_queries(cfg, "zakup")):
        for data in pages(q):
            for r in data.get("results") or []:
                # some old notices carry no dates at all: they cannot be placed in the window, skip them
                pd = parse_iso(r.get("publish_date")) or parse_iso(r.get("offer_start_date")) or parse_iso(r.get("offer_end_date"))
                if not pd or pd < since:
                    continue
                sysid = str(r.get("system_id") or "")
                key = f'zakup:{sysid}:{r.get("announcement_number") or r.get("id")}'
                item = {
                    "key": key,
                    "source": "zakup.gov.kz",
                    "system": c["systems"].get(sysid, sysid),
                    "title": clean(r.get("name")),
                    "org": clean(r.get("organizer_name")),
                    "date": pd.date().isoformat() if pd else None,
                    "open_date": day(r.get("offer_start_date")),
                    "deadline": day(r.get("offer_end_date")),
                    "amount_kzt": r.get("total_price"),
                    "method": r.get("purchase_method_name"),
                    "status": r.get("status_name"),
                    "url": f'{c["web"]}{r.get("id")}',
                }
                # the platform lists one notice several times (re-runs, amendments): keep the newest record
                old = rows.get(key)
                if not old or (r.get("id") or 0) > old["_id"]:
                    item["_id"] = r.get("id") or 0
                    rows[key] = item
    out = list(rows.values())
    for o in out:
        o.pop("_id", None)
    return out


def src_korem(cfg: dict, since: datetime, fixtures: Path | None) -> list[dict]:
    c = cfg["sources"]["korem"]
    years = sorted({since.year, datetime.now(timezone.utc).year})
    pages = ([(fixtures / "korem_ru.html").read_text("utf-8")] if fixtures
             else [fetch(c["url"].format(year=y)) for y in years])
    out = []
    card = re.compile(r'<time[^>]*datetime="(\d{4}-\d{2}-\d{2})"[^>]*>.*?<a[^>]*href="([^"]+/news/novosti/\d+)"[^>]*>\s*<h3[^>]*>(.*?)</h3>', re.S)
    for page in pages:
        for d, href, title in card.findall(page):
            dt = datetime.fromisoformat(d).replace(tzinfo=timezone.utc)
            if dt < since:
                continue
            out.append({"key": "korem:" + href.rsplit("/", 1)[-1], "source": "korem.kz", "system": "KOREM",
                        "title": clean(title), "org": "АО «KOREM»", "date": d, "deadline": None,
                        "amount_kzt": None, "method": None, "status": None, "url": href})
    return out


def src_govkz(cfg: dict, since: datetime, fixtures: Path | None) -> list[dict]:
    c = cfg["sources"]["govkz"]
    out = []
    li = re.compile(r"<li\b.*?</li>", re.S)
    date_re = re.compile(r"<p[^>]*>\s*(\d{1,2}) ([а-я]+) (\d{4})\s*</p>")
    link_re = re.compile(r'<a[^>]*title="([^"]+)"[^>]*href="(/org/([\w-]+)/press/news/details/(\d+)[^"]*)"')
    orgs = ["energo"] if fixtures else c["orgs"]
    for org in orgs:
        try:
            page = ((fixtures / "govkz_energo.html").read_text("utf-8") if fixtures
                    else fetch(c["url"].format(org=org)))
        except RuntimeError as e:
            print(f"  ! gov.kz/{org}: {e}", file=sys.stderr)
            continue
        for block in li.findall(page):
            m, d = link_re.search(block), date_re.search(block)
            if not m:
                continue
            dt = None
            if d and d.group(2) in RU_MONTHS:
                dt = datetime(int(d.group(3)), RU_MONTHS[d.group(2)], int(d.group(1)), tzinfo=timezone.utc)
            if dt and dt < since:
                continue
            out.append({"key": f"govkz:{m.group(4)}", "source": "gov.kz", "system": f"gov.kz/{m.group(3)}",
                        "title": clean(m.group(1)), "org": m.group(3), "date": dt.date().isoformat() if dt else None,
                        "deadline": None, "amount_kzt": None, "method": None, "status": None,
                        "url": "https://www.gov.kz" + html.unescape(m.group(2))})
    return out


def src_tizilim(cfg: dict, since: datetime, fixtures: Path | None) -> list[dict]:
    c = cfg["sources"]["tizilim"]
    rows: dict[str, dict] = {}
    for q in (["fixture"] if fixtures else sector_queries(cfg, "tizilim")):
        for p in range(1, c["max_pages"] + 1):
            if fixtures:
                data = json.loads((fixtures / "tizilim_tenders.json").read_text("utf-8"))
            else:
                qs = urllib.parse.urlencode({"per_page": c["per_page"], "page": p, "search": q})
                data = fetch(f'{c["base"]}?{qs}', as_json=True)
            res = data.get("data") or []
            for r in res:
                start = parse_tz(r.get("start_date"))
                if start and start < since:
                    continue
                end = parse_tz(r.get("end_date"))
                num = str(r.get("number") or "")
                amt = r.get("amount")
                rows["tizilim:" + num] = {
                    "key": "tizilim:" + num,
                    "source": "tizilim.gov.kz",
                    "system": "Реестр ТРУ недропользователей",
                    "title": clean(r.get("name_ru") or r.get("name_kz")),
                    "org": clean((r.get("customer") or {}).get("name_ru")),
                    "date": start.date().isoformat() if start else None,
                    "open_date": start.date().isoformat() if start else None,
                    "deadline": end.date().isoformat() if end else None,
                    "amount_kzt": float(amt) if amt not in (None, "") else None,
                    "method": (r.get("type") or {}).get("name_ru"),
                    "status": (r.get("status") or {}).get("name_ru"),
                    "ref": num,
                    "url": c["web"],
                }
            meta = data.get("meta") or {}
            if fixtures or p >= (meta.get("last_page") or 1):
                break
            # results come newest first: stop paging once a page is older than the window
            if res and all((parse_tz(r.get("start_date")) or since) < since for r in res):
                break
    return list(rows.values())


SK_METHOD = {"OT": "Открытый тендер", "OTP": "Открытый тендер с понижением", "CP": "Запрос ценовых предложений",
             "CPP": "Запрос ценовых предложений с понижением", "OI": "Из одного источника"}
SK_STATUS = {"PUBLISHED": "Опубликовано", "ACCEPTANCE": "Приём заявок", "COMPLETED": "Завершено", "CANCELED": "Отменено"}


def verified_samruk(since):
    """Public detail pages checked separately. Never replace a newer live result."""
    data = json.loads((HERE / "samruk_verified.json").read_text("utf-8"))
    return [dict(row, key="zakup:3:" + row["ref"], source="zakup.sk.kz",
                 system="Самрук-Казына", date=row["open_date"])
            for row in data if row["open_date"] >= since.date().isoformat()]


def src_zaksk(cfg: dict, since: datetime, fixtures: Path | None) -> list[dict]:
    """Samruk-Kazyna portal: the public notice list its home page reads, newest first.
    No keyword search here: we page through the newest notices and filter locally."""
    c = cfg["sources"]["zaksk"]
    rows: dict[str, dict] = {}
    for p in range(c["max_pages"]):
        if fixtures:
            res = json.loads((fixtures / "zaksk_adverts.json").read_text("utf-8"))
        else:
            qs = urllib.parse.urlencode({"size": c["page_size"], "page": p, "sort": "lastModifiedDate,desc"})
            res = fetch(f'{c["base"]}?{qs}', as_json=True, post={}, tries=1, pause=1.5)
            if isinstance(res, dict):  # a paged envelope instead of a bare list
                res = res.get("content")
            if not isinstance(res, list) or (not p and not res):
                raise ValueError("empty or invalid Samruk page")
        for r in res:
            start = parse_iso(r.get("acceptanceBeginDateTime"))
            end = parse_iso(r.get("acceptanceEndDateTime"))
            ref = date = start or end
            if not date or (end or start) < since:
                continue
            num = str(r.get("number") or r.get("id") or "")
            key = "zakup:3:" + num  # same key as the group's notices mirrored on zakup.gov.kz
            rows[key] = {
                "key": key,
                "source": "zakup.sk.kz",
                "system": "Самрук-Казына",
                "title": clean(r.get("nameRu") or r.get("nameKk")),
                "org": "",
                "date": ref.date().isoformat(),
                "opens_at": start.isoformat() if start else None,
                "closes_at": end.isoformat() if end else None,
                "open_date": start.date().isoformat() if start else None,
                "deadline": end.date().isoformat() if end else None,
                "amount_kzt": r.get("sumTruNoNds"),
                "method": SK_METHOD.get(r.get("tenderType"), r.get("tenderType")),
                "status": SK_STATUS.get(r.get("advertStatus"), r.get("advertStatus")),
                "ref": num,
                "url": c["web"] + "(popup:item/" + str(r.get("id") or num) + "/advert)",
            }
        if fixtures or not res:
            break
        # newest first: stop once a whole page is older than the window
        if all(((parse_iso(r.get("acceptanceEndDateTime")) or parse_iso(r.get("acceptanceBeginDateTime")) or since) < since) for r in res):
            break
    return list(rows.values())


CCX_ITEM = re.compile(r'class="corporate-procurement-container-list-item"')
CCX_FIELD = re.compile(r'item-title">\s*([^<]+?)\s*</span>\s*<span[^>]*item-value">\s*([^<]*?)\s*</span>', re.S)


def parse_ccx(page: str) -> list[dict]:
    """Records of the public CCX corporate procurement list (server-rendered HTML)."""
    out = []
    for block in CCX_ITEM.split(page)[1:]:
        num = re.search(r'header-headline">\s*<span>\s*([^<]+?)\s*</span>', block)
        title = re.search(r'header-title">\s*([^<]+?)\s*</span>', block)
        if not (num and title):
            continue
        rec = {"number": html.unescape(num.group(1)), "title": html.unescape(title.group(1))}
        rec.update({html.unescape(k): html.unescape(v) for k, v in CCX_FIELD.findall(block)})
        out.append(rec)
    return out


def ccx_date(s: str | None) -> datetime | None:
    m = re.match(r"(\d\d)\.(\d\d)\.(\d{4})(?:\s+(\d\d):(\d\d))?", s or "")
    if not m:
        return None
    d, mo, y, hh, mm = m.groups()
    return datetime(int(y), int(mo), int(d), int(hh or 0), int(mm or 0), tzinfo=timezone(timedelta(hours=5)))


def src_caspy(cfg: dict, since: datetime, fixtures: Path | None) -> list[dict]:
    """Caspy Tender via the public CCX list, newest first; filtered locally by sector rules."""
    c = cfg["sources"]["caspy"]
    rows: dict[str, dict] = {}
    for p in range(c["max_pages"]):
        if fixtures:
            page = (fixtures / "ccx_procurement.html").read_text("utf-8")
        else:
            qs = urllib.parse.urlencode({"offset": p * c["page_size"], "status": "", "trade_type": "", "organization_like": "",
                                         "start_from": "", "start_to": "", "min_total": "", "max_total": "",
                                         "sort_by": "id", "sort_dir": "desc", "limit": c["page_size"], "lang": "ru"})
            page = fetch(f'{c["base"]}?{qs}')
        recs = parse_ccx(page)
        if not recs and p == 0 and not fixtures:
            # say what came back instead of failing silently (a challenge page, an empty list...)
            t = re.search(r"<title>\s*([^<]*)", page or "", re.I)
            hint = "records" if "corporate-procurement-container-list-item" in (page or "") else "no record markup"
            raise RuntimeError(f"no notices parsed ({len(page or '')} bytes, title {t.group(1).strip()[:60] if t else '?'!r}, {hint})")
        oldest = None
        if not fixtures:
            print(f"    caspy page {p}: {len(recs)} notices", file=sys.stderr)
        for r in recs:
            start, end = ccx_date(r.get("Начало приёма заявок")), ccx_date(r.get("Окончание приёма заявок"))
            if not (start or end) and p == 0 and r is recs[0] and not fixtures:
                raise RuntimeError(f"unexpected field names (page not in Russian?): {list(r)[:6]}")
            ref = start or end
            if not ref:
                continue
            oldest = ref if oldest is None or ref < oldest else oldest
            if (end or start) < since:
                continue
            num = re.sub(r"\s*\(.*?\)\s*$", "", r["number"]).strip()
            amt = re.sub(r"[^\d,.]", "", r.get("Сумма закупки") or "").replace(",", ".")
            org = clean(r.get("Организация-создатель"))
            rows[num] = {
                "key": "caspy:" + num,
                "source": "ccx.kz",
                "system": "Caspy Tender",
                "title": clean(r["title"]),
                "org": org,
                "date": ref.date().isoformat(),
                "open_date": start.date().isoformat() if start else None,
                "deadline": end.date().isoformat() if end else None,
                "amount_kzt": float(amt) if amt else None,
                "method": r.get("Форма проведения закупки"),
                "status": r.get("Статус"),
                "ref": num,
                # the list has no per-notice page; this opens the buyer's notices on the public list
                "url": f'{c["base"]}?' + urllib.parse.urlencode({"organization_like": org, "sort_by": "id", "sort_dir": "desc", "limit": 50, "lang": "ru"}),
            }
        if fixtures or not recs or (oldest and oldest < since):
            break
    return list(rows.values())


def sector_queries(cfg: dict, source: str) -> list[str]:
    seen = []
    for sc in cfg["sectors"].values():
        for q in sc.get("queries", {}).get(source, []):
            if q not in seen:
                seen.append(q)
    return seen


SOURCES = {"zakup": src_zakup, "zaksk": src_zaksk, "caspy": src_caspy, "tizilim": src_tizilim, "korem": src_korem, "govkz": src_govkz}
SOURCE_HOST = {"zakup": "zakup.gov.kz", "zaksk": "zakup.sk.kz", "caspy": "ccx.kz", "tizilim": "tizilim.gov.kz", "korem": "korem.kz", "govkz": "gov.kz"}
DERIVED = ("score", "why", "link", "sector", "category", "first_seen", "is_new", "repeats")


def dedupe(items: list[dict]) -> list[dict]:
    """One notice can arrive twice (zakup.gov.kz mirror, the group portal, a carried copy):
    keep a fresh record over a carried one, and the buyer name if only one copy has it."""
    by_key: dict[str, dict] = {}
    for it in items:
        old = by_key.get(it["key"])
        if old is None:
            by_key[it["key"]] = it
            continue
        keep, other = (old, it) if ("_rep" in it and "_rep" not in old) else (it, old)
        if not keep.get("org") and other.get("org"):
            keep["org"] = other["org"]
        by_key[it["key"]] = keep
    return list(by_key.values())


def carry_forward(previous: Path, failed: list[str], since: datetime) -> list[dict]:
    """A source that failed outright this run keeps its items from the last run
    (still inside the window), so a network hiccup does not empty the site."""
    if not failed or not previous.exists():
        return []
    try:
        old = json.loads(previous.read_text("utf-8")).get("items", [])
    except (OSError, ValueError):
        return []
    hosts = {SOURCE_HOST[n] for n in failed}
    cut = since.date().isoformat()
    out = []
    for it in old:
        if it.get("source") in hosts and (it.get("date") or "") >= cut:
            raw = {k: v for k, v in it.items() if k not in DERIVED}
            raw["_rep"] = it.get("repeats", 0)
            out.append(raw)
    return out


# --------------------------------------------------------------------------- scoring / linking
def clean(s):
    if s is None:
        return None
    s = html.unescape(re.sub(r"<[^>]+>", " ", str(s)))
    # Samruk-Kazyna notices start with a boilerplate legal warning: drop it
    s = re.sub(r"Внимание!.*?(закупок\.|выбора поставщика\.|источника\(ов\)\.)\s*/?\s*", "", s, flags=re.S)
    return re.sub(r"\s+", " ", s).strip(" /")


def day(s):
    d = parse_iso(s)
    return d.date().isoformat() if d else None


def parse_tz(s):
    """tizilim dates look like '2026-11-23 08:00:00+05'."""
    if not s:
        return None
    s = str(s).strip()
    if re.search(r"[+-]\d{2}$", s):
        s += ":00"
    return parse_iso(s.replace(" ", "T", 1))


def parse_iso(s):
    if not s:
        return None
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    # a date without a zone would break comparisons for the whole source: read it as Almaty time
    return d if d.tzinfo else d.replace(tzinfo=timezone(timedelta(hours=5)))


NEWS_SOURCES = {"gov.kz", "korem.kz"}


class Rules:
    """Keyword rules of one sector (sectors/<name>.json)."""

    def __init__(self, cfg: dict, targets: dict, sector: str = "gas_turbine"):
        sc = cfg["sectors"][sector]
        t = sc["terms"]
        self.sector = sector
        self.strong = [(re.compile(k, re.I), v) for k, v in t["strong"].items()]
        self.news_strong = [(re.compile(k, re.I), v) for k, v in t.get("news_strong", {}).items()]
        self.neg = [(re.compile(k, re.I), v) for k, v in t["negative"].items()]
        self.context = re.compile(t["context"], re.I)
        self.energy_org = re.compile(t["energy_org"])
        self.org_weight = t.get("energy_org_weight", 2)
        self.neg_org = re.compile(t["negative_org"], re.I) if t.get("negative_org") else None
        self.cats = [(k, re.compile(v, re.I)) for k, v in sc["categories"].items()]
        self.targets = ([(k, re.compile(p, re.I)) for k, ps in targets.items() if not k.startswith("_") for p in ps]
                        if sector == "gas_turbine" else [])
        self.min_score = sc["min_score"]
        self.require = re.compile(t["require"], re.I)
        self.require_news = re.compile(t["require_news"], re.I) if t.get("require_news") else None
        # title term that counts only for certain buyers, e.g. batteries bought by a grid company
        self.require_with_org = [(re.compile(a, re.I), re.compile(o)) for a, o in t.get("require_with_org", [])]

    def is_news(self, it: dict) -> bool:
        return it["source"] in NEWS_SOURCES

    def score(self, it: dict) -> tuple[int, list[str]]:
        text = f'{it["title"] or ""}'
        why, s = [], 0
        strong = self.news_strong if (self.is_news(it) and self.news_strong) else self.strong
        for rx, w in strong:
            if rx.search(text):
                s += w
                why.append(rx.pattern)
        # ПГУ / ГТУ are also abbreviations for unrelated things (e.g. truck parts):
        # count them only with a power-sector context word or an energy organiser
        if self.sector == "gas_turbine" and re.search(r"\b(ПГУ|ГТУ)\b", text) and not (
                self.context.search(text) or self.energy_org.search(it["org"] or "")):
            s -= 3
        if self.energy_org.search(it["org"] or ""):
            s += self.org_weight
            why.append("org")
        if self.neg_org and self.neg_org.search(it["org"] or ""):
            s -= 8
        for rx, w in self.neg:
            if rx.search(text):
                s += w
        amt = it.get("amount_kzt") or 0
        if amt >= 1_000_000_000:
            s += 2
        elif amt and amt < 2_000_000 and it["source"] in ("zakup.gov.kz", "tizilim.gov.kz"):
            s -= 1
        return s, why

    def passes(self, it: dict, score: int) -> bool:
        if score < self.min_score:
            return False
        title = it["title"] or ""
        if self.require.search(title):
            return True
        if any(ta.search(title) and og.search(it["org"] or "") for ta, og in self.require_with_org):
            return True
        return bool(self.is_news(it) and self.require_news and self.require_news.search(title))

    def category(self, it: dict) -> str:
        if it["source"] == "korem.kz" and self.sector == "gas_turbine":
            return "auction"
        for k, rx in self.cats:
            if rx.search(it["title"] or ""):
                return k
        return "news" if self.is_news(it) else "other"

    def link(self, it: dict) -> str | None:
        text = f'{it["title"] or ""} | {it["org"] or ""}'
        for k, rx in self.targets:
            if rx.search(text):
                return k
        return None


# --------------------------------------------------------------------------- store
def open_db(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.execute("""create table if not exists items(
        key text primary key, first_seen text, last_seen text, data text)""")
    return db


def upsert(db, it: dict, now: str) -> str:
    row = db.execute("select first_seen from items where key=?", (it["key"],)).fetchone()
    first = row[0] if row else now
    db.execute("insert or replace into items values (?,?,?,?)", (it["key"], first, now, json.dumps(it, ensure_ascii=False)))
    return first


def merge_repeats(items: list[dict]) -> list[dict]:
    """Buyers often re-announce the same purchase (failed rounds, single-source
    follow-ups). Keep the newest notice per buyer + title and count the others."""
    groups: dict[tuple, list[dict]] = {}
    for it in items:
        k = (re.sub(r"\W+", " ", (it["title"] or "").lower()).strip()[:160], (it["org"] or "").lower())
        groups.setdefault(k, []).append(it)
    out = []
    for g in groups.values():
        g.sort(key=lambda x: x["date"] or "", reverse=True)
        head = dict(g[0])
        head["repeats"] = len(g) - 1
        head["first_seen"] = min(x["first_seen"] for x in g)
        out.append(head)
    return out


# --------------------------------------------------------------------------- main
def run(args) -> dict:
    cfg = load_config()
    targets = json.loads((HERE / "targets.json").read_text("utf-8"))
    sectors = [Rules(cfg, targets, name) for name in cfg["sectors"]]
    fixtures = Path(args.fixtures) if args.fixtures else None
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=args.days or cfg["lookback_days"])
    if fixtures:
        since = datetime(2019, 1, 1, tzinfo=timezone.utc)

    collected, errors, failed = [], [], []
    for name, fn in SOURCES.items():
        # offline tests exercise every parser, including sources switched off for live runs
        if (not cfg["sources"][name]["enabled"] and not fixtures) or (args.only and name not in args.only):
            continue
        try:
            got = fn(cfg, since, fixtures)
            print(f"  {name}: {len(got)} raw", file=sys.stderr)
            collected += got
        except Exception as e:  # one broken source must not stop the others
            errors.append(f"{name}: {e}")
            failed.append(name)
            print(f"  ! {name}: {e}", file=sys.stderr)
    sticky = [n for n in SOURCES if cfg["sources"].get(n, {}).get("accumulate") and n not in failed
              and cfg["sources"][n]["enabled"] and not fixtures]
    carried = carry_forward(Path(args.out), failed + sticky, since)
    sticky_n = sum(1 for i in carried if i.get("source") in {SOURCE_HOST[n] for n in sticky})
    if carried:
        collected += carried
        if len(carried) > sticky_n:
            errors.append(f"kept {len(carried) - sticky_n} items from the previous run for: {', '.join(failed)}")
        print(f"  kept {len(carried)} previous items for {failed + sticky}", file=sys.stderr)
    if not fixtures and (not args.only or "zaksk" in args.only):
        # Prefer live entries, then carried ones, then the reviewed backfill.
        reviewed = {r["key"]: r for r in verified_samruk(since)}
        for item in collected:
            record = reviewed.get(item["key"])
            if record:
                item["org"] = item.get("org") or record["org"]
                if item.get("status") == "Опубликовано" and item.get("deadline") == record["deadline"]:
                    if not item.get("closes_at") or parse_iso(item["closes_at"]) == parse_iso(record["closes_at"]):
                        item["status"] = record["status"]
                        item["closes_at"] = record["closes_at"]
                        if not item.get("opens_at") and item.get("open_date") == record["open_date"]:
                            item["opens_at"] = record["opens_at"]
        present = {r["key"] for r in collected}
        collected.extend(row for key, row in reviewed.items() if key not in present)
    collected = dedupe(collected)

    db = open_db(Path(args.db))
    stamp = now.isoformat(timespec="seconds")
    kept = []
    for it in collected:
        best = None
        for rules in sectors:
            s, why = rules.score(it)
            link = rules.link(it)
            if link:
                s += 2
            # each sector names its own field (gas generation, well logging):
            # an item must name it, whatever else it scores
            if rules.passes(it, s) and (best is None or s > best[1]):
                best = (rules, s, why, link)
        if not best:
            continue
        rules, it["score"], it["why"], it["link"] = best
        it["sector"] = rules.sector
        it["category"] = rules.category(it)
        it["first_seen"] = upsert(db, it, stamp)
        kept.append(it)
    db.commit()
    db.close()
    kept = merge_repeats(kept)
    for it in kept:  # a carried item keeps the repeat count it had
        it["repeats"] = max(it["repeats"], it.pop("_rep", 0) or 0)

    new_cut = (now - timedelta(days=7)).isoformat()
    for it in kept:
        # "new" = first seen this week and published recently (a new source's back catalogue is not new)
        recent = (now - timedelta(days=14)).date().isoformat()
        it["is_new"] = it["first_seen"] >= new_cut and (it["date"] or "") >= recent and not fixtures
    kept.sort(key=lambda x: (x["date"] or "", x["score"]), reverse=True)
    out = {
        "generated": stamp,
        "mode": "fixtures" if fixtures else "live",
        "sources": [k for k in SOURCES if cfg["sources"][k]["enabled"]],
        "errors": errors,
        "window_days": args.days or cfg["lookback_days"],
        "count": len(kept),
        "by_sector": {name: sum(1 for i in kept if i["sector"] == name) for name in cfg["sectors"]},
        "items": kept[: args.limit],
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    write_sector_files(cfg, out, Path(args.out).parent / "data")
    write_feeds(cfg, kept, Path(args.out).parent / "feeds", now)
    print(f"wrote {args.out}: {len(kept)} relevant of {len(collected)} collected", file=sys.stderr)
    return out


def write_sector_files(cfg: dict, out: dict, folder: Path) -> None:
    """site/data/<sector>.json: the same shape as radar.json, one sector only,
    so a client's site can be built with just the sectors it may see."""
    folder.mkdir(parents=True, exist_ok=True)
    for name in cfg["sectors"]:
        items = [i for i in out["items"] if i.get("sector") == name]
        part = {k: v for k, v in out.items() if k not in ("items", "by_sector", "count")}
        part.update(sector=name, count=len(items), items=items)
        (folder / f"{name}.json").write_text(json.dumps(part, ensure_ascii=False, indent=1), "utf-8")


def is_open(it: dict, today: str, now=None) -> bool:
    if now and it.get("opens_at") and now < parse_iso(it["opens_at"]):
        return False
    if now and it.get("closes_at") and now >= parse_iso(it["closes_at"]):
        return False
    return bool(it.get("deadline")) and it["deadline"] >= today and "Опубликов" in (it.get("status") or "")


def write_feeds(cfg: dict, items: list[dict], folder: Path, now: datetime) -> None:
    """One RSS 2.0 feed per sector: items first seen in the last 7 days.
    Sectors with feed.open_only keep only tenders still open for bids."""
    from email.utils import format_datetime
    from xml.sax.saxutils import escape as x
    folder.mkdir(parents=True, exist_ok=True)
    site = cfg.get("site_url", "").rstrip("/")
    today = now.date().isoformat()
    for name, sc in cfg["sectors"].items():
        fd = sc.get("feed", {})
        rows = [i for i in items if i.get("sector") == name and i.get("is_new")
                and (not fd.get("open_only") or is_open(i, today, now))]
        rows.sort(key=lambda i: (i.get("first_seen") or "", i.get("date") or ""), reverse=True)
        out = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0"><channel>',
               f"<title>{x(fd.get('title', name))}</title>",
               f"<link>{x(site + '/' + fd.get('page', ''))}</link>",
               "<description>tender.glintessel.com — zakup.gov.kz, tizilim.gov.kz</description>",
               f"<lastBuildDate>{format_datetime(now)}</lastBuildDate>"]
        for i in rows[:100]:
            amt = f'{i["amount_kzt"] / 1e6:,.1f} m KZT' if i.get("amount_kzt") else ""
            desc = " · ".join(v for v in [i.get("org"), amt, i.get("category"),
                                          f'открытие {i["open_date"]}' if i.get("open_date") else "",
                                          f'срок {i["deadline"]}' if i.get("deadline") else "",
                                          f'№ {i["ref"]}' if i.get("ref") else "", i.get("source")] if v)
            fs = parse_iso(i.get("first_seen")) or now
            out += ["<item>", f"<title>{x(i.get('title') or '')}</title>", f"<link>{x(i.get('url') or site)}</link>",
                    f'<guid isPermaLink="false">{x(i["key"])}</guid>', f"<pubDate>{format_datetime(fs)}</pubDate>",
                    f"<description>{x(desc)}</description>", "</item>"]
        out.append("</channel></rss>")
        (folder / f"{name}.xml").write_text("\n".join(out) + "\n", "utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(HERE.parent / "site" / "radar.json"))
    ap.add_argument("--db", default=str(HERE / "radar.sqlite"))
    ap.add_argument("--days", type=int, help="look-back window (default from config.json)")
    ap.add_argument("--limit", type=int, default=1000, help="max items written to radar.json")
    ap.add_argument("--only", nargs="*", choices=list(SOURCES), help="run only these sources")
    ap.add_argument("--fixtures", help="read saved samples from this folder instead of the network")
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    main()
