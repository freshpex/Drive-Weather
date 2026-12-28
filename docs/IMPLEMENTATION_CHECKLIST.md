# Implementation Checklist

## Initial assessment

- [x] Inspect the entire local checkout, Git state, branch, remote, and configurations.
- [x] Confirm the checkout has no tracked application files or inherited Docker configuration.
- [x] Research routing, weather, geocoding, and map feasibility and record limitations.
- [x] Record architecture, layout, methodology, and risk register in `ARCHITECTURE.md`.
- [x] Confirm and use the dedicated `feature/drive-weather-foundation` development branch.

## Delivery milestones

- [x] Bootstrap Django/DRF, React/Vite/TypeScript/Tailwind, Compose/PostgreSQL, environment samples, and health checks.
- [x] Implement and test the pure backend risk thresholds, load overrides, missing-data state, and lb-to-kg conversion.
- [x] Implement and test Open-Meteo hourly weather unit normalization.
- [x] Implement geometry-based checkpoints and provider-timing/route-distance ETA interpolation.
- [x] Implement risk-mile summaries and exact lexicographical recommendation ordering with No Travel exclusion.
- [x] Add provider-neutral route response contracts and planning-request validation.
- [x] Integrate a configurable HGV routing/geocoding adapter; prove routes are distinct and represent short provider output truthfully.
- [x] Integrate configurable Open-Meteo HTTP access with batching, cache, request throttling, timestamps, and commercial-use controls.
- [x] Build responsive route-planning UI, formatted numeric inputs, autocomplete, route results, and errors/loading states.
- [x] Add Leaflet route/checkpoint layers, actual-data heatmap methodology, and forecast timeline.
- [ ] Add focused frontend/backend tests, accessibility and responsive checks, production build, and end-to-end verification where runtime permits.
- [ ] Complete README, development log, provider attribution, deployment instructions, and known limitations.
- [x] Commit and push verified milestones to the configured development branch.

## Acceptance gates

- [x] Risk boundaries and load thresholds are tested at exact edges.
- [x] No Travel is categorical and cannot be recommended.
- [x] Route ranking is lexicographical with real segment miles and transparent missing coverage.
- [x] Geometry-based checkpoint distance and arrival-time weather association are verified.
- [x] API returns only real route alternatives; no fabricated weather or route data.
- [x] Comma formatting round-trips to correct numeric API values without cursor jumps.
- [x] Map and forecast slider update from real provider-backed data and clearly show unavailable forecast periods.
- [ ] Windows PowerShell setup, Compose health, backend tests, frontend tests, lint/typecheck, and production build are verified.
