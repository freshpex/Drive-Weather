# Drive Weather

Compare truck routes against the forecast for the time each checkpoint is reached. 

## Setup

Use Docker Desktop with Linux containers and Compose v2. In PowerShell at the repository root:

~~~powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Set ORS_API_KEY in .env to your HeiGIT key with Photon and routing access.
docker compose config --quiet
docker compose up --build -d --wait
docker compose exec -T backend python manage.py migrate --noinput
docker compose ps
Invoke-RestMethod http://localhost:8000/api/health/
~~~

Open [the planner](http://localhost:5173) and [API documentation](http://localhost:8000/api/docs/). Stop with `docker compose down`. The named PostgreSQL volume persists. Hosts with the standalone Compose executable may use docker-compose instead of docker compose. Rerun up after changing environment variables. Development source mounts and Vite polling support Windows edits.

### Walkthrough

1. Choose Heidelberg and Mannheim in Germany from the suggestions. Use an upcoming departure in the timezone, 30,000 lb and 10 mi. The browser locale sets the initial unit system; change US or Metric without changing physical spacing or the submitted load.
2. Compare routes. Select a route on the map or in the comparison. A recommendation is conditional on complete forecasts and absence of No Travel. Route count and weather vary.
3. Inspect a marker and the checkpoint table. Move the forecast offset to +48 hr to delay the entire trip, or return to 0 for the original schedule. Times shown are local to the device, not the truck's current location.

## Architecture and API

React, TypeScript, Vite, Tailwind, TanStack Query and React Leaflet run in the browser. The same-origin /api proxy reaches Django REST Framework. PostgreSQL stores Django operational data. Trips are calculated on demand and not saved as user history. The [architecture](docs/ARCHITECTURE.md) records decisions and risks

- GET /api/places/?q=Heidelberg accepts 3 to 150 characters and returns international Photon candidates with label, latitude, longitude and country_code. Browser queries debounce and cancel. Django caches results for an hour.
- POST /api/routes/plan/ takes JSON. Use the selected candidates, a timestamp with UTC offset, nonnegative load up to 200,000 in the specified unit and an interval of 10, 25 or 50. The UI always sends mile intervals, even when displaying their metric equivalents. Direct API callers may also request km intervals.

~~~json
{
  "origin":{"label":"Heidelberg","latitude":49.409358,"longitude":8.694724},
  "destination":{"label":"Mannheim","latitude":49.489291,"longitude":8.46731},
  "departure_at":"2026-12-29T10:00:00+01:00",
  "load_weight":"30000.00","load_unit":"lb","distance_unit":"mi","checkpoint_interval":10
}
~~~

A 200 response contains routes with [latitude, longitude] geometry, timing, checkpoints, metrics and 49 ordered scenarios. Each checkpoint has distance_m, eta, position, vertex and a forecast array indexed by departure offset. Values are at (UTC), wind (mph), rain and snow (in/h) and risk (0 to 4 or null). Timing is road_steps or distance_interpolation. Each scenario includes order, route_id (nullable) and explanation. See /api/schema/ for OpenAPI. Invalid requests return 400, no route 422, throttling 429 and provider failures 502 or 503. A weather outage preserves route geometry but removes eligibility where coverage is incomplete.

## Weather and safety

This excludes driver breaks, future traffic and weather delays. Use the UTC hour ending at or immediately after each ETA for hourly precipitation and the corresponding model wind. Convert km/h by dividing by 1.609344, rain plus showers in mm by 25.4 and snow in cm by 2.54. Offset changes reuse data already fetched in batches of up to 40 locations. Routing and weather caches last 15 minutes. The shaded band follows actual road vertices between checkpoints. Its width is visual, not a forecast radius. Unknown data is gray, not low risk.

|Measurement|Low|Moderate|High|Severe|No Travel|
|---|---|---|---|---|---|
|Wind mph|<25|25 to <35|35 to <45|45 to <55|>=55|
|Rain in/h|<0.10|0.10 to <0.25|0.25 to <0.50|0.50 to 1.00 inclusive|>1.00|
|Snow in/h|<0.5|0.5 to <1|1 to <2|2 to 3 inclusive|>3|

Wind from 35 to below 45 mph becomes Severe above 40,000 lb. Wind from 45 to below 55 mph becomes No Travel above 30,000 lb. Use the highest classification; a known No Travel hazard overrides missing measurements. Incomplete or blocked routes, including a blocked destination, cannot be recommended. Each checkpoint governs the next interval. Affected means Moderate or worse. Rank eligible routes by severe miles, then high miles, then distance-weighted mean of levels 0 to 3, then travel time. Unknown and blocked distances never enter that mean.

## Configuration and limits

- Kept ORS_API_KEY in the backend environment. ORS_BASE and PHOTON_URL select trusted HeiGIT endpoints receiving the key. No public Nominatim autocomplete. [Openrouteservice](https://openrouteservice.org/restrictions/) driving-hgv supports up to three alternatives within the hosted 100 km limit. Longer trips request one HGV route, subject to the 6,000 km distance limit and road connectivity. Cargo weight is not gross vehicle weight. No axle, hazardous cargo or dimensional clearances are asserted. The provider can return fewer routes.
- [Open-Meteo](https://open-meteo.com/en/pricing) is an hosted free service, which is for noncommercial traffic only. So you will need to Set COMMERCIAL_USE=true and OPEN_METEO_API_BASE_URL to a licensed compatible or self-hosted deployment before commercial someone can turn commercial use on, because this default hosted endpoint is rejected in commercial mode. Observe current provider quotas, including location-weighted requests. Forecast requests stop at the 16-day window or earlier when data runs out.
- Map data and community tiles: [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). I respect [tile policy](https://operations.osmfoundation.org/policies/tiles/); didn't bulk download. 
- DB_NAME, DB_USER and DB_PASSWORD configure PostgreSQL. Compose sets DB_HOST=db and DB_PORT=5432. DJANGO_SECRET_KEY, DJANGO_DEBUG, DJANGO_ALLOWED_HOSTS, CORS_ALLOWED_ORIGINS and API_ANON_RATE configure Django. VITE_API_BASE_URL defaults to /api. Never expose keys in VITE variables.

## Verification

Using Node 22.14 but compatible newer Node versions works fine for the frontend. Live browser tests require the running stack, service key, connectivity and three available Heidelberg to Mannheim alternatives. They consume requests. Only tests intercept error and blocked-route scenarios.

~~~powershell
docker compose exec -T backend python manage.py test --noinput
docker compose exec -T backend python manage.py spectacular --validate --fail-on-warn --file /tmp/schema.yml
Push-Location frontend
npm ci
npx playwright install chromium --only-shell
npm run lint
npx prettier --check src tests playwright.config.ts
npm run build
npm test
Pop-Location
~~~

For Python lint install Ruff in the backend virtual environment and run ruff check apps config and ruff format --check apps config from backend.

## Deployment


