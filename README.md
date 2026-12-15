# UniTech LK news bot
Existing Windows publisher: python scripts/update_news.py (writes local news files).
Editorial collector: python scripts/collect_news_candidates.py (writes news-review.json; does not publish).
Run tests: python -m unittest discover -s tests -v
Windows PowerShell: powershell -NoProfile -File scripts/Test-NewsBot.ps1
The collector includes official Meta WhatsApp newsroom candidates. Feed connectivity is not guaranteed. Review original page dates, release status, versions and significance before publishing. Lifecycle portals listed in the collector are not yet automated. Never treat a failed source as no news. Do not commit news-review.json without editorial review.
