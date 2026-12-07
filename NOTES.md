# Notes

- **What broke:** `min_years` picked the upper bound (`nums[-1]`), dropping 64 `"0-2 yrs"` and `"1-3 years"` fresher posts.
- **What broke:** `normalize_city` and `dedupe` were case-sensitive, ignored URL tracking params (`?utm_source=feed`), and `fresher_feed` deduped before filtering so 12 senior posts shadowed fresher listings.
- **What changed:** Fixed `normalize_city` (strip/collapse/lowercase before alias lookup) and `min_years` (`min` integer) without touching `tests/test_feed.py`.
- **What changed:** Updated `dedupe` to check normalized `(company, title, city)` plus query-stripped canonical URLs, and filtered freshers first inside `fresher_feed`.
- **What changed:** Added newest-first `search()` in `jobfeed/feed.py`, stdlib `GET /jobs` API in `jobfeed/server.py`, and EventBeep-styled mobile-first `index.html`.
- **What was thrown away:** Dropped senior (`2+`/`3-5`/`5+ yrs`) and 25 duplicate/tracking posts (`325` -> `176`), native `<select>` popups (overflowed mobile), and external framework bloat.
