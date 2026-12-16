import sys
import unittest
from datetime import datetime, timezone
sys.path.insert(0, "scripts")
from update_news import parse_date, is_today, safe_json

class NewsTests(unittest.TestCase):
    def test_invalid(self):
        for value in ("", "invalid", "2026-12-15"):
            self.assertIsNone(parse_date(value))
    def test_qatar_boundary(self):
        now = datetime(2026,12,15,1,tzinfo=timezone.utc)
        self.assertTrue(is_today(parse_date("2026-12-14T21:30:00Z"),now))
        self.assertFalse(is_today(parse_date("2026-12-14T20:59:00Z"),now))
        self.assertFalse(is_today(parse_date("2026-12-15T02:00:00Z"),now))
        self.assertFalse(is_today(None,now))
    def test_script_escape(self):
        self.assertNotIn("<",safe_json("</script>"))



from publish_news_links import eligible, render, publish, HUBS, START, END
from update_news import NEWS_TIMEZONE
from tempfile import TemporaryDirectory
from pathlib import Path

class LinkTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026,12,16,8,tzinfo=NEWS_TIMEZONE)
        self.item = dict(source="Windows Blog", title="Windows security update", url="https://blogs.windows.com/windows-insider/example/", published="2026-12-16T02:00:00Z", summary="test")
        self.report = dict(date="2026-12-16", sources=[dict(source="Windows Blog",status="parsed")], candidates=[self.item])
    def test_link_only(self):
        self.assertTrue(eligible(self.item,self.now))
        result = render(self.report,"windows",self.now)
        self.assertIn(self.item["url"],result)
        self.assertNotIn("test", result)
    def test_reject_old_future_disallowed(self):
        for patch in (dict(published="2026-12-15T10:00:00Z"),dict(published="2026-12-16T08:00:00Z"),dict(url="https://blogs.windows.com.evil.test"),dict(title="Windows gambling update"),dict(summary="pork"),dict(url="http://blogs.windows.com/test")):
            self.assertFalse(eligible(dict(self.item,**patch),self.now))
    def test_failed_feed_distinguished(self):
        report = dict(self.report, sources=[dict(source="Windows Blog",status="failed")])
        out = render(report,"windows",self.now)
        self.assertIn("Source unavailable",out)
        self.assertNotIn(self.item["url"],out)
    def test_stale_report(self):
        with self.assertRaises(ValueError):
            render(dict(self.report,date="2026-12-15"),"windows",self.now)
    def test_escape_and_idempotence(self):
        item = dict(self.item,title="Windows <script> update")
        self.assertNotIn("<script>",render(dict(self.report,candidates=[item]),"windows",self.now))
        with TemporaryDirectory() as d:
            root=Path(d)
            for hub in HUBS:
                p=root/hub/"index.html"
                p.parent.mkdir()
                p.write_text("before"+START+"old"+END+"after")
            publish(self.report,self.now,root)
            p=root/"windows"/"index.html"
            out=p.read_text()
            publish(self.report,self.now,root)
            self.assertEqual(out,p.read_text())
            self.assertTrue(out.startswith("before"))
            self.assertTrue(out.endswith("after"))
if __name__ == "__main__":
    unittest.main()
