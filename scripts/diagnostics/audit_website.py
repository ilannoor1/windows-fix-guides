#!/usr/bin/env python3
"""Read-only checks for the UniTech LK website pipeline; no credential use or publication."""
import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, parse_qs
from xml.etree import ElementTree as ET
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = "https://unitechlk.com/"
S = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
V = "{http://www.google.com/schemas/sitemap-video/1.1}"
VID = re.compile(r"[A-Za-z0-9_-]{11}\Z")


def video_id(url):
    try:
        p = urlsplit(url or "")
        host = (p.hostname or "").lower()
    except (ValueError, TypeError):
        return None
    if host in ("youtube.com", "www.youtube.com", "m.youtube.com",
                "youtube-nocookie.com", "www.youtube-nocookie.com"):
        value = (p.path.split("/")[2] if p.path.startswith(("/embed/", "/shorts/")) else
                 parse_qs(p.query).get("v", [""])[0] if p.path == "/watch" else "")
    elif host == "youtu.be":
        value = p.path.strip("/")
    else:
        return None
    return value if VID.fullmatch(value) else None


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.canonicals, self.links, self.embeds, self.schema, self.robots = [], [], [], [], []
        self._json = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonicals.append(a.get("href", ""))
        if tag == "a":
            self.links.append(a.get("href", ""))
        if tag == "iframe":
            self.embeds.append(a.get("src", ""))
        if tag == "meta" and (a.get("name") or "").lower() in ("robots", "googlebot"):
            self.robots.append(a.get("content", ""))
        if tag == "script" and a.get("type") == "application/ld+json":
            self._json = []

    def handle_data(self, data):
        if self._json is not None:
            self._json.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._json is not None:
            try:
                self.schema.append(json.loads("".join(self._json)))
            except ValueError:
                self.schema.append(None)
            self._json = None


def nodes(obj):
    if isinstance(obj, dict):
        yield obj
        for val in obj.values():
            yield from nodes(val)
    elif isinstance(obj, list):
        for val in obj:
            yield from nodes(val)


def page_path(root, url):
    p = urlsplit(url)
    if p.scheme != "https" or p.netloc != urlsplit(BASE).netloc:
        return None
    parts = p.path.strip("/").split("/")
    if any(part in ("..", ".") for part in parts):
        return None
    relative = p.path.lstrip("/")
    return root / (relative if relative.endswith(".html") else relative.rstrip("/") + "/index.html" if relative else "index.html")


