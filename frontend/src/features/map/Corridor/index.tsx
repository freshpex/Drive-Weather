import { memo, useMemo } from "react";
import { CircleMarker, Polyline, Popup } from "react-leaflet";
import { colors, distance, timestamp } from "../../../display";
import type { RouteData } from "../../../types";
import Measurements, { Badge } from "../../results/Weather";
export default memo(function Corridor({
  route,
  hour,
  metric,
  heat,
}: {
  route: RouteData;
  hour: number;
  metric: boolean;
  heat: boolean;
}) {
  const points = route.checkpoints;
  const segments = useMemo(
    () =>
      points
        .slice(0, -1)
        .map((p, i) => [
          p.position,
          ...route.geometry.slice(p.vertex, points[i + 1].vertex),
          points[i + 1].position,
        ]),
    [points, route.geometry],
  );
  return (
    <>
      {heat &&
        segments.map((segment, i) => {
          const risk = points[i].forecast[hour]?.risk ?? 5;
          return (
            <Polyline
              key={i}
              positions={segment}
              interactive={false}
              pathOptions={{
                color: colors[risk],
                className: "heat-segment",
                weight: 21,
                opacity: 0.45,
                dashArray: risk === 5 ? "4 9" : undefined,
              }}
            />
          );
        })}
      {points.map((p, i) => {
        const w = p.forecast[hour],
          risk = w?.risk ?? 5;
        return (
          <CircleMarker
            key={i}
            center={p.position}
            radius={i === 0 || i === points.length - 1 ? 9 : 7}
            pathOptions={{
              className: "checkpoint",
              color: "#fff",
              weight: 2.5,
              fillColor: colors[risk],
              fillOpacity: 1,
            }}
          >
            <Popup minWidth={210}>
              <h3>
                {i === 0
                  ? "Origin"
                  : i === points.length - 1
                    ? "Destination"
                    : "Checkpoint " + i}{" "}
                · {distance(p.distance_m, metric)}
              </h3>
              <Badge risk={risk} />
              <p>
                Estimated arrival: {timestamp(p.eta, hour)}
                <br />
                Forecast: {w ? timestamp(w.at) : "Unavailable"}
              </p>
              <Measurements weather={w} metric={metric} />
            </Popup>
          </CircleMarker>
        );
      })}
    </>
  );
});
