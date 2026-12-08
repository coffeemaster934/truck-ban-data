# Data zákazů jízdy nákladních vozidel

`public_holidays` is a calendar reference only. A public holiday must never be
converted automatically into a truck-driving ban.

`holiday_bans` is reserved for individually reviewed records that include
`ban: true`, `verified: true`, `scope: "national"`, and an HTTPS `source_url`
to the applicable legal or transport-authority source. Regional or road-specific
restrictions must not be published as nationwide bans.

Add verified holiday records to `VERIFIED_HOLIDAY_BANS` and Poland's annual
summer schedules to `VERIFIED_POLISH_SUMMER_BANS` in `update_bans.py`. Use the
applicable year's official publication and include the required source metadata.
Do not edit generated `bans.json` directly or infer future dates by repeating a
previous year's period.

Regional and road-specific restrictions belong in the separate
`regional_restrictions` country field. Each record must be verified, identify
its region and roads, include its exact date and time, and link to the applicable
official publication. The app displays these notices with the source link but
does not claim they apply to the whole country or match a route without route
geometry.

The 2026 France record is sourced from Bison Futé's 2026 heavy-vehicle
restriction brochure. It covers the five listed winter dates and the named
Auvergne-Rhône-Alpes roads only. Do not copy it forward to another year.
The daily updater checks Bison Futé's official brochure page and document
checksum. If a newer brochure is published or the source document changes, the
workflow stops so the new restrictions can be reviewed before publication.

The app also requires its checked local calculator to confirm a holiday ban
before feed details can affect the result.

Do not add generic `standard_weekend_ban`, `summer_ban`, or `night_ban` fields
from unreviewed country metadata. Recurring restrictions are maintained in the
app's checked rules; the feed may carry a future annual schedule only when it
has been verified from that year's national source.

The daily workflow updates all countries. For a reviewed one-country data
change, run `python update_bans.py --country FR`; this preserves the other
countries' generated data.

The workflow's email notification is optional. To enable it, add the Gmail app
password as the repository Actions secret `GMAIL_APP_PASSWORD`. Without that
secret, feed updates still complete and only the email notification is skipped.

To inventory official transport portals and public-holiday calendar availability
for the remaining EU countries without changing feed data, run:

```bash
python audit_remaining_countries.py --year 2026
```

The command writes `audit_remaining_countries.json`. It does not edit
`bans.json`, infer truck bans from public holidays, or mark a country audit as
complete. Reachability and source availability still require manual comparison
against the applicable official transport authority material.
