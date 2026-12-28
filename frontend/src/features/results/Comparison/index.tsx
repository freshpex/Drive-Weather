import { ListChecks, Route, ShieldCheck } from "lucide-react";
import { distance, miles, routes, timestamp, num } from "../../../display";
import type { Plan, RouteData } from "../../../types";
import RouteCard from "../RouteCard";
import Measurements, { Badge } from "../Weather";
type Props = {
  plan?: Plan;
  selected?: RouteData;
  hour: number;
  metric: boolean;
  select: (id: string) => void;
  busy: boolean;
};
export default function Comparison({
  plan,
  selected,
  hour,
  metric,
  select,
  busy,
}: Props) {
  const scenario = plan?.scenarios[hour],
    best = plan?.routes.find((r) => r.id === scenario?.route_id)?.metrics[hour];
  return (
    <section id="comparison" className="comparison">
      <header>
        <h2>
          <ListChecks />
          Route comparison
        </h2>
        <span>
          {plan?.routes.length ?? 0}{" "}
          {plan?.routes.length === 1 ? "route" : "routes"}
        </span>
      </header>
      {busy ? (
        <div className="cards">
          {[0, 1, 2].map((i) => (
            <div className="skeleton h-52" key={i} />
          ))}
        </div>
      ) : !plan || !selected || !scenario ? (
        <div className="empty">
          <Route />
          <div>
            <h3>No routes planned</h3>
            <p>
              Select your stops and compare routes to see travel times and
              weather risks.
            </p>
          </div>
        </div>
      ) : (
        <>
          {plan.routes.length < 3 && (
            <p className="subtle">
              Only {plan.routes.length} distinct truck{" "}
              {plan.routes.length === 1 ? "route was" : "routes were"} returned.
              Hosted alternatives are limited to 100 km (62 mi).
            </p>
          )}
          {best ? (
            <p className="reason">
              <ShieldCheck />
              {scenario.route_id} ranks first:{" "}
              {miles(best.severe_miles, metric)} severe,{" "}
              {miles(best.high_miles, metric)} high risk,{" "}
              {num(best.average_risk!, 2)} average risk and{" "}
              {num(best.travel_time_seconds / 60, 0)} min of travel.
            </p>
          ) : (
            <p className="notice" role="alert">
              {scenario.explanation}
            </p>
          )}
          <div className="cards">
            {scenario.order.map((id) => {
              const r = plan.routes.find((t) => t.id === id)!;
              return (
                <RouteCard
                  key={id}
                  r={r}
                  color={routes[plan.routes.indexOf(r)]}
                  metric={metric}
                  hour={hour}
                  active={r === selected}
                  recommended={id === scenario.route_id}
                  select={() => select(id)}
                />
              );
            })}
          </div>
          <h3 className="table-heading">{selected.id} · Weather checkpoints</h3>
          {selected.metrics[hour].blocked && (
            <p className="notice">
              No Travel.{" "}
              {selected.metrics[hour].no_travel_segments
                .map(
                  (s) =>
                    distance(s.start_distance_m, metric) +
                    " to " +
                    distance(s.end_distance_m, metric),
                )
                .join(", ")}{" "}
              {selected.checkpoints.at(-1)?.forecast[hour]?.risk === 4 &&
                "Destination also restricted."}
            </p>
          )}
          <div className="checklist">
            <table>
              <thead>
                <tr>
                  <th>Distance</th>
                  <th>Estimated arrival</th>
                  <th>Forecast hour</th>
                  <th>Wind / Rain / Snow</th>
                  <th>Risk</th>
                </tr>
              </thead>
              <tbody>
                {selected.checkpoints.map((p, i) => {
                  const w = p.forecast[hour];
                  return (
                    <tr key={i}>
                      <td data-label="Distance">
                        {distance(p.distance_m, metric)}
                      </td>
                      <td data-label="Estimated arrival">
                        {timestamp(p.eta, hour)}
                      </td>
                      <td data-label="Forecast hour">
                        {w ? timestamp(w.at) : "Unavailable"}
                      </td>
                      <td>
                        <Measurements weather={w} metric={metric} />
                      </td>
                      <td data-label="Risk">
                        <Badge risk={w?.risk} />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}
