import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/diagnostics/audit_website.py"
spec = importlib.util.spec_from_file_location("website_audit", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
ID = "AbC123_-xyz"
URL = "https://unitechlk.com/guide/"


class AuditTests(unittest.TestCase):
    def fixture(self, root, bad_json=False, wrong_embed=False):
        (root/"guide").mkdir()
        (root/"video-tutorials").mkdir()
        (root/"CNAME").write_text("unitechlk.com")
        (root/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: https://unitechlk.com/sitemap.xml\nSitemap: https://unitechlk.com/video-sitemap.xml")
        (root/"index.html").write_text('<link rel="canonical" href="https://unitechlk.com/"><a href="/guide/">Guide</a>')
        (root/"video-tutorials/index.html").write_text(f'<a href="https://www.youtube.com/watch?v={ID}">Watch</a>')
        (root/"sitemap.xml").write_text(f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{URL}</loc></url></urlset>')
        (root/"video-sitemap.xml").write_text(f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1"><url><loc>{URL}</loc><video:video><video:player_loc>https://www.youtube.com/embed/{ID}</video:player_loc></video:video></url></urlset>')
        schema = '{"@type":"VideoObject","embedUrl":"https://www.youtube.com/embed/'+ID+'"}' if not bad_json else '{"@type":"VideoObject" "name":"bad"}'
        actual_id = "different12" if wrong_embed else ID
        (root/"guide/index.html").write_text(f'<link rel="canonical" href="{URL}"><iframe src="https://www.youtube.com/embed/{actual_id}"></iframe><script type="application/ld+json">{schema}</script>')

    def test_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            rows = audit.check(root, [ID])
            self.assertFalse(any(r["status"] in ("FAIL","WARN") for r in rows))
            self.assertTrue(any(r["stage"]=="G10" and r["status"]=="UNKNOWN" for r in rows))

    def test_bad_json_and_embed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root, bad_json=True, wrong_embed=True)
            rows = audit.check(root)
            self.assertTrue(any(r["stage"]=="G05" and r["status"]=="FAIL" and "iframe" in r["detail"] for r in rows))
            self.assertTrue(any(r["stage"]=="G06" and r["status"]=="FAIL" and "JSON" in r["detail"] for r in rows))

    def test_missing_public_video_is_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            self.assertTrue(any(r["stage"]=="G07" and r["status"]=="WARN" for r in audit.check(root, ["missing1234"])))

    def test_youtube_host_validation(self):
        self.assertEqual(audit.video_id("https://youtu.be/"+ID), ID)
        self.assertEqual(audit.video_id("https://www.youtube.com/watch?v="+ID), ID)
        self.assertIsNone(audit.video_id("https://evil.example/embed/"+ID))

if __name__ == "__main__":
    unittest.main()
