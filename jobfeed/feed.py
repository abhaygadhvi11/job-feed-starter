"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}
_TRACKING_PARAMS = {"ref", "source", "fbclid", "gclid", "campaign", "mc_cid", "mc_eid", "igshid"}


def _clean_text(value):
    return " ".join(str(value or "").strip().split()).lower()


def _canonical_url(url):
    raw = str(url or "").strip()
    if not raw:
        return ""
    parsed = urlsplit(raw)
    clean_query = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=True)
        if not k.lower().startswith("utm_") and k.lower() not in _TRACKING_PARAMS
    ]
    path = parsed.path.rstrip("/") or "/"
    return urlunsplit((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        path,
        urlencode(clean_query),
        "",
    ))


def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize_city(city):
    cleaned = " ".join(str(city or "").strip().split())
    if not cleaned:
        return ""
    return CITY_ALIASES.get(cleaned.lower(), cleaned.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = str(experience or "").lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience", ""))
    return y is not None and y <= 1


def dedupe(jobs):
    """Remove the same post listed twice (normalized company + title + city, or canonical URL)."""
    seen_keys, seen_urls, out = set(), set(), []
    for j in jobs:
        k = (
            _clean_text(j.get("company")),
            _clean_text(j.get("title")),
            normalize_city(j.get("city")).lower(),
        )
        u = _canonical_url(j.get("url"))
        if k in seen_keys or (u and u in seen_urls):
            continue
        seen_keys.add(k)
        if u:
            seen_urls.add(u)
        out.append(j)
    return out


def fresher_feed(jobs):
    # Filter to fresher-eligible posts before deduplicating so earlier senior roles
    # at the same company/title/city do not shadow valid fresher openings.
    fresher_jobs = [j for j in jobs if is_fresher(j)]
    return [dict(j, city=normalize_city(j.get("city", ""))) for j in dedupe(fresher_jobs)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter cleaned jobs by city, role keyword, and fresher eligibility, newest first."""
    base = (
        fresher_feed(jobs)
        if fresher_only
        else [dict(j, city=normalize_city(j.get("city", ""))) for j in dedupe(jobs)]
    )

    city_clean = _clean_text(city)
    if city_clean and city_clean not in {"all", "all cities"}:
        target_city = normalize_city(city).lower()
        base = [j for j in base if normalize_city(j.get("city", "")).lower() == target_city]

    query = _clean_text(role_contains)
    if query:
        base = [
            j for j in base
            if query in _clean_text(j.get("title", "")) or query in _clean_text(j.get("role", ""))
        ]

    return sorted(base, key=lambda j: str(j.get("posted_on") or ""), reverse=True)
