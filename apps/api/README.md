# NewDay API

FastAPI backend for the NewDay MVP.

## Development

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Default local data is stored under `apps/api/data/newday/`.

