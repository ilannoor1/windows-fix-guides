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

if __name__ == "__main__":
    unittest.main()
