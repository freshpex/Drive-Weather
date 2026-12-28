# Drive Weather Architecture Assessment

**Assessment date:** December 28, 2026

**Repository state at first inspection:** No application source or configuration; the configured `origin` advertised no branches. Since that inspection, a concurrent workspace update created an initial commit with a one-line README and branch `feature/drive-weather-foundation`.
**Working branch:** `feature/drive-weather-foundation`

## Executive assessment

There is no existing application, dependency manifest, test suite, or Docker configuration in this checkout. The existing README is preserved. The referenced `christ-mercyland-frontend/playwright.config.ts` does not exist here. The remote's only branch contains the same README-only initial commit and provides no application baseline. Work can proceed as a new application without overwriting local source.

The core design is feasible with Django REST Framework, React/Vite, PostgreSQL, Leaflet, and replaceable provider adapters. Important limits must remain visible in product behavior: routing providers cannot promise three alternatives for every origin/destination pair; Open-Meteo's hosted free API is not licensed for commercial use; public Nominatim is not suitable for autocomplete; and forecast values past provider availability must be shown as unavailable, not extrapolated.

## Proposed architecture

```text
React/Vite planner
  | typed REST requests, TanStack Query
  v
Django REST API
  |-- route-planning orchestration
  |    |-- geocoding adapter
  |    |-- routing adapter (HGV, alternatives requested)
  |    |-- route geometry/checkpoint/ETA domain services
  |    |-- batched weather adapter and cache
  |    |-- risk and lexicographical recommendation domain services
  |-- request validation, throttling, structured errors, OpenAPI
  v
PostgreSQL (saved plans and operational metadata only when needed)
```

The backend owns all provider credentials and all route, ETA, unit normalization, risk, segment attribution, and recommendation calculations. Provider DTOs are normalized at adapter boundaries. A route plan is calculated from current provider data; only user-saved plans and useful cache metadata need persistence. Weather observations remain marked with their provider timestamp and forecast availability.

### Domain boundaries

- `planning`: validated request and orchestration; no business thresholds.
- `geocoding`: provider interface and normalized candidates with region/locale metadata.
- `routing`: provider interface, HGV restrictions, route alternatives, geometry and segment metadata.
- `checkpoints`: distance-along-polyline sampling, cumulative progress, and ETA interpolation.
- `weather`: provider batching, cache, rate control, unit conversion, timestamp alignment, missing-data states.
- `risk`: centralized thresholds, load overrides, worst-condition aggregation, and no-travel hard constraint.
- `recommendations`: checkpoint-to-segment attribution and lexicographical ranking.
- `api`: DRF serializers/views, throttles, error translation, OpenAPI schema.

### Proposed repository layout

```text
backend/
  config/                 Django settings, URL configuration, ASGI/WSGI
  apps/planning/          API contract and orchestration
  apps/geocoding/         provider adapters and normalized locations
  apps/routing/           route provider adapters and route DTOs
  apps/analysis/          checkpoints, ETAs, weather, risk, recommendations
  apps/plans/             optional saved-plan persistence
  tests/                  domain, adapter, and API tests
frontend/
  src/app/                app shell and route composition
  src/features/planner/   route form, results, forecast timeline
  src/features/map/       Leaflet map, route layers, checkpoint details
  src/components/         shared controls, loading, error and empty states
  src/services/           typed API client and query keys
  src/domain/             types and display-only formatting helpers
  src/styles/             tokens and global styles
  tests/                  components and user-flow tests
docs/                     architecture, checklist, development log
compose.yaml
.env.example
README.md
```

## Integration feasibility

| Capability | Candidate and evidence | Decision and limitation |
| --- | --- | --- |
| Global truck routes | OpenRouteService Directions documents the `driving-hgv` profile, vehicle restrictions, and an `alternative_routes` option with `target_count` up to 3. | First adapter. Request up to three alternatives, but render and rank only distinct routes actually returned. HGV profile coverage and OSM restriction completeness vary by region; routing is a planning aid, not regulatory clearance. Provider quotas apply. |
| Self-hosted routing fallback | OpenRouteService is open source and can be self-hosted with OSM data. | Keep the provider interface stable. A global self-hosted graph is operationally large; do not imply it is a zero-cost turnkey substitute. |
| Geocoding/autocomplete | ORS exposes geocoding endpoints; Photon/Pelias are possible replaceable adapters. | Do not use the public Nominatim endpoint for autocomplete: its usage policy prohibits it. Add debouncing, request cancellation, and per-provider limits. Confirm applicable provider terms before a public/commercial deployment. |
| Weather | Open-Meteo Forecast API supports hourly `wind_speed_10m`, `rain`, `showers`, and `snowfall`; configurable units and multiple coordinates can be requested. | Normalize wind to mph and precipitation rates to inches/hour. Hosted free API is for non-commercial use; production commercial use needs an eligible paid license or a separately operated self-hosted Open-Meteo service under its license. Do not call a free API from production until use is confirmed compliant. |
| Map tiles | OpenStreetMap data rendered through Leaflet; use an OSM-derived tile provider with its own documented policy or self-hosted tiles for scale. | Leaflet is a renderer, not a tile service. Attribute OpenStreetMap and respect tile-service caching/traffic rules; do not rely on the public community tile service as unlimited production hosting. |
| Persistence | PostgreSQL via Docker Compose. | Persist saved plans only if a user workflow requires them; short-lived provider cache can use Django cache/PostgreSQL initially with TTL and bounded entries. |

Provider references (checked December 28, 2026):

