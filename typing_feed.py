#!/usr/bin/env python3
"""
Maintain a daily "Python typing practice" RSS feed.

Usage:
    python typing_feed.py add <snippet.py> "<title>"   # add an entry and rebuild typing.xml
    python typing_feed.py build                        # only rebuild typing.xml

Entries are stored in typing/entries.json (newest first, last MAX_ENTRIES kept).
Standard library only.
"""
import html
import json
import sys
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

FEED_FILE = Path("typing.xml")
STORE = Path("typing/entries.json")
MAX_ENTRIES = 60
SITE_URL = "https://fbolenz.github.io/psych-feeds/"  # filled in during setup

def load():
    return json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else []

def save(entries):
    STORE.parent.mkdir(exist_ok=True)
    STORE.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")

def build(entries):
    items = []
    for e in entries:
        body = (f"<p>{len(e['code'])} characters</p>"
                f"<pre><code>{html.escape(e['code'])}</code></pre>")
        items.append(
            "  <item>\n"
            f"    <title>{escape(e['title'])}</title>\n"
            f"    <guid isPermaLink=\"false\">typing-{e['id']}</guid>\n"
            f"    <pubDate>{e['date']}</pubDate>\n"
            f"    <description>{escape(body)}</description>\n"
            "  </item>")
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0">\n<channel>\n'
           "  <title>Daily Python typing practice</title>\n"
           f"  <link>{escape(SITE_URL)}typing.xml</link>\n"
           "  <description>One Python script (1000-1500 characters) per day for typing practice</description>\n"
           + "\n".join(items) + "\n</channel>\n</rss>\n")
    FEED_FILE.write_text(xml, encoding="utf-8")

def add(path, title):
    code = Path(path).read_text(encoding="utf-8").strip("\n") + "\n"
    now = datetime.now(timezone.utc)
    entries = [e for e in load() if e["id"] != now.strftime("%Y-%m-%d")]  # one per day
    entries.insert(0, {"id": now.strftime("%Y-%m-%d"), "title": title,
                       "date": format_datetime(now), "code": code})
    entries = entries[:MAX_ENTRIES]
    save(entries)
    build(entries)
    print(f"Added '{title}' ({len(code)} characters); feed has {len(entries)} entries")

if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "add":
        add(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 2 and sys.argv[1] == "build":
        build(load())
    else:
        sys.exit(__doc__)
