import { useEffect, useMemo, useState } from "react";
import {
  MapContainer,
  TileLayer,
  ZoomControl,
  Polyline,
  CircleMarker,
  useMap,
} from "react-leaflet";
import { Layers, LocateFixed, Map as MapIcon, CloudRain } from "lucide-react";
import { risks, routes } from "../../../display";
import type { Plan, RouteData, Selection, Point } from "../../../types";
import { Badge } from "../../results/Weather";
import Corridor from "../Corridor";
import Timeline from "../Timeline";
function Viewport({ bounds, reset }: { bounds: Point[]; reset: number }) {
  const map = useMap();
  useEffect(() => {
    function fit() {
      map.invalidateSize();
      if (bounds.length)
        map.fitBounds(bounds, {
          padding: [38, 44],
          maxZoom: 13,
          animate: false,
        });
      else map.setView([40, -96], 4, { animate: false });
    }
    fit();
    const obs = new ResizeObserver(fit);
    obs.observe(map.getContainer());
    return () => obs.disconnect();
  }, [map, bounds, reset]);
  return null;
}
type Props = {
  plan?: Plan;
  selected?: RouteData;
  places: Selection[];
  hour: number;
  setHour: (n: number) => void;
  metric: boolean;
  select: (s: string) => void;
  busy: boolean;
};
export default function RouteMap({
  plan,
  selected,
  places,
  hour,
  setHour,
  metric,
  select,
  busy,
}: Props) {
  const [heat, show] = useState(true),
    [reset, fit] = useState(0),
    [tiles, setTiles] = useState(0),
    [failed, error] = useState(false);
  const bounds = useMemo<Point[]>(
    () =>
      plan
        ? plan.routes.flatMap((r) => r.geometry)
        : places.flatMap(({ place: p }) =>
            p ? [[p.latitude, p.longitude] as Point] : [],
          ),
    [plan, places],
  );
  const ordered = useMemo(
    () =>
      plan?.routes
        .slice()
        .sort((a, b) => Number(a === selected) - Number(b === selected)),
    [plan, selected],
  );
  return (
    <section className="map-panel" id="map">
      <header>
        <h2>
          <MapIcon />
          Route map
        </h2>
        <div className="switch">
          <button
            title="Show route lines"
            aria-pressed={!heat}
            onClick={() => show(false)}
          >
            <Layers />
            Routes
          </button>
          <button
            title="Show weather risk along the selected route"
            aria-pressed={heat}
            onClick={() => show(true)}
          >
            <CloudRain />
            Weather
          </button>
        </div>
      </header>
      <div className="map-view">
        <MapContainer
          center={[40, -96]}
          zoom={4}
          minZoom={2}
          zoomControl={false}
          className="route-map"
          scrollWheelZoom
        >
          <TileLayer
            key={tiles}
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            eventHandlers={{
              tileerror: () => error(true),
              tileload: () => error(false),
            }}
          />
          <Viewport bounds={bounds} reset={reset} />
          <ZoomControl position="bottomright" />
          {!plan &&
            bounds.map((p, i) => (
              <CircleMarker
                key={i}
                center={p}
                radius={9}
                pathOptions={{
                  color: "#fff",
                  fillColor: "#007f74",
                  fillOpacity: 1,
                }}
              />
            ))}
          {ordered?.map((r) => (
            <Polyline
              key={r.id + String(r === selected)}
              positions={r.geometry}
              pathOptions={{
                color: routes[plan!.routes.indexOf(r)],
                weight: r === selected ? 6 : 5,
                opacity: 1,
                dashArray: r === selected ? undefined : "10 6",
              }}
              eventHandlers={{ click: () => select(r.id) }}
            />
          ))}
          {selected && (
            <Corridor
              key={selected.id}
              route={selected}
              hour={hour}
              metric={metric}
              heat={heat}
            />
          )}
        </MapContainer>
        <button
          title="Fit map to trip"
          className="fit"
          onClick={() => fit((n) => n + 1)}
        >
          <LocateFixed />
        </button>
        {failed && (
          <button
            className="tile-error"
            onClick={() => {
              error(false);
              setTiles((n) => n + 1);
            }}
          >
            Map tiles unavailable. Retry
          </button>
        )}
        {plan && (
          <div className="map-tabs">
            {plan.routes.map((r, i) => (
              <button
                key={r.id}
                style={{ borderColor: routes[i] }}
                aria-pressed={r === selected}
                onClick={() => select(r.id)}
              >
                {r.id}
                {plan.scenarios[hour].route_id === r.id ? " · Best" : ""}
              </button>
            ))}
          </div>
        )}
        {busy && <div className="map-loading skeleton" />}
      </div>
      <div className="legend">
        {risks.map((risk, i) => (
          <Badge key={risk} risk={i} />
        ))}
      </div>
      {busy ? (
        <div className="skeleton timeline" />
      ) : (
        <Timeline start={plan?.departure_at} hour={hour} set={setHour} />
      )}
    </section>
  );
}
