Story:
Each review card shows the page's brand under its title. constructor's records now carry `site` as an object, so the card would print a raw dictionary instead of a brand.

Business:
constructor (18275), live since 19:15 UTC: every dataset.records record carries `title` (string or null), `url` (https://swipes.parkerlabs.co/swipes/<swipeId>) and `site`, the object swipe.get returns: `domain`, plus `organization` and `advertisers` when the site was researched. copium/review.py's `heading_html` escapes `record["site"]` as a string today. Decided: the brand line shows the organization's name when `site.organization` has one, else `site.domain`; read the exact `organization` shape from a fresh pull, not from a guess. Records pulled before 19:15 UTC lack all three fields and keep today's fallback. Never put swipe text in a test or a fixture; the fixture `site` objects are invented. No paid spend.

Goal:
copium/review.py      <- brand from site.organization's name, else site.domain
tests/test_review.py  <- fixtures carry site as an object in constructor's shape: with organization, without it, and absent

Verification:
- `COPIUM_CONSTRUCTOR_TOKEN="$(cmod secrets get copium constructor-token)" uv run copium pull` writes a snapshot whose records carry title, site and url; report the `site` shape you found (keys only, no swipe text).
- `uv run pytest` passes; the new tests fail on the code before your change.

Architecture:
* copium/review.py, tests/test_review.py, the page and its tests

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
