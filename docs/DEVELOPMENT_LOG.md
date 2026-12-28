# Development Log

## December 28, 2026

- Inspected the local checkout: no application files, dependency manifests, tests, or Docker setup exist. The initial state had an unborn `main`; the configured origin advertised no branches. The referenced `christ-mercyland-frontend/playwright.config.ts` is absent.
- A concurrent workspace update established branch `feature/drive-weather-foundation` and a single initial commit containing only the existing README. Preserved that branch and README.
- Recorded the proposed architecture, provider feasibility, domain methodology, design direction, and initial risk register in `ARCHITECTURE.md`.
- Recorded delivery milestones and acceptance gates in `IMPLEMENTATION_CHECKLIST.md`.
- Provider constraints: OpenRouteService supports HGV routing and requests up to three alternatives, but actual output can be fewer; hosted Open-Meteo free API is non-commercial; public Nominatim is not suitable for autocomplete; OSM community tiles are not an unlimited production service.
- Local toolchain check: Docker Compose v2.40.3 and Docker Engine 29.1.2 are available; Node v22.14.0/npm 10.9.2 and Python 3.10.11 are available. The `py` launcher is not installed.
- Implemented the first pure backend domain slice in `backend/apps/analysis/domain/risk.py`: Decimal-based wind/rain/snow classification, strict 30,000/40,000 lb load overrides using SI internal load, explicit unknown risk for fully missing weather, and invalid/negative value rejection.
- Added 9 Python `unittest` cases covering all risk boundaries, load boundaries, condition aggregation, missing data, invalid values, light/zero loads, and exact lb-to-kg conversion. Verified with `python -m unittest discover -s apps/analysis/tests -v` from `backend/`: 9/9 passed.
- Added cumulative-polyline checkpoint sampling with spherical segment interpolation, endpoint inclusion, duplicate-vertex handling, provider timing anchors, and a documented distance-proportional ETA fallback. Invalid geometry, intervals, duration, timezone, and non-finite timing data are rejected.
- Added 6 checkpoint tests. Re-ran the backend suite: 15/15 passed; `python -m compileall -q apps` and `git diff --check` passed.
- Added checkpoint-to-segment mile accounting, unknown-forecast miles, weighted average known risk, No Travel route exclusion, and lexicographical recommendation ordering. Routes with no known forecast average sort after measurable routes; a No Travel destination checkpoint still blocks its route.
- Added 9 recommendation tests for each ordering priority, hard exclusion, all-blocked/no-route states, missing forecast, segment-mile totals, and invalid checkpoints. The full backend suite passes 24/24 tests.
- Added Open-Meteo response normalization for UTC forecast timestamps, wind km/h to mph, rain plus showers mm to in/hr, and snowfall cm to in/hr. Missing provider values remain null; malformed array lengths and invalid measurements raise a provider-data error.
- Added 6 weather conversion/normalization tests. The full backend suite passes 30/30 tests.
- Added the Django/DRF operational shell, PostgreSQL-backed Docker Compose services, environment template, and React/Vite/Tailwind frontend shell with Poppins and TanStack Query.
- Added health, OpenAPI schema, and Swagger UI endpoints. Installed Django auth models required by schema generation and added the analysis package marker needed by test discovery.
- Rebuilt Compose containers and verified PostgreSQL/backend/frontend health; `/api/health/`, `/api/schema/`, `/api/docs/`, and the frontend return HTTP 200.
- Verified the backend suite passes 33/33 tests, the frontend TypeScript/Vite production build succeeds, `docker compose config --quiet` succeeds, and `git diff --check` is clean.
- The frontend is still an application shell; route planning, real provider adapters, map, and interactive forecast are not implemented yet.

## Provider integration

The retired ORS domain returned HTTP 410. Switched to HeiGIT Photon and openrouteservice driving-hgv. Live Heidelberg to Mannheim returned three geometries (274, 313 and 314 vertices). Batches of UTC Open-Meteo forecasts supply ETA-based comparisons for departure offsets 0 through 48. Incomplete routes and terminal No Travel hazards are excluded. Added HTTP fixture tests and source mounts for local Django development.

## Planner and browser validation

Replaced the service shell with international search, formatted cargo input, unit switching, a trip map, provider-backed comparison cards and checkpoint tables. Enabled Windows bind-mount polling and a same-origin API proxy. Chromium exposed a global SVG rule shrinking the Leaflet overlay; scoped the rule to icons. Verified checkpoint hit boxes, decoded map tiles and live popup updates through +48 hours. Captured screenshots at nine widths from 360 to 1,600 px.
