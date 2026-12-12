# Review card brand from site

Done. The brand line under each card's title shows `site.organization.name`. When the site has no organization name, it shows `site.domain`. When the record has no `site`, as in records pulled before 19:15 UTC or with `site` null, the line is left out. The title and links keep their fallback.

## Site shape on a fresh pull

`COPIUM_CONSTRUCTOR_TOKEN=... uv run copium pull` → `data/snapshots/2026-12-12T192232Z`, 4,991 records. All 4,991 carry `title` (always a string in this pull), `url` and `site`. The `site` values come in four kinds, listed by key only:

- **Researched, 4,890 records:** `site` has the keys `domain`, `organization {name, url, sameAs[]}`, `advertisers {google, meta, tiktok}`, `adCounts {google, meta}`, `otherAds[]` and `adsLeadingHere[]`. Each advertiser value is an object or null.
- **Not researched, 3 records:** `site` has the keys `domain` and `researched: false`.
- **No site, 98 records:** `site` is null.

`organization` is present with a `name` in every researched record.

## Evidence

- `uv run pytest -q` → 149 passed.
- `test_card_shows_title_brand_and_links_from_the_record` now uses invented `site` objects in constructor's shape:
  - With an organization: the brand shows `Harbor Light Co`.
  - Without one, `{domain, researched: false}`: the brand shows the domain.
  - With no site: no brand line.
- The test fails against the review page from before this change (1 failed, 21 passed).
