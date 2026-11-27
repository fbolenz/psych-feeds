#!/usr/bin/env python3
"""
Download an RSS/Atom feed, remove a bracketed note at the very end of each
entry's text (e.g. "(PsycInfo Database Record (c) 2026 APA, all rights reserved)"),
and write the cleaned feed to a file.

Usage:
    python clean_feed.py                                   # default APA feed -> feed.xml
    python clean_feed.py <feed-url> <output-file>

Requires: pip install lxml
"""
import re
import sys
import urllib.request

from lxml import etree

DEFAULT_URL = "https://content.apa.org/journals/amp.rss"
DEFAULT_OUT = "feed.xml"

# Elements whose text gets cleaned (RSS 2.0, RSS 1.0/RDF and Atom).
TEXT_FIELDS = {
    "description",
    "summary",
    "content",
    "{http://purl.org/rss/1.0/modules/content/}encoded",
    "{http://purl.org/dc/elements/1.1/}description",
}

# Whitespace and closing HTML tags that may follow the bracket, e.g. "...)</p>"
TRAILING_JUNK = re.compile(r"(?:\s|&nbsp;|</[a-zA-Z0-9]+>|<br\s*/?>)*\Z")


def strip_trailing_brackets(text: str) -> str:
    """Remove one (possibly nested) parenthesised group at the end of text."""
    if not text:
        return text
    m = TRAILING_JUNK.search(text)
    core, tail = text[: m.start()], text[m.start():]
    if not core.endswith(")"):
        return text
    depth = 0
    for i in range(len(core) - 1, -1, -1):
        if core[i] == ")":
            depth += 1
        elif core[i] == "(":
            depth -= 1
            if depth == 0:
                return core[:i].rstrip() + tail.strip()
    return text  # unbalanced brackets: leave unchanged


def local_name(tag) -> str:
    return etree.QName(tag).localname if isinstance(tag, str) else ""


def clean_feed(xml_bytes: bytes) -> bytes:
    root = etree.fromstring(xml_bytes, etree.XMLParser(strip_cdata=False))
    for el in root.iter():
        if not isinstance(el.tag, str):
            continue
        if el.tag in TEXT_FIELDS or local_name(el.tag) in TEXT_FIELDS:
            # Skip channel-level description; clean only per-entry fields
            parent = el.getparent()
            if parent is not None and local_name(parent.tag) in ("channel", "feed"):
                continue
            if el.text:
                el.text = strip_trailing_brackets(el.text)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_URL
    out = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUT
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (feed-cleaner)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    with open(out, "wb") as f:
        f.write(clean_feed(data))
    print(f"Wrote cleaned feed to {out}")


if __name__ == "__main__":
    main()
