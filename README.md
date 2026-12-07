# job-feed-starter

Cleaned Indian fresher job feed (0–1 YOE & internships) built from `data/jobs.json` (325 raw posts -> 176 verified fresher posts).

## Run Tests

```bash
pip install pytest
pytest -q
```

## Run Backend API & Frontend Locally

```bash
python -m jobfeed.server --port 8000
```

- Web UI: `http://127.0.0.1:8000/`
- JSON API: `GET http://127.0.0.1:8000/jobs?city=Pune&q=analyst`