- OpenRouteService API: https://openrouteservice.org/dev/#/api-docs
- OpenRouteService restrictions and profiles: https://giscience.github.io/openrouteservice/
- OpenRouteService source: https://github.com/GIScience/openrouteservice
- Open-Meteo API documentation: https://open-meteo.com/en/docs
- Open-Meteo terms and pricing: https://open-meteo.com/en/pricing
- Open-Meteo self-hosting: https://github.com/open-meteo/open-meteo
- Nominatim usage policy: https://operations.osmfoundation.org/policies/nominatim/
- OSM tile usage policy: https://operations.osmfoundation.org/policies/tiles/

## Business and data methodology

- Internal distance is meters, speed is meters/second, load is kilograms, and timestamps are UTC. API inputs and displays carry explicit units and region-aware preferences. Convert the requested 10/25/50-mile interval into meters at the API boundary; preserve the original unit for display.
- Checkpoints are sampled by cumulative polyline distance, not straight-line distance. Include endpoints, deduplicate near-coincident endpoint samples, and cap checkpoint count via validation or controlled batching.
- When provider legs/steps have durations, use cumulative durations. Otherwise interpolate total route duration linearly by cumulative route-distance fraction and identify the interpolation method in response metadata.
- A checkpoint risk applies to the downstream half-open distance interval up to the next checkpoint; the final interval ends at destination. The destination checkpoint has no downstream miles, but a `NO_TRAVEL` destination checkpoint still blocks that route. Report missing-forecast miles separately rather than treating them as safe.
- Classify each available weather measurement with the stated inclusive/exclusive boundaries, apply load overrides, and use the worst resulting classification at each checkpoint. `NO_TRAVEL` is categorical and never enters average-risk arithmetic.
- Rank routes lexicographically by severe miles, high-risk miles, average ordinal risk, then duration. Average risk is the route-mile-weighted mean of known checkpoint risk levels (`LOW` = 0 through `SEVERE` = 3); unknown miles are reported separately and never counted as low. A route with no known forecast miles has no average and sorts after routes with a measurable average. Exclude any route with a `NO_TRAVEL` checkpoint from recommendation. If all candidates are blocked, state that no safe option was identified. Do not synthesize route alternatives.
- Open-Meteo hourly rain/showers values are model forecast accumulations for hourly periods, not instantaneous roadside sensor readings. Label forecast time and source and avoid claiming sub-grid precision for checkpoint heatmaps.
- Forecast offset is relative to requested departure. For route assessment, use each checkpoint's calculated arrival time. For map timeline inspection, select an offset and recompute/display the provider values for each checkpoint at that forecast time when available.

## Design direction

The primary surface is a route-planning workbench, not a generic analytics dashboard: a compact deep-navy rail anchors a white, left-aligned workspace; the route map is the largest continuous surface; route comparisons and checkpoint details sit in a restrained side column on wide screens and become selectable stacked panels on phones. A thin route-colored line and checkpoint strip are the signature visual motif, while risk uses consistent teal/amber/red plus explicit labels and shapes.

- Palette: dispatch navy `#142A3A`, slate `#526B7B`, white `#FFFFFF`, route teal `#167D78`, warning amber `#C98318`, danger red `#B43F3B`, neutral background `#F3F6F7`.
- Type: Poppins for product and control text, with tabular numerals for measurements; no display-face pairing or all-caps labels.
- Density: operationally scannable, stable dimensions for map and controls, 4-8 px radii, subtle borders, no decorative gradients or repeated nested cards.
- Responsive behavior: input flow remains a usable form; map and route details reorder into single-column sections at phone widths; controls meet touch-target sizing.
- Image concept status: no image-generation capability is exposed in this session. This written design direction is the current specification; no generated concept screenshot is being claimed.

## Initial risk register

| Risk | Severity | Mitigation |
| --- | --- | --- |
| Fewer than three genuine HGV routes returned | High | Treat route count as provider output, label the actual count, never fabricate alternatives, retain provider and request metadata. |
| Truck restrictions absent/inaccurate in source map data | High | Send vehicle dimensions/weight when supplied and supported; expose provider profile and restrictions applied; document regional coverage; never label a route legally certified. |
| Commercial use conflicts with hosted Open-Meteo free tier | High | Default local development to visibly identified live API use only under allowed conditions; require deployment operator to select paid or self-hosted compliant endpoint before commercial launch. |
| Public geocoder or tile endpoint overloaded or disallowed | High | Adapter/configuration boundary, debounce/cache, attribution, and a production-appropriate provider or self-hosted service. |
| Forecast missing at arrival or beyond provider window | High | Per-checkpoint availability state, unknown-risk miles, no extrapolation, clear warning in ranking and UI. |
| Risk boundaries and segment attribution produce unsafe ranking | High | Pure backend domain functions with exhaustive boundary/property tests and lexicographical tuple sorting. |
| Long route exceeds API request size/rate limit | Medium | Coordinate batching, response caching, bounded concurrency, provider throttles, and clear partial-data response. |
| Global coverage and unit expectations differ by locale | Medium | Keep all calculations SI; choose input/display units per location with explicit user-visible units and overrideable preference. |
| Empty checkout offers no inherited CI or deployment pipeline | Medium | Add reproducible Compose, test commands, health checks, and a documented local verification baseline. |

## Decisions and approvals

No product decision blocks the initial implementation. The provider interfaces will remain replaceable. Before commercial deployment, an operator must choose and configure compliant commercial routing, geocoding, weather, and tile services; this is an operational licensing decision, not an implementation-time guess. No paid subscription, provider account, or API key has been created. Commits will be pushed only to the configured development branch after verification.
