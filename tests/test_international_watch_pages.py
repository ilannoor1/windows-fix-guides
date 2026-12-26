"""Validate the explicit multilingual pilot without network traffic or account credentials."""
import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://unitechlk.com'
EN = BASE + '/watch/printer-driver-wont-delete-windows-11/'
VIDEO = '1StePrpEJGA'
S = '{http://www.sitemaps.org/schemas/sitemap/0.9}'

class WatchPage(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.canonicals = []
        self.alternates = {}
        self.embeds = []
        self.links = []
        self.language = None
        self.in_head = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'head': self.in_head = True
        if tag == 'html': self.language = a.get('lang')
        if tag == 'link' and a.get('rel') == 'canonical': self.canonicals.append(a.get('href'))
        if tag == 'link' and a.get('rel') == 'alternate' and 'hreflang' in a and self.in_head:
            self.alternates[a['hreflang']] = a.get('href')
        if tag == 'iframe': self.embeds.append(a.get('src'))
        if tag == 'a': self.links.append(a.get('href'))

    def handle_endtag(self, tag):
        if tag == 'head': self.in_head = False


def read_page(url):
    parsed = urlsplit(url)
    assert parsed.scheme == 'https' and parsed.netloc == 'unitechlk.com'
    return (ROOT / parsed.path.strip('/') / 'index.html').read_text(encoding='utf-8')


class InternationalWatchPages(unittest.TestCase):
    def test_all_language_versions_reciprocal_and_crawlable(self):
        english = WatchPage(read_page(EN))
        alts = english.alternates
        self.assertTrue({'en', 'ar', 'hi', 'es', 'x-default'} <= set(alts))
        self.assertEqual(alts['en'], EN)
        self.assertEqual(alts['x-default'], EN)
        locs = [u.findtext(S+'loc') for u in ET.parse(ROOT/'sitemap.xml').getroot()]
        self.assertEqual(len(locs), len(set(locs)))
        for lang, url in alts.items():
            if lang == 'x-default': continue
            with self.subTest(language=lang):
                html = read_page(url)
                page = WatchPage(html)
                self.assertEqual(page.language, lang)
                self.assertEqual(page.canonicals, [url])
                self.assertEqual(page.alternates, alts)
                self.assertIn(url, locs)
                self.assertTrue(set(alts.values()) <= set(page.links))
                self.assertEqual(page.embeds, [f'https://www.youtube-nocookie.com/embed/{VIDEO}'])
                self.assertLess(html.index('<iframe '), html.index('<section>'))
                schema = [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]
                video = next(x for x in schema if x.get('@type') == 'VideoObject')
                self.assertEqual(video['embedUrl'], page.embeds[0])
                webpage = next(x for x in schema if x.get('@type') == 'WebPage')
                self.assertEqual(webpage['inLanguage'], lang)
                self.assertEqual(webpage['url'], url)

if __name__ == '__main__':
    unittest.main()
