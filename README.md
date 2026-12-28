# Drive Weather

Weather-aware truck route planning. This repository is under active development. The current build includes the Django operational API, the risk/checkpoint/recommendation domain modules, and a React service shell; provider-backed route planning and the map are not available yet.

## Local setup on Windows 11

Prerequisites: Docker Desktop with the Compose v2 plugin. From PowerShell at the repository root:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
docker compose ps
```

The API is at `http://localhost:8000`, API docs at `http://localhost:8000/api/docs/`, and the Vite app at `http://localhost:5173`. PostgreSQL data is stored in the `postgres_data` named volume. Stop services with `docker compose down`; this preserves the database volume. To remove persisted local data intentionally, use `docker compose down --volumes`.

## Configuration

`.env.example` documents local Django, PostgreSQL, CORS, throttling, routing-provider, and weather-provider settings. Provider credentials belong only in `.env` and are never bundled into the frontend. No routing API key is included. The current frontend does not yet call routing or weather providers.

## Verification

```powershell
docker compose exec -T backend python manage.py test config apps.analysis.tests -v 2
docker compose exec -T backend python manage.py check
docker compose config --quiet
Push-Location frontend
npm run build
Pop-Location
```

The backend tests cover weather risk thresholds and load overrides, unit normalization, checkpoint and ETA calculations, route segment accounting, and recommendation ordering. Health, OpenAPI, and Swagger endpoints are also tested.

## Architecture and limitations

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for provider feasibility, risk methodology, system boundaries, and the initial risk register. See [docs/IMPLEMENTATION_CHECKLIST.md](docs/IMPLEMENTATION_CHECKLIST.md) for delivery status and acceptance gates, and [docs/DEVELOPMENT_LOG.md](docs/DEVELOPMENT_LOG.md) for verified milestones.

OpenRouteService HGV directions and genuine alternatives require provider credentials and may return fewer than three distinct routes. Open-Meteo's hosted free tier is restricted to non-commercial use. Public OpenStreetMap Nominatim is not used for autocomplete. Live provider integration and deployment have not been verified.
