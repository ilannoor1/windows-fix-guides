# UniTech LK news bot
Existing Windows publisher: python scripts/update_news.py (writes local news files).
Editorial collector: python scripts/collect_news_candidates.py (writes news-review.json; does not publish).
Run tests: python -m unittest discover -s tests -v
Windows PowerShell: powershell -NoProfile -File scripts/Test-NewsBot.ps1
The collector includes official Meta WhatsApp newsroom candidates. Feed connectivity is not guaranteed. Review original page dates, release status, versions and significance before publishing. Lifecycle portals listed in the collector are not yet automated. Never treat a failed source as no news. Do not commit news-review.json without editorial review.

Active collection is limited to Windows, Microsoft Security, Apple and Meta WhatsApp. Samsung returned HTTP 403; Android, Debian and Cisco adapters returned no verified entries and are disabled pending supported access. Public feed availability does not grant blanket republication rights. Non-Windows candidates remain editorial artifacts, not automatic website articles.
