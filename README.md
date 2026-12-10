# Module 14 – Calculation BREAD UI

JWT login from Module 13, plus a front-end for Browse / Read / Edit / Add / Delete on calculations. Playwright covers the happy path and a few failure cases. CI still runs tests then pushes to Docker Hub.

## API

| Action | Method | Path |
|--------|--------|------|
| Browse | GET | `/calculations` |
| Read | GET | `/calculations/{id}` |
| Add | POST | `/calculations` |
| Edit | PUT / PATCH | `/calculations/{id}` |
| Delete | DELETE | `/calculations/{id}` |

All of those need `Authorization: Bearer <jwt>`.

## Front-end

| Page | URL |
|------|-----|
| Home | `/` |
| Register | `/register` |
| Login | `/login` |
| Calculations UI | `/app` |

After login/register you land on `/app`. Client checks: email/password on auth pages; numbers + operation (+ no divide-by-zero) on the calc form.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

## Run

```bash
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/register then use `/app` for BREAD.

## Tests

```bash
pytest tests/unit tests/integration -v

uvicorn main:app --host 127.0.0.1 --port 8000
pytest tests/e2e -v -m e2e --no-cov --browser chromium
```

## Docker

```bash
docker compose up --build
```

## Docker Hub

**https://hub.docker.com/r/andrewgaertner/module14-fastapi**

```bash
docker pull andrewgaertner/module14-fastapi:latest
docker run --rm -p 8000:8000 \
  -e DATABASE_URL=sqlite:///./app.db \
  -e SECRET_KEY=local-run-secret \
  andrewgaertner/module14-fastapi:latest
```

## CI secrets

| Secret | Purpose |
|--------|---------|
| `DOCKERHUB_USERNAME` | Hub username |
| `DOCKERHUB_TOKEN` | Hub token (read/write) |

Workflow: `.github/workflows/ci-cd.yml`

## Reflection

See `REFLECTION.md`.
