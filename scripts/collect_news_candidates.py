"""Collect same-day official-source candidates for editorial review; never publish automatically."""
import json
from datetime import datetime
from pathlib import Path
from update_news import parse_feed, is_today, NEWS_TIMEZONE
from urllib.parse import urlsplit
import re

# Candidate RSS endpoints; connectivity must be verified in CI.
FEEDS = [
 ("Microsoft 365 Blog", "Microsoft", "https://www.microsoft.com/en-us/microsoft-365/blog/feed/", {"www.microsoft.com"}),
 ("Microsoft Windows IT Pro", "Microsoft", "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=Windows10Blog", {"techcommunity.microsoft.com"}),
 ("WhatsApp / Meta Newsroom", "Meta", "https://about.fb.com/news/category/whatsapp/feed/", {"about.fb.com"}),
 ("Windows Blog", "Microsoft", "https://blogs.windows.com/feed/", {"blogs.windows.com"}),
 ("Microsoft Security", "Microsoft", "https://www.microsoft.com/en-us/security/blog/feed/", {"www.microsoft.com"}),
 ("Apple Newsroom", "Apple", "https://www.apple.com/newsroom/rss-feed.rss", {"www.apple.com"}),
]
# These portals need dedicated lifecycle adapters; do not claim they are monitored.
REVIEW_PORTALS = [
 "https://android-developers.googleblog.com/",
 "https://www.debian.org/security/",
 "https://news.samsung.com/global/",
 "https://sec.cloudapps.cisco.com/security/center/",
 "https://blog.whatsapp.com/",
 "https://learn.microsoft.com/lifecycle/",
 "https://www.cisco.com/c/en/us/products/eos-eol-listing.html",
 "https://support.avaya.com/",
 "https://support.juniper.net/",
 "https://www.tp-link.com/en/support/",
 "https://security.paloaltonetworks.com/",
 "https://support.apple.com/",
 "https://source.android.com/docs/security/bulletin",
]

def main():
    now = datetime.now(NEWS_TIMEZONE)
    candidates, status, seen = [], [], set()
    for name, publisher, feed, hosts in FEEDS:
        try:
            articles = parse_feed(dict(name=name,publisher=publisher,feed=feed,allowed_hosts=hosts))
            status.append(dict(source=name, status="parsed" if articles else "empty_or_unsupported", entries=len(articles)))
            for item in articles:
                if not is_today(item["published"], now) or item["url"] in seen:
                    continue
                seen.add(item["url"])
                item["published"] = item["published"].isoformat()
                item["verification"] = "Official feed candidate; verify original page date, significance, versions and release status before publication"
                item["youtube_title_draft"] = item["title"] + " | What you need to know"
                item["thumbnail_draft"] = "WHATSAPP UPDATE" if "WhatsApp" in name else publisher.upper() + " UPDATE"
                item["video_plan"] = ["Show original vendor announcement and date", "Identify affected version from vendor documentation", "Demonstrate only documented settings on a test device", "Capture before and after evidence", "Explain limitations and rollback"]
                item["editorial_requirements"] = {
                    "what_changed": "Identify the exact new feature, option, fix or vulnerability from the original announcement.",
                    "affected_products": "Verify product, version, platform and rollout availability.",
                    "how_to_use": "Verify exact menu path or vendor-documented remediation; never invent steps.",
                    "security": "Verify CVE, severity, impact and mitigation when applicable.",
                    "evidence": item["url"],
                    "publication_gate": "Do not publish until these details are verified against the original source."
                }
                item["video_length_minutes"] = "5–8"
                item["powershell_read_only"] = ["Get-ComputerInfo | Select-Object WindowsProductName, WindowsVersion, OsBuildNumber"] if publisher == "Microsoft" else []
                kb = re.search(r"\bKB(\d{6,8})\b", item["title"], re.I)
                if kb and publisher == "Microsoft":
                    item["powershell_read_only"].append("Get-HotFix -Id KB" + kb.group(1))
                item["command_scope"] = "Read-only local inventory, not a vendor-verified fix; no PowerShell command required for mobile announcements"
                candidates.append(item)
        except Exception as exc:
            status.append(dict(source=name,status="failed",error=str(exc)))
    Path("news-review.json").write_text(json.dumps(dict(date=now.date().isoformat(),sources=status,candidates=candidates,unimplemented_portals=REVIEW_PORTALS),indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(status,indent=2))
    return int(any(s["status"]!="parsed" for s in status))

if __name__ == "__main__":
    raise SystemExit(main())
