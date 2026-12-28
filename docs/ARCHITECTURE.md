# Drive Weather Architecture Assessment

The backend owns all provider credentials and all route, ETA, unit normalization, risk, segment attribution, and recommendation calculations. Provider DTOs are normalized at adapter boundaries. A route plan is calculated from current provider data; only user-saved plans and useful cache metadata are persistence. Weather observations remain marked with the provider timestamp and forecast availability.

### Domain boundaries

- `planning`: validated request and orchestration; no business thresholds.
- `geocoding`: provider interface and normalized candidates with region/locale metadata.
- `routing`: provider interface, HGV restrictions, route alternatives, geometry and segment metadata.
- `checkpoints`: distance-along-polyline sampling, cumulative progress, and ETA interpolation.
- `weather`: provider batching, cache, rate control, unit conversion, timestamp alignment, missing-data states.
- `risk`: centralized thresholds, load overrides, worst-condition aggregation, and no-travel hard constraint.
- `recommendations`: checkpoint-to-segment attribution and lexicographical ranking.
- `api`: DRF serializers/views, throttles, error translation, OpenAPI schema.

### Repository layout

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

## Integration

| Capability | Candidate and evidence | Decision and limitation |
| --- | --- | --- |
| Global truck routes | OpenRouteService Directions documents the `driving-hgv` profile, vehicle restrictions, and an `alternative_routes` option with `target_count` up to 3. | My first adapter. Request up to three alternatives, but render and rank only distinct routes actually returned. HGV profile coverage and OSM restriction completeness vary by region; routing is a planning aid, not regulatory clearance. Provider quotas apply. |
| Self-hosted routing fallback | Since OpenRouteService is open source and can be self-hosted with OSM data. | Keeping the provider interface stable. 
| Geocoding/autocomplete | ORS exposes geocoding endpoints; Photon/Pelias are possible replaceable adapters. | Its usage policy prohibits Nominatim. Added debouncing, request cancellation, and per-provider limits. |
| Weather | Open-Meteo Forecast API supports hourly `wind_speed_10m`, `rain`, `showers`, and `snowfall`; configurable units and multiple coordinates can be requested. | I Normalize wind to mph and precipitation rates to inches/hour, then option to switch |
| Map tiles | OpenStreetMap data rendered through Leaflet. I also Attributed OpenStreetMap and respect tile-service caching/traffic rules. | Leaflet is a renderer, not a tile service. |
| Persistence | PostgreSQL via Docker Compose. | Persist saved plans only |

Provider references:

- OpenRouteService API: https://openrouteservice.org/dev/#/api-docs
- OpenRouteService restrictions and profiles: https://giscience.github.io/openrouteservice/
- OpenRouteService source: https://github.com/GIScience/openrouteservice
- Open-Meteo API documentation: https://open-meteo.com/en/docs
- Open-Meteo terms and pricing: https://open-meteo.com/en/pricing
- Open-Meteo self-hosting: https://github.com/open-meteo/open-meteo
- Nominatim usage policy: https://operations.osmfoundation.org/policies/nominatim/
- OSM tile usage policy: https://operations.osmfoundation.org/policies/tiles/

## Business and data methodology

- Internal distance is meters, our normalized wind is mph and hourly precipitation is in inches, load is kilograms, and timestamps are UTC. API inputs and displays carry unique units and region-aware standards. I Converted the requested 10/25/50-mile interval into meters at the API boundary; I also preserved the original unit for display.
- Checkpoints are sampled by cumulative polyline distance, not straight-line distance. Include endpoints, deduplicate near-coincident endpoint samples, and cap checkpoint count via validation or controlled batching.
- When provider legs/steps have durations, I used the cumulative durations. om other cases I interpolate total route duration linearly by cumulative route-distance fraction and identify the interpolation method in response metadata.
- A checkpoint risk applies to the downstream half-open distance interval up to the next checkpoint; the final interval ends at destination. The destination checkpoint has no downstream miles, but a `NO_TRAVEL` destination checkpoint will still block that route. 
- Classified each available weather measurement with the stated inclusive/exclusive boundaries, applied load overrides, and use the worst resulting classification at each checkpoint. `NO_TRAVEL` is categorical and it never enters average-risk arithmetic.
- Ranked routes lexicographically by severe miles, high-risk miles, average ordinal risk, then duration. Average risk is the route-mile-weighted mean of known checkpoint risk levels (`LOW` = 0 through `SEVERE` = 3); unknown miles are reported separately and never counted as low. A route with no known forecast miles has no average. Missing data at any checkpoint, including the destination, excludes a route from recommendation. Exclude any route with a `NO_TRAVEL` checkpoint from recommendation. If all candidates are blocked, it states that no safe option was identified.
- Open-Meteo hourly rain/showers values are model forecast accumulations for hourly periods, not instantaneous roadside sensor readings. So I Labelled forecast time and source and avoid claiming sub-grid precision for any checkpoint heatmaps.
- Forecast offset is relative to requested departure. For route assessment, I used each checkpoint's calculated arrival time. For map timeline inspection, select an offset and recompute/display the provider values for each checkpoint at that forecast time when available.

## Design direction

A compact deep-navy rail anchors a white, left-aligned workspace; the route map is the largest continuous surface; route comparisons and checkpoint details sit in a restrained side column on wide screens and become selectable stacked panels on phones. A thin route-colored line and checkpoint strip are the signature visual motif, while risk uses consistent teal/amber/red plus explicit labels and shapes.

- Palette: dispatch navy `#142A3A`, slate `#526B7B`, white `#FFFFFF`, route teal `#167D78`, warning amber `#C98318`, danger red `#B43F3B`, neutral background `#F3F6F7`.
- Type: Poppins for product and control text, with tabular numerals for measurements; no display-face pairing or all-caps labels.
- Density: operationally scannable, stable dimensions for map and controls, 4-8 px radii, subtle borders, no decorative gradients or repeated nested cards.
- Responsive behavior: input flow remains a usable form; map and route details reorder into single-column sections at phone widths; controls meet touch-target sizing.