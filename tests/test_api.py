import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

from jobfeed.feed import is_fresher, load, search
from jobfeed.server import create_server

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"


def test_search_filters_and_sorts_newest_first():
    jobs = load(DATA_PATH)
    results = search(jobs, city="Pune", role_contains="analyst")
    assert len(results) > 0
    assert all(j["city"] == "Pune" for j in results)
    assert all("analyst" in j["title"].lower() for j in results)
    assert all(is_fresher(j) for j in results)
    dates = [j["posted_on"] for j in results]
    assert dates == sorted(dates, reverse=True)


def test_search_city_alias_and_fresher_only_flag():
    sample = [
        {"company": "Acme", "title": "Backend Intern", "city": "bangalore", "experience": "0-2 yrs", "posted_on": "2026-11-10", "url": "https://x/1"},
        {"company": "Beta", "title": "Backend Engineer", "city": "Bengaluru", "experience": "3-5 years", "posted_on": "2026-11-15", "url": "https://x/2"},
        {"company": "Acme", "title": "BACKEND INTERN", "city": "Bengaluru", "experience": "0-2 yrs", "posted_on": "2026-11-10", "url": "https://x/1?utm_source=feed"},
    ]
    fresher_only = search(sample, city="Bengaluru", role_contains="backend", fresher_only=True)
    assert len(fresher_only) == 1
    assert fresher_only[0]["company"] == "Acme"

    all_levels = search(sample, city="bangalore", role_contains="backend", fresher_only=False)
    assert [j["company"] for j in all_levels] == ["Beta", "Acme"]


def test_http_get_jobs_endpoint():
    server = create_server(host="127.0.0.1", port=0, data_path=DATA_PATH)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/jobs?city=Pune&q=analyst") as resp:
            assert resp.status == 200
            assert "application/json" in resp.headers.get("Content-Type", "")
            payload = json.loads(resp.read().decode("utf-8"))
        assert isinstance(payload, list)
        assert len(payload) > 0
        assert all(j["city"] == "Pune" and "analyst" in j["title"].lower() for j in payload)
        dates = [j["posted_on"] for j in payload]
        assert dates == sorted(dates, reverse=True)

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as home:
            assert home.status == 200
            html = home.read().decode("utf-8")
            assert "searchInput" in html and "citySelect" in html
    finally:
        server.shutdown()
        server.server_close()
