# Answer Sheet — Fresher Job Feed Task (`job-feed-starter`)

**Repository:** [https://github.com/abhaygadhvi11/job-feed-starter](https://github.com/abhaygadhvi11/job-feed-starter)  
**Deployed Frontend:** [https://abhaygadhvi11.github.io/job-feed-starter/](https://abhaygadhvi11.github.io/job-feed-starter/)  
**Concise 8-Line Summary:** [NOTES.md](NOTES.md)

---

## 1. Executive Summary (Before vs. After on `data/jobs.json`)

Running the starter code unmodified on all **325 raw postings** (`J001`–`J325`) in `data/jobs.json` produced broken counts, split cities, surviving duplicates, and missing fresher roles:

| Metric | Starter Code (Before) | Fixed Pipeline (After) | Why It Changed |
| :--- | :---: | :---: | :--- |
| **Raw Input Rows** | `325` | `325` | `J001`–`J300` base posts + `25` `?utm_source=feed` clones (`J301`–`J325`) |
| **Clean Fresher Jobs Returned** | `132` | **`176`** | Recovered `"0-2 yrs"` (`25`), `"1-3 years"` (`24`), and `12` senior-shadowed jobs; removed remaining dupes |
| **Unique Canonical Cities** | `10` (fragmented) | **`7` (clean)** | Consolidated `"Delhi"` → `"New Delhi"`, `"Gurgaon"` → `"Gurugram"`, `"Navi Mumbai"` → `"Mumbai"`, `"bangalore"` → `"Bengaluru"` |
| **`0-2 yrs` / `1-3 years` Included** | `0` (`0` + `0`) | **`49`** (`25` + `24`) | Fixed `min_years()` taking upper bound instead of lowest number |
| **`GET /jobs?city=Pune&q=analyst`** | `0` results | **`1` result (`J156`)** | `J156` (`Acme Labs`, `Data Analyst`, `0-2 yrs`, `2026-11-13`) was previously dropped |
| **`pytest -v` Pass Rate** | `0/3` failed (`FFF`) | **`6/6` passed** | All `3` original starter tests in `tests/test_feed.py` (untouched) + `3` new tests in `tests/test_api.py` pass |

### Before vs. After City Distribution in `fresher_feed(load())`

| City | Before (Split Across 10 Labels) | After (Merged Into 7 Canonical Cities) | Source of Recovered Posts |
| :--- | :---: | :---: | :--- |
| **Mumbai** | `11` (`+ 12` stuck as `"Navi Mumbai"`) | **`33`** | Merged `"Navi Mumbai"`, plus `0-2 yrs`, `1-3 years`, and recovered shadowed jobs (`J141`, `J272`, `J273`) |
| **New Delhi** | `12` (`+ 10` stuck as `"Delhi"`) | **`29`** | Merged `"Delhi"`, plus `0-2 yrs`, `1-3 years`, and recovered shadowed jobs (`J110`, `J154`, `J217`, `J222`) |
| **Pune** | `26` | **`28`** | Recovered `0-2 yrs` (`J156`), `1-3 years` (`J269`), and `J125` (`Fresher`) while removing dupes |
| **Gurugram** | `12` (`+ 6` stuck as `"Gurgaon"`) | **`27`** | Merged `"Gurgaon"` cleanly into `"Gurugram"` |
| **Bengaluru** | `18` | **`24`** | Recovered `"bangalore"` + `0-2 yrs` (`J298`) and `1-3 years` posts |
| **Hyderabad** | `13` | **`18`** | Recovered `0-2 yrs` and `1-3 years` posts |
| **Remote** | `12` | **`17`** | Recovered `0-2 yrs`, `1-3 years`, `J223`, and `J241` |

---

## 2. Issue 1 — Root Causes Found & Exact Code Fixes (`jobfeed/feed.py`)

`tests/test_feed.py` was **never edited**. All fixes live in `jobfeed/feed.py` while keeping every original function name (`load`, `normalize_city`, `min_years`, `is_fresher`, `dedupe`, `fresher_feed`) intact.

### Bug 1: `min_years(experience)` judged range strings on the maximum instead of the minimum
- **Where:** `jobfeed/feed.py` (`min_years`)
- **Starter test failure (`tests/test_feed.py::test_min_years_takes_the_lowest_number`):** `min_years("0-2 yrs")` returned `2` instead of `0`.
- **Root cause:** `re.findall(r"\d+", e)` returned `['0', '2']` for `"0-2 yrs"` and `['1', '3']` for `"1-3 years"`, and the starter code indexed `nums[-1]` (the upper bound). Since `is_fresher` requires `y <= 1`, **every single `"0-2 yrs"` (`32` raw rows) and `"1-3 years"` (`32` raw rows)** failed validation — **64 fresher-eligible postings dropped**, including `J156` (`Data Analyst` in Pune, `"0-2 yrs"`).
- **Fix:** Switched to `min(int(n) for n in nums) if nums else None`. Now `"0-2 yrs" → 0` and `"1-3 years" → 1`.

### Bug 2: `normalize_city(city)` was case-sensitive against `CITY_ALIASES`
- **Where:** `jobfeed/feed.py` (`normalize_city`)
- **Starter test failure (`tests/test_feed.py::test_city_aliases_ignore_case`):** `normalize_city("Bangalore")` returned `'Bangalore'` instead of `'Bengaluru'`.
- **Root cause:** `CITY_ALIASES` only holds lowercase keys (`"bangalore"`, `"gurgaon"`, `"delhi"`, `"navi mumbai"`), while `normalize_city` looked up `city.strip()` without calling `.lower()`. Only exact lowercase `"bangalore"` (`27` rows) matched; capitalized values in `data/jobs.json` — `"Delhi"` (`28`), `"Gurgaon"` (`21`), and `"Navi Mumbai"` (`25`) — missed the alias dictionary and leaked unnormalized into the UI and API.
- **Fix:** Collapsed internal whitespace (`" ".join(str(city or "").strip().split())`) and looked up `.lower()` against `CITY_ALIASES`, falling back to `.title()` (`"PUNE" → "Pune"`).

### Bug 3: `dedupe(jobs)` was case-sensitive, ignored city aliases, and ignored URL tracking parameters
- **Where:** `jobfeed/feed.py` (`dedupe`)
- **Starter test failure (`tests/test_feed.py::test_dedupe_ignores_case_and_tracking_params`):** `dedupe([a, b])` returned `2` items instead of `1` on `"Data Analyst"` / `"Pune"` / `https://x/1` vs `"DATA ANALYST"` / `"pune"` / `https://x/1?utm_source=feed`.
- **Root cause:**
  1. The dedupe key `(j["company"], j["title"], j["city"])` performed raw case-sensitive string comparison (`"Data Analyst" != "DATA ANALYST"`, `"Pune" != "pune"`, `"bangalore" != "Bengaluru"`).
  2. `url` was ignored completely, failing to strip tracking parameters (`?utm_source=feed`).
  3. In `data/jobs.json`, rows **`J301`–`J325`** (`25` rows) are clones of earlier entries (`J006`–`J193`) with `?utm_source=feed` appended and `12` uppercase titles (e.g., `J302` uppercasing `J178`, `J304` uppercasing `J142`, `J306` uppercasing `J153`).
- **Fix:** Added `_clean_text()` (whitespace-collapsed lowercase) and `_canonical_url()` (lowercases scheme/host, strips trailing slashes and fragments, strips `utm_*`, `ref`, `source`, `fbclid`, `gclid`, `campaign`, `mc_cid`, `mc_eid`, `igshid` while preserving meaningful query params like `?id=`). `dedupe` checks both normalized `(company, title, normalize_city(city).lower())` and non-empty canonical URLs.

### Bug 4 (Discovered via Data Audit): `fresher_feed` deduplicated before filtering freshers, hiding 12 fresher jobs
- **Where:** `jobfeed/feed.py` (`fresher_feed`) + `data/jobs.json`
- **Root cause:** Originally `fresher_feed` executed `[... for j in dedupe(jobs) if is_fresher(j)]`. Because `jobs.json` contains multiple roles per `(company, title, canonical_city)` across different experience tiers and URLs, an earlier non-fresher opening (`2+ years`, `3-5 years`, `5+ years`) got kept by `dedupe`, caused the later fresher opening at that same `(company, title, city)` to be discarded as a "duplicate", and then got filtered out itself by `is_fresher`.
- **Exact 12 fresher rows recovered by filtering `is_fresher` before `dedupe` (`164 → 176`):**
  1. `J110` (`Orbit Retail` | `Backend Engineer` | `New Delhi` | `Fresher`) — shadowed by `J065` (`5+ years`, `Delhi`)
  2. `J125` (`Lotus Health` | `Associate Product Manager` | `Pune` | `Fresher`) — shadowed by `J058` (`2+ years`, `Pune`)
  3. `J141` (`Acme Labs` | `Associate Product Manager` | `Mumbai` | `0-1 years`) — shadowed by `J130` (`3-5 years`, `Navi Mumbai`)
  4. `J154` (`Pixel Foods` | `Frontend Developer` | `New Delhi` | `Fresher`) — shadowed by `J091` (`5+ years`, `Delhi`)
  5. `J217` (`Saffron Media` | `Frontend Developer` | `New Delhi` | `Freshers welcome`) — shadowed by `J078` (`3-5 years`, `Delhi`)
  6. `J222` (`Lotus Health` | `Software Engineer Intern` | `New Delhi` | `0-2 yrs`) — shadowed by `J184` (`5+ years`, `New Delhi`)
  7. `J223` (`Lotus Health` | `Marketing Intern` | `Remote` | `Fresher`) — shadowed by `J059` (`5+ years`, `Remote`)
  8. `J241` (`Orbit Retail` | `Data Analyst` | `Remote` | `Internship`) — shadowed by `J237` (`2+ years`, `Remote`)
  9. `J269` (`Quanta AI` | `Sales Executive` | `Pune` | `1-3 years`) — shadowed by `J164` (`5+ years`, `Pune`)
  10. `J272` (`Pixel Foods` | `Data Analyst` | `Mumbai` | `0-1 years`) — shadowed by `J041` (`3-5 years`, `Navi Mumbai`) & `J069` (`5+ years`)
  11. `J273` (`Pixel Foods` | `Marketing Intern` | `Mumbai` | `0-1 years`) — shadowed by `J214` (`5+ years`, `Mumbai`)
  12. `J298` (`Pixel Foods` | `Associate Product Manager` | `Bengaluru` | `0-2 yrs`) — shadowed by `J208` (`3-5 years`, `Bengaluru`)

### Packaging Detail: Why running `pytest` failed initially
- Running `pytest -v` directly failed collection (`ModuleNotFoundError: No module named 'jobfeed'`) when invoked outside `python -m pytest` or from a parent workspace directory because `tests/` had no root path hint.
- **Fix:** Added `pyproject.toml` (`pythonpath = ["."]`, `testpaths = ["tests"]`) and `tests/conftest.py` while keeping `tests/test_feed.py` completely untouched.

---

## 3. Issue 2 — Backend Track (`search()` + `GET /jobs` API)

### 3.1 `search(jobs, city=None, role_contains=None, fresher_only=True)` in `jobfeed/feed.py`
- Preserves the exact signature requested in `ISSUE.md`.
- Uses `fresher_feed(jobs)` when `fresher_only=True`, or normalized/deduplicated `jobs` when `fresher_only=False`.
- Matches `city` case-insensitively after alias normalization (`city="bangalore"` matches `"Bengaluru"` rows; `city="all"` or empty returns all cities).
- Matches `role_contains` as a normalized case-insensitive substring against `title` (and `role` if present).
- Returns results sorted **newest first** (`posted_on` descending via Python's stable sort, preserving input order if `posted_on` is omitted).

### 3.2 HTTP Server (`jobfeed/server.py`)
- Built with Python's standard library (`ThreadingHTTPServer`) for zero external dependencies (`python -m jobfeed.server --port 8000`).
- Routes exposed:
  - `GET /jobs?city=Pune&q=analyst` (also supports `fresher_only=false` and `role_contains`) → `200 application/json`, CORS enabled, newest-first JSON array.
  - `GET /`, `GET /data/jobs.json`, `GET /beepLogo.svg`, `GET /health` (`{"status": "ok"}`).

### Sample Verified Responses
- `GET /jobs?city=Pune&q=analyst`:
  ```json
  [
    {
      "id": "J156",
      "title": "Data Analyst",
      "company": "Acme Labs",
      "city": "Pune",
      "experience": "0-2 yrs",
      "posted_on": "2026-11-13",
      "url": "https://jobs.example.com/156"
    }
  ]
  ```
- `GET /jobs` (all `176` fresher jobs, top 3 newest):
  1. `J051` | `2026-11-30` | `Orbit Retail` | `Associate Product Manager` | `Gurugram` | `Internship`
  2. `J068` | `2026-11-30` | `Lotus Health` | `Graphic Designer Intern` | `Mumbai` | `1-3 years`
  3. `J191` | `2026-11-30` | `Acme Labs` | `Business Development Associate` | `Mumbai` | `0-1 years`

---

## 4. Issue 3 — Frontend Track (`index.html`, Mobile-First & Deployed)

- **Live URL:** [https://abhaygadhvi11.github.io/job-feed-starter/](https://abhaygadhvi11.github.io/job-feed-starter/)
- **Data Cleaning Parity:** When deployed statically on GitHub Pages (no Python backend), `index.html` fetches `./data/jobs.json` and runs the exact same JS cleaning pipeline (`normalizeCity`, `minYears`, `isFresher`, `canonicalUrl`, fresher-first `dedupe`, `posted_on` descending sort) verified via Node.js to produce the identical **`176`** fresher roles and **`J156`** on `Pune + analyst`. When run behind `jobfeed.server` on port `8000`, it queries `/jobs?fresher_only=true` directly.
- **Mobile-First UX Fixes Built & Verified:**
  1. **Bounded Custom City Dropdown:** Replaced the native HTML `<select>` popup (which spawned an OS menu overflowing past the right edge of narrow mobile emulators) with an in-DOM CSS-bounded dropdown (`#cityDropdown` / `#cityMenu` pinned `left: 0; right: 0; width: 100%`) synced with horizontally scrollable city filter chips (`Mumbai (33)`, `New Delhi (29)`, `Pune (28)`, `Gurugram (27)`, `Bengaluru (24)`, `Hyderabad (18)`, `Remote (17)`).
  2. **Zero Horizontal Page Overflow:** Added `html, body { overflow-x: clip }`, `minmax(0, 1fr)` CSS grid tracks (instead of `1fr`), `min-width: 0` on card title flex wrappers, removed negative `.chips` horizontal margins, and ensured `16px` input font-size to prevent iOS focus zoom.
  3. **EventBeep Visual Identity:** Styled with EventBeep's warm ivory canvas (`#FFFDF2`), midnight navy (`#002032`), royal blue (`#4C63DB`), butter yellow (`#FFE88A`), flame orange (`#F6822D`), official logo (`beepLogo.svg`), `Plus Jakarta Sans`, and `Patrick Hand` student stickers.

---

## 5. Verification Log & What Was Thrown Away

### Automated Test Output (`pytest -v`)
```text
tests/test_api.py::test_search_filters_and_sorts_newest_first PASSED     [ 16%]
tests/test_api.py::test_search_city_alias_and_fresher_only_flag PASSED   [ 33%]
tests/test_api.py::test_http_get_jobs_endpoint PASSED                    [ 50%]
tests/test_feed.py::test_city_aliases_ignore_case PASSED                 [ 66%]
tests/test_feed.py::test_min_years_takes_the_lowest_number PASSED        [ 83%]
tests/test_feed.py::test_dedupe_ignores_case_and_tracking_params PASSED  [100%]

6 passed
```

### Live Static Hosting Checks (GitHub Pages)
- `GET https://abhaygadhvi11.github.io/job-feed-starter/` → `HTTP 200` (`25,923` bytes, confirmed `overflow-x: clip` and `minmax(0, 1fr)`)
- `GET https://abhaygadhvi11.github.io/job-feed-starter/beepLogo.svg` → `HTTP 200` (`10,173` bytes)
- `GET https://abhaygadhvi11.github.io/job-feed-starter/data/jobs.json` → `HTTP 200` (`67,154` bytes, `325` raw rows)

### What Was Thrown Away / Left Out Intentionally
1. **`101` non-fresher rows (`2+`, `3-5`, `5+ years`) and `25` `?utm_source=feed` duplicates (`J301`–`J325`)** plus same-tier dupes (`325` raw → `176` clean jobs).
2. **External web frameworks & CSS/JS build chains** (FastAPI/Flask/Tailwind CDN) — dropped in favor of zero-dependency Python stdlib `ThreadingHTTPServer` and plain responsive CSS/JS so the repo runs with zero installs beyond `pytest`.
3. **Native browser `<select>` UI popup** — discarded for `#cityDropdown` after Chrome DevTools mobile emulation showed native OS popups overflowing narrow viewports.

---

## 6. Prompts & AI Workflow Used

Rather than one-shotting the repo, I drove the implementation through targeted verification and UI-review prompts:

1. **Test-First Root-Cause Check:** *"Run the existing starter tests first and verify whether the code root causes, test failures, and `data/jobs.json` anomalies all point to the same underlying bugs."*  
   - Confirmed the 3 failing tests (`min_years`, `normalize_city`, `dedupe`) and surfaced the 4th data-loss issue (`fresher_feed` deduping before filtering freshers, which hid 12 jobs like `J272`).
2. **Scoped Bug Fixes + Backend Track (`tests/test_feed.py` untouched):** *"Fix all 4 bugs in `jobfeed/feed.py` without editing the starter tests, implement `search(...)` and `GET /jobs` sorted newest first, add the mobile-first frontend, and summarize in `NOTES.md` (max 10 lines)."*
3. **Mobile Screenshot QA Loop (2 Iterations):**  
   - **Dropdown Overflow Fix:** Uploaded a mobile emulator screenshot showing the native `<select>` menu extending beyond the viewport — prompted to keep the dropdown (rather than hiding it on mobile) and constrain its width strictly inside the screen (`#cityDropdown` + `#cityMenu`).
   - **Horizontal Margin/Padding Lock:** Uploaded follow-up mobile screenshots where horizontal page scrolling clipped the left edge of the counter — prompted a layout audit that fixed `1fr` → `minmax(0, 1fr)` grid tracks, removed `.chips` negative margins, prevented header subtitle wrapping overflow, and locked `overflow-x: clip`.
4. **Brand Consistency & Deployment:** *"Carry over the colors, typography, and SVG logo from the previous EventBeep assignment (`#FFFDF2`, `#002032`, `#4C63DB`, `#FFE88A`, `beepLogo.svg`), add this full benchmark answer sheet with exact row IDs, and push live to GitHub & GitHub Pages."*
