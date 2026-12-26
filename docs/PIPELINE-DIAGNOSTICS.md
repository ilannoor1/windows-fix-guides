# UniTech LK diagnostic gates

Keep private channel reports, OAuth files, and unpublished video IDs **off GitHub**. This is a public repository. The diagnostic is read-only; it does not change metadata, upload videos, publish pages, or request indexing. Run checks independently in order; record independent findings even if an earlier gate fails. Never convert missing data to zero.

## Local owner-side gates (not run by GitHub)

| Gate | Evidence | Failure impact / next action |
|---|---|---|
| L01 — Identity and account security | Confirm the exact channel ID, Google Account security activity, Studio permissions and third-party OAuth grants | Wrong identity invalidates reports. Unexpected access requires account-owner security review. |
| L02 — API/report health | Run existing read-only analyzer; validate channel ID, scopes, date coverage and errors. Compare same finalized periods with Studio | Failed or stale reporting affects measurements, not actual audience traffic. |
| L03 — Traffic and reach | Studio real-time, impressions, CTR, average view duration, search/suggested/browse/external breakdown and country data; compare equal finalized periods | Identifies the traffic source or video declining. Low or unavailable regional data is not proof of blocking. |
| L04 — Metadata integrity | Compare video IDs, title, description, privacy, restrictions, embed eligibility and backup diffs | A specific changed field may justify a controlled experiment. Do not change all titles or thumbnails together. |
| L05 — Local discovery | Existing read-only discovery script; confirm a known public video is in the draft feed | Missing draft indicates discovery failure; present draft is not website publication. |
| L06 — Local automation | Scheduled task actions, exit results and logs; keep management writes separate from read-only analytics | Failed runs can delay reports; automated writes require explicit approval. |
| L07 — Candidate handoff | Compare confirmed public IDs against metadata JSON, generated preview and candidate artifact | Missing or disabled metadata blocks candidate creation. Do not publish private/scheduled videos. |

## Website gates

Run from a full repository checkout using Python 3.10+ (no external packages):

```sh
python scripts/diagnostics/audit_website.py
python scripts/diagnostics/audit_website.py --public-video CONFIRMED_PUBLIC_ID --output ../website-audit.json
python scripts/diagnostics/audit_website.py --live --output ../website-live-audit.json
python -m unittest discover -s tests -p "test_website_audit.py" -v
```

Replace the placeholder with an actual public 11-character video ID. Repeat the option for multiple IDs. Keep local outputs outside the repository. Run network checks from a connected machine; the script only requests the configured public website.

| Gate | What it isolates |
|---|---|
| G01 | Domain declaration, sitemap declarations, and homepage canonical |
| G02 | Sitemap XML parsing and YouTube player IDs |
| G03 | URL uniqueness, source path existence, and video/main sitemap alignment |
| G04 | Video catalog and direct homepage presence; category navigation can be checked separately |
| G05 | Page exists, canonical and iframe ID agree with the video sitemap |
| G06 | JSON-LD syntax, matching VideoObject and explicit noindex |
| G07 | Confirmed public IDs versus website catalog/sitemap; candidate metadata readiness |
| G08 | Inspect Actions: candidate, build, artifact, deployment, and deployed commit separately. Check both explicit and automatic Pages runs. A failed secondary run does not alone prove no live deployment. |
| G09 | Optional public HTTP and live-vs-checkout sitemap/iframe comparison |
| G10 | Owner-only Search Console URL Inspection and Performance; indexing is not implied by a successful deploy |

PASS = checked condition met; FAIL = specific test failed; WARN = possible action needed or missing link/coverage; INFO = informational (e.g. disabled draft or no direct homepage link); UNKNOWN = untested/unavailable. Exit code 1 indicates at least one FAIL. Warnings and unknowns must still be reviewed. A source-level pass does not prove YouTube ownership, live deployment, indexing, reach or ranking.

## Change control

1. Preserve production and baseline exports. Work in a dedicated branch.
2. For each failure record gate, timestamp, affected video/page, evidence, first known occurrence, owner and next action.
3. Fix one gate at a time with a reviewable diff. Do not modify titles, existing URLs, video metadata, credentials, schedules, or protected content from this diagnostic.
4. Test locally; verify the candidate artifact, review changes, and merge only with owner approval.
5. Confirm the actual production commit, HTTP, sitemap, and Search Console separately. Monitor equal finalized analytics windows; use a single-video control when evaluating metadata changes.
