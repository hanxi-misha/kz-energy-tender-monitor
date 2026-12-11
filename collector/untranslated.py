"""List radar titles that have no Chinese translation yet.

Usage: python collector/untranslated.py [--json]
Reads site/radar.json and site/i18n/titles_zh.json; prints one missing title per line
(or a JSON list with --json). Used by the daily translation task.
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
items = json.loads((ROOT / "site/radar.json").read_text("utf-8"))["items"]
zh_path = ROOT / "site/i18n/titles_zh.json"
zh = json.loads(zh_path.read_text("utf-8")) if zh_path.exists() else {}
missing = [t for t in dict.fromkeys(i["title"] for i in items) if t and t not in zh]
if "--json" in sys.argv:
    print(json.dumps(missing, ensure_ascii=False, indent=1))
else:
    print("\n".join(missing))
print(f"# {len(missing)} missing", file=sys.stderr)
