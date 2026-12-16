"""Publish dated official-source link lists, never copied article bodies."""
import html
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from update_news import NEWS_TIMEZONE, is_today, parse_date
from collect_news_candidates import FEEDS

SOURCE_MAP = {
    "Microsoft 365 Blog": ("microsoft",),
    "WhatsApp / Meta Newsroom": ("mobile",),
    "Windows Blog": ("windows",),
    "Microsoft Security": ("security",),
    "Apple Newsroom": ("mobile",),
}
HUBS = ("windows", "microsoft", "mobile", "security", "software", "it", "linux", "unix")
HOSTS = {name: hosts for name, _, _, hosts in FEEDS}
START = "<!-- official-feed-start -->"
END = "<!-- official-feed-end -->"
TECH = re.compile(r"\b(windows|microsoft 365|office|excel|word|outlook|teams|sharepoint|onedrive|copilot|whatsapp|iphone|ipad|macos|ios|ipados|security|cybersecurity|privacy|malware|ransomware|vulnerability|patch|update|build|release|firmware|developer|software|authentication|passkey|encryption|endpoint|defender|azure)\b", re.I)
EXCLUDE = re.compile(r"\b(alcohol|beer|wine|whiskey|whisky|porn\w*|adult|sexual\w*|sex|dating|pork|pig|gambling|casino|tobacco|cannabis|religion|religious|church|mosque|temple|christmas|easter|ramadan)\b", re.I)

def eligible(item, now):
    source = item.get("source", "")
    title = item.get("title", "")
    url = item.get("url", "")
    if not isinstance(title, str) or not isinstance(url, str):
        return False
    try:
        p = urlsplit(url)
    except ValueError:
        return False
    return (source in SOURCE_MAP and p.scheme == "https" and not p.username
            and not p.password and p.hostname in HOSTS[source]
            and bool(TECH.search(title)) and not EXCLUDE.search(title)
            and not EXCLUDE.search(str(item.get("summary", "")))
            and is_today(parse_date(item.get("published", "")), now))

def render(report, hub, now):
    if report.get("date") != now.date().isoformat():
        raise ValueError("Report date is stale; refusing to publish")
    sources = {s["source"]: s["status"] for s in report["sources"]}
    names = [s for s, hubs in SOURCE_MAP.items() if hub in hubs]
    out = ['<section aria-label="Official announcements"><h2>Official announcements — '
           + html.escape(now.date().isoformat()) + ' (Qatar)</h2>']
    if not names:
        out.append("<p>Automatic collection is not configured for this category. Use the official resources below.</p>")
    seen = set()
    for name in names:
        status = sources.get(name, "unavailable")
        out.append("<h3>" + html.escape(name) + "</h3>")
        if status != "parsed":
            out.append("<p>Source unavailable or unsupported; no conclusion about today's news.</p>")
            continue
        links = []
        for item in report["candidates"]:
            if item.get("source") != name or not eligible(item, now) or item["url"] in seen:
                continue
            seen.add(item["url"])
            links.append('<li><a href="' + html.escape(item["url"], quote=True)
                         + '" rel="noopener noreferrer">' + html.escape(item["title"]) + '</a></li>')
        out.append("<ul>" + "".join(links) + "</ul>" if links else
                   "<p>No eligible same-day announcements were returned by this feed.</p>")
    out.append("<p>Links use official feed dates and titles; they are not independently reviewed articles. Confirm product versions and rollout details with the publisher.</p></section>")
    return "\n".join(out)

def publish(report, now, root=Path("news")):
    updates = {}
    for hub in HUBS:
        path = root / hub / "index.html"
        page = path.read_text(encoding="utf-8")
        if page.count(START) != 1 or page.count(END) != 1 or page.index(START) > page.index(END):
            raise ValueError(f"Missing or invalid official feed markers: {path}")
        left, rest = page.split(START, 1)
        _, right = rest.split(END, 1)
        updates[path] = left + START + "\n" + render(report, hub, now) + "\n" + END + right
    for path, page in updates.items():
        if path.read_text(encoding="utf-8") != page:
            path.write_text(page, encoding="utf-8")

if __name__ == "__main__":
    publish(json.loads(Path("news-review.json").read_text(encoding="utf-8")), datetime.now(NEWS_TIMEZONE))
