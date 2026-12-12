#!/usr/bin/env python3
"""Build one static site per client, containing only the sectors that client may see.

  python tools/build_sites.py --tenant client-grid      # -> dist/client-grid/
  python tools/build_sites.py --all                     # every tenants/*.json

A client build takes site/ and keeps:
  * index.html, minus the <script src="sec/<key>.js"> tags and <!--sec:<key>-->
    page sections of other sectors (the page shows exactly the sectors whose
    file is loaded; each sector's wording lives in its own file);
  * sec/<key>.js, data/<sector>.json and feeds/<sector>.xml of its own sectors only;
  * i18n/titles_zh.json reduced to the titles in its own data;
  * robots.txt that keeps search engines out.
It never copies radar.json (all sectors together).

Used as the Cloudflare Pages build command of each client project:
  build command  python3 tools/build_sites.py --tenant <id>
  output folder  dist/<id>
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
TENANTS = ROOT / "tenants"
SECTORS = ROOT / "collector" / "sectors"
SEC_TAG = re.compile(r'[ \t]*<script src="sec/([\w-]+)\.js"></script>\n?')
# page sections that belong to one sector: <!--sec:gas--> ... <!--/sec:gas-->
SEC_BLOCK = re.compile(r'[ \t]*<!--sec:([\w-]+)-->.*?<!--/sec:\1-->\n?', re.S)


def sectors() -> dict[str, dict]:
    return {f.stem: json.loads(f.read_text("utf-8")) for f in sorted(SECTORS.glob("*.json"))}


def load_tenant(tid: str) -> dict:
    f = TENANTS / f"{tid}.json"
    if not f.exists():
        raise SystemExit(f"unknown tenant {tid!r}: no {f.relative_to(ROOT)}")
    t = json.loads(f.read_text("utf-8"))
    if t.get("id") != tid:
        raise SystemExit(f"{f.name}: id must equal the file name")
    return t


def build(tid: str, out: Path) -> Path:
    t = load_tenant(tid)
    known = sectors()
    bad = [s for s in t["sectors"] if s not in known]
    if bad or not t["sectors"]:
        raise SystemExit(f"{tid}: unknown or empty sectors {bad}")
    keys = {known[s]["site_key"] for s in t["sectors"]}
    dest = out / tid
    if dest.exists():
        shutil.rmtree(dest)
    (dest / "sec").mkdir(parents=True)
    (dest / "data").mkdir()
    (dest / "feeds").mkdir()
    (dest / "i18n").mkdir()

    page = (SITE / "index.html").read_text("utf-8")
    tags = SEC_TAG.findall(page)
    missing = keys - set(tags)
    if missing:
        raise SystemExit(f"index.html has no <script src=\"sec/...\"> tag for {sorted(missing)}")
    page = SEC_TAG.sub(lambda m: m.group(0) if m.group(1) in keys else "", page)
    page = SEC_BLOCK.sub(lambda m: m.group(0) if m.group(1) in keys else "", page)
    (dest / "index.html").write_text(page, "utf-8")

    titles: set[str] = set()
    owner_url = json.loads((ROOT / "collector" / "config.json").read_text("utf-8")).get("site_url", "").rstrip("/")
    site_url = t.get("site_url", owner_url).rstrip("/")
    for sid in t["sectors"]:
        key = known[sid]["site_key"]
        shutil.copy2(SITE / "sec" / f"{key}.js", dest / "sec" / f"{key}.js")
        data = SITE / "data" / f"{sid}.json"
        if data.exists():
            shutil.copy2(data, dest / "data" / data.name)
            titles |= {i.get("title") for i in json.loads(data.read_text("utf-8")).get("items", [])}
        feed = SITE / "feeds" / f"{sid}.xml"
        if feed.exists():
            xml = feed.read_text("utf-8")
            if owner_url and site_url != owner_url:
                xml = xml.replace(owner_url + "/", site_url + "/")
            (dest / "feeds" / feed.name).write_text(xml, "utf-8")
    zh_file = SITE / "i18n" / "titles_zh.json"
    zh = json.loads(zh_file.read_text("utf-8")) if zh_file.exists() else {}
    (dest / "i18n" / "titles_zh.json").write_text(
        json.dumps({k: v for k, v in zh.items() if k in titles}, ensure_ascii=False, indent=0), "utf-8")
    (dest / "robots.txt").write_text("User-agent: *\nDisallow: /\n", "utf-8")
    return dest


def main(argv=None) -> list[Path]:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--tenant", help="tenant id (tenants/<id>.json)")
    g.add_argument("--all", action="store_true", help="build every tenant")
    ap.add_argument("--out", default=str(ROOT / "dist"))
    a = ap.parse_args(argv)
    ids = sorted(f.stem for f in TENANTS.glob("*.json")) if a.all else [a.tenant]
    built = []
    for tid in ids:
        d = build(tid, Path(a.out))
        files = sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file())
        print(f"{tid}: {len(files)} files -> {d}", file=sys.stderr)
        built.append(d)
    return built


if __name__ == "__main__":
    main()
