# Status board

A small Django REST service that records health checks for named services and
reports each one's availability, built to exercise a GitHub Actions pipeline
end to end.

## API

| Route | Purpose |
|---|---|
| `GET /healthz` | Liveness: the process answers |
| `GET /readyz` | Readiness: the database answers (503 if not) |
| `GET, POST /api/services/` | List or register services |
| `GET, POST /api/services/<id>/checks/` | List or record check results |

Each service reports `availability`, the percentage of its 100 most recent
checks that passed, and `last_status` (`up`, `down` or `unknown`).

The API has no authentication. It is a demonstration, not a deployable product.

## Pipeline

`.github/workflows/ci.yml` runs on every push to `main` and every pull request.

1. **lint**: `ruff check` and `ruff format --check`.
2. **test**: fails if a model change has no migration, then runs the test suite.
3. **image** (only if both pass): builds the Docker image, starts it and waits
   for `/readyz`, then scans it with Trivy and fails on any High or Critical
   vulnerability that has a fix.

## Run it locally

```
python -m venv .venv
.venv/Scripts/pip install -r requirements-dev.txt    # bin/ on Linux and macOS
export DEBUG=true
.venv/Scripts/python manage.py migrate
.venv/Scripts/python manage.py test
.venv/Scripts/python manage.py runserver
```

Or as a container:

```
docker build -t statusboard .
docker run -p 8000:8000 -e DJANGO_SECRET_KEY=change-me statusboard
```