def check(root, expected=(), live=False):
    rows = []
    def add(stage, topic, state, detail):
        rows.append(dict(stage=stage, topic=topic, status=state, detail=detail))

    def xml(name):
        try:
            t = ET.parse(root / name)
            if t.getroot().tag != S + "urlset":
                raise ValueError("Expected sitemap urlset")
            add("G02", name, "PASS", "XML parsed")
            return t.findall(S + "url")
        except (OSError, ET.ParseError, ValueError) as exc:
            add("G02", name, "FAIL", str(exc))
            return []

    try:
        cname = (root / "CNAME").read_text(encoding="utf-8").strip()
        add("G01", "Custom domain", "PASS" if cname == urlsplit(BASE).hostname else "FAIL",
            cname or "Empty CNAME")
    except OSError:
        add("G01", "Custom domain", "FAIL", "CNAME missing")
    try:
        robot = (root / "robots.txt").read_text(encoding="utf-8")
        present = all("Sitemap: " + BASE + x in robot for x in ("sitemap.xml", "video-sitemap.xml"))
        blocks_all = bool(re.search(r"(?im)^\s*Disallow:\s*/\s*$", robot))
        add("G01", "Crawler declarations", "FAIL" if blocks_all or not present else "PASS",
            "Checks both sitemap declarations and explicit root-wide Disallow; not a full robots policy evaluation.")
    except OSError:
        add("G01", "Crawler declarations", "FAIL", "robots.txt missing")

    urls = [u.findtext(S+"loc", "") for u in xml("sitemap.xml")]
    videos = xml("video-sitemap.xml")
    by_id = {}
    missing_targets = 0
    for url in sorted(set(urls)):
        p = page_path(root, url)
        if not p or not p.is_file():
            missing_targets += 1
            add("G03", url, "FAIL", "Sitemap target missing or not on canonical domain")
    if urls and not missing_targets:
        add("G03", "Main sitemap targets", "PASS", f"All {len(set(urls))} source paths exist")
    if urls and len(urls) == len(set(urls)):
        add("G03", "Main sitemap uniqueness", "PASS", f"{len(urls)} unique URLs")
    elif urls:
        add("G03", "Main sitemap uniqueness", "FAIL", "Duplicate URLs")

    try:
        home = Page((root/"index.html").read_text(encoding="utf-8"))
        catalog = Page((root/"video-tutorials/index.html").read_text(encoding="utf-8"))
        add("G01", "Homepage canonical", "PASS" if home.canonicals == [BASE] else "FAIL",
            "Exactly one canonical pointing to the configured homepage.")
    except OSError:
        home, catalog = Page(""), Page("")
        add("G04", "Homepage/catalog", "FAIL", "Unable to read homepage or video catalog")

    catalog_ids = {video_id(x) for x in catalog.links} - {None}
    home_urls = {urljoin(BASE, x) for x in home.links}
    pages = {}
    for u in videos:
        loc = u.findtext(S+"loc", "")
        for v in u.findall(V+"video"):
            vid = video_id(v.findtext(V+"player_loc", ""))
            if not vid:
                add("G02", loc, "FAIL", "Missing/invalid YouTube player URL")
                continue
            by_id.setdefault(vid, set()).add(loc)
            topic = f"{vid} | {loc}"
            add("G03", topic, "PASS" if loc in urls else "FAIL", "Video page in main sitemap" if loc in urls else "Video page missing from main sitemap")
            add("G04", topic, "PASS" if vid in catalog_ids else "WARN",
                "YouTube link present in video catalog" if vid in catalog_ids else "Video link absent from catalog")
            add("G04", topic, "PASS" if loc in home_urls else "INFO",
                "Direct homepage link present" if loc in home_urls else "Not directly linked on homepage; check category navigation separately")
            p = page_path(root, loc)
            if not p or not p.is_file():
                add("G05", topic, "FAIL", "Video landing page not present in checkout")
                continue
            page = Page(p.read_text(encoding="utf-8"))
            pages[loc] = page
            add("G05", topic, "PASS" if page.canonicals == [loc] else "FAIL", "Canonical matches sitemap URL" if page.canonicals == [loc] else "Canonical missing or mismatched")
            matched_embed = vid in {video_id(x) for x in page.embeds}
            add("G05", topic, "PASS" if matched_embed else "FAIL", "Matching iframe found" if matched_embed else "No iframe for sitemap video ID")
            if None in page.schema:
                add("G06", topic, "FAIL", "At least one JSON-LD script is not valid JSON")
            schema = [n for obj in page.schema for n in nodes(obj) if n.get("@type") == "VideoObject" or (isinstance(n.get("@type"), list) and "VideoObject" in n["@type"])]
            matching = any(vid in {video_id(n.get(k)) for k in ("embedUrl", "contentUrl", "url") if isinstance(n.get(k), str)} for n in schema)
            add("G06", topic, "PASS" if matching else "WARN", "VideoObject matches ID" if matching else "Matching VideoObject not found; inspect structured data")
            noindex = any("noindex" in x.lower() for x in page.robots)
            add("G06", topic, "FAIL" if noindex else "PASS", "Noindex meta present" if noindex else "No explicit noindex meta found (not proof of indexing)")

    for vid in sorted(set(expected)):
        add("G07", vid, "PASS" if vid in by_id else "WARN",
            "Provided public video has a video-sitemap entry" if vid in by_id else "Provided public video missing from video sitemap; check discovery, metadata and candidate approval")
        add("G07", vid, "PASS" if vid in catalog_ids else "WARN",
            "Public video in website catalog" if vid in catalog_ids else "Public video missing from website catalog")

    if not expected:
        add("G07", "Public video inventory", "UNKNOWN", "No confirmed-public video IDs supplied. No inference about missing or private videos.")
    for file in sorted((root/"data/videos").glob("*.json")):
        try:
            obj = json.loads(file.read_text(encoding="utf-8"))
            ready = obj.get("enabled") is True and obj.get("publish_ready") is True
            add("G07", file.name, "PASS" if ready else "INFO",
                "Enabled and publish_ready; candidate still requires workflow/review" if ready else "Draft/disabled; not intended for automatic candidate publication")
        except (OSError, ValueError, AttributeError) as exc:
            add("G07", file.name, "FAIL", f"Metadata cannot be parsed: {exc}")

    add("G08", "Actions build/deployment history", "UNKNOWN", "Check Actions jobs and actual deployed revision independently; source checks cannot establish deployment status.")
    if live:
        targets = [BASE, BASE+"sitemap.xml", BASE+"video-sitemap.xml", *sorted(pages)]
        for url in targets:
            try:
                req = Request(url, headers={"User-Agent": "UniTechLK-site-audit/1.0"})
                with urlopen(req, timeout=12) as res:
                    final_url = res.geturl()
                    final_host = urlsplit(final_url).hostname
                    body = res.read(2_000_000).decode("utf-8", "replace")
                    status = res.status
                if status != 200 or final_host != urlsplit(BASE).hostname:
                    add("G09", url, "FAIL", f"HTTP {status}; final URL {final_url}")
                elif url in (BASE+"sitemap.xml", BASE+"video-sitemap.xml"):
                    name = url.rsplit("/", 1)[-1]
                    local_xml = ET.parse(root/name).getroot()
                    public_xml = ET.fromstring(body)
                    def signature(tree):
                        return sorted((u.findtext(S+"loc", ""), tuple(sorted(v.findtext(V+"player_loc", "") for v in u.findall(V+"video")))) for u in tree.findall(S+"url"))
                    same = signature(local_xml) == signature(public_xml)
                    add("G09", url, "PASS" if same else "WARN", "Live sitemap entries match checkout" if same else "Live sitemap entries differ; verify deployed revision (or newer production changes)")
                elif url in pages and not set(video_id(x) for x in Page(body).embeds if video_id(x)) == set(video_id(x) for x in pages[url].embeds if video_id(x)):
                    add("G09", url, "WARN", "Live video embed IDs differ from checkout")
                else:
                    add("G09", url, "PASS", "HTTP 200 on expected domain; does not establish deployed commit or Google index status")
            except HTTPError as exc:
                add("G09", url, "FAIL", f"HTTP {exc.code}")
            except (ET.ParseError, ValueError) as exc:
                add("G09", url, "FAIL", f"Live sitemap could not be parsed: {exc}")
            except Exception as exc:
                add("G09", url, "UNKNOWN", f"Live request did not complete: {type(exc).__name__}: {exc}")
    else:
        add("G09", "Public HTTP", "UNKNOWN", "Live requests not selected; run with --live from an internet-connected machine.")
    add("G10", "Google index and search impressions", "UNKNOWN", "Verify in Search Console URL Inspection and Performance. HTTP and sitemap checks do not prove indexing.")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--public-video", action="append", default=[], help="Confirmed public video ID; repeat as needed. Do not enter private or scheduled IDs.")
    parser.add_argument("--live", action="store_true", help="Optional HTTP checks of public website URLs only")
    parser.add_argument("--output", type=Path, help="Optional JSON output outside the checked-out website")
    args = parser.parse_args()
    if any(not VID.fullmatch(v) for v in args.public_video):
        parser.error("--public-video requires an 11-character YouTube video ID")
    rows = check(args.root, args.public_video, args.live)
    for row in rows:
        print(f"{row['stage']} {row['status']:7} {row['topic']} :: {row['detail']}")
    counts = {state: sum(r["status"] == state for r in rows) for state in ("PASS", "FAIL", "WARN", "INFO", "UNKNOWN")}
    print("SUMMARY", json.dumps(counts, sort_keys=True))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps({"counts": counts, "checks": rows}, indent=2), encoding="utf-8")
    return int(bool(counts["FAIL"]))

if __name__ == "__main__":
    raise SystemExit(main())
