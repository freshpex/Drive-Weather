import { CheckCircle2, ShieldAlert } from "lucide-react";
import { distance, miles, duration, num, timestamp } from "../../../display";
import type { RouteData } from "../../../types";
type Props = {
  r: RouteData;
  metric: boolean;
  hour: number;
  active: boolean;
  recommended: boolean;
  color: string;
  select: () => void;
};
export default function RouteCard({
  r,
  metric,
  hour,
  active,
  recommended,
  color,
  select,
}: Props) {
  const m = r.metrics[hour];
  return (
    <button className="route-card" aria-pressed={active} onClick={select}>
      <span className="between">
        <strong>
          <i style={{ background: color }} />
          {r.id}
        </strong>
        {recommended ? (
          <b className="safe">
            <CheckCircle2 />
            Recommended
          </b>
        ) : m.blocked ? (
          <b className="danger">
            <ShieldAlert />
            No Travel
          </b>
        ) : m.incomplete ? (
          <b>Forecast incomplete</b>
        ) : null}
      </span>
      {r.via && <span>Via {r.via}</span>}
      <strong>
        {duration(m.travel_time_seconds)} ·{" "}
        {distance(m.total_distance_m, metric)}
      </strong>
      <span>
        Estimated arrival: {timestamp(r.checkpoints.at(-1)!.eta, hour)}
      </span>
      <span className="stats">
        {Object.entries({
          Severe: m.severe_miles,
          High: m.high_miles,
          Moderate: m.moderate_miles,
          Low: m.low_miles,
          "No Travel": m.no_travel_miles,
          Unknown: m.unknown_miles,
        }).map(([k, v]) => (
          <span key={k}>
            {k}
            <b>{miles(v, metric)}</b>
          </span>
        ))}
      </span>
      <span>
        Average risk:{" "}
        {m.average_risk === null
          ? "Unavailable"
          : num(m.average_risk, 2) + " / 3"}{" "}
        · {m.affected_checkpoints} of {r.checkpoints.length} affected
      </span>
    </button>
  );
}
