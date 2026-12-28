import { CloudRain, Snowflake, Wind } from "lucide-react";
import { colors, num, risks } from "../../../display";
import type { Weather } from "../../../types";
export function Badge({ risk }: { risk?: number | null }) {
  const n = risk ?? 5;
  return (
    <span className="badge">
      <i style={{ background: colors[n] }} />
      {risks[n]}
    </span>
  );
}
export default function Measurements({
  weather: w,
  metric,
}: {
  weather: Weather | null;
  metric: boolean;
}) {
  const show = (n: number | null | undefined, factor: number, u: string) =>
    n == null
      ? "Unavailable"
      : num(n * (metric ? factor : 1), factor === 1.609344 ? 1 : 3) + " " + u;
  return (
    <div className="measurements">
      <span title="Wind speed">
        <Wind />
        {show(w?.wind, 1.609344, metric ? "km/h" : "mph")}
      </span>
      <span title="Rainfall">
        <CloudRain />
        {show(w?.rain, 25.4, metric ? "mm/h" : "in/h")}
      </span>
      <span title="Snowfall">
        <Snowflake />
        {show(w?.snow, 2.54, metric ? "cm/h" : "in/h")}
      </span>
    </div>
  );
}
