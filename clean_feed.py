#!/usr/bin/env python3
"""
Download an RSS/Atom feed, remove a bracketed note at the very end of each
entry's text (e.g. "(PsycInfo Database Record (c) 2026 APA, all rights reserved)"),
and write the cleaned feed to a file.

Usage:
    python clean_feed.py                                   # all feeds listed in FEEDS
    python clean_feed.py <feed-url> <output-file>          # a single feed

Requires: pip install lxml
"""
import re
import sys
import urllib.request

from lxml import etree

# Output file -> source feed. Add or remove lines to change which feeds are cleaned.
FEEDS = {
    "amp.xml": "https://content.apa.org/journals/amp.rss",   # American Psychologist
    "rev.xml": "https://content.apa.org/journals/rev.rss",   # Psychological Review
    "met.xml": "https://content.apa.org/journals/met.rss",   # Psychological Methods
    "bul.xml": "https://content.apa.org/journals/bul.rss",   # Psychological Bulletin
    "dec.xml": "https://content.apa.org/journals/dec.rss",   # Decision
    "xge.xml": "https://content.apa.org/journals/xge.rss",   # JEP: General
}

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


# Character replacements applied to all text in the feed (titles, abstracts, ...).
# Also catches the HTML-entity spellings that can appear inside HTML descriptions.
REPLACEMENTS = {
    "’": "'",      # ’ right single quotation mark
    "&rsquo;": "'",
    "&#8217;": "'",
    "&#x2019;": "'",
}


def replace_chars(text: str) -> str:
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    return text


def local_name(tag) -> str:
    return etree.QName(tag).localname if isinstance(tag, str) else ""


def clean_feed(xml_bytes: bytes) -> bytes:
    root = etree.fromstring(xml_bytes, etree.XMLParser(strip_cdata=False))
    for el in root.iter():
        if not isinstance(el.tag, str):
            continue
        if el.text:
            el.text = replace_chars(el.text)
        if el.tail:
            el.tail = replace_chars(el.tail)
        if el.tag in TEXT_FIELDS or local_name(el.tag) in TEXT_FIELDS:
            # Skip channel-level description; clean only per-entry fields
            parent = el.getparent()
            if parent is not None and local_name(parent.tag) in ("channel", "feed"):
                continue
            if el.text:
                el.text = strip_trailing_brackets(el.text)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def process(url: str, out: str) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (feed-cleaner)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    cleaned = clean_feed(data)  # parse before writing, so a bad download never overwrites a good file
    with open(out, "wb") as f:
        f.write(cleaned)
    print(f"OK    {url} -> {out}")


def main():
    jobs = {sys.argv[2]: sys.argv[1]} if len(sys.argv) > 2 else FEEDS
    failed = []
    for out, url in jobs.items():
        try:
            process(url, out)
        except Exception as e:  # one broken feed should not stop the others
            print(f"FAIL  {url}: {e}")
            failed.append(url)
    if failed:
        sys.exit(1)  # makes the GitHub run show red (and send an email) if any feed failed


if __name__ == "__main__":
    main()
