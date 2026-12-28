import { useState } from "react";
import {
  ArrowUpDown,
  Route,
  Truck,
  Navigation,
  Clock3,
  RotateCcw,
} from "lucide-react";
import LocationField from "../LocationField";
import LoadField from "../LoadField";
import { localString, num, zone } from "../../../display";
import type { Selection, Trip } from "../../../types";
const initial = () =>
  localString(new Date(Math.ceil((Date.now() + 1800000) / 1800000) * 1800000));
type Props = {
  metric: boolean;
  busy: boolean;
  submit: (trip: Trip) => void;
  reset: () => void;
  invalidate: () => void;
  preview: (v: Selection[]) => void;
  places: Selection[];
};
export default function TripForm({
  metric,
  busy,
  submit,
  reset,
  invalidate,
  preview,
  places,
}: Props) {
  const [a, b] = places;
  const [start, change] = useState(initial),
    [interval, choose] = useState(10),
    [error, warn] = useState("");
  const [load, edit] = useState({ value: "30,000", metric: false });
  const [date, time] = start.split("T"),
    unit = metric ? "kg" : "lb";
  const raw = load.value.replaceAll(",", ""),
    weight = Number(raw);
  const valid =
    /^\d{1,3}(,\d{3})*(\.\d{0,2})?$/.test(load.value) && weight <= 200000;
  const value =
    valid && metric !== load.metric
      ? num(weight * (metric ? 0.45359237 : 1 / 0.45359237), 2)
      : load.value;
  function send(e: React.FormEvent) {
    e.preventDefault();
    const departure = new Date(start);
    if (!a.place || !b.place)
      return warn("Select an origin and destination from the search results.");
    if (
      a.place.latitude === b.place.latitude &&
      a.place.longitude === b.place.longitude
    )
      return warn("Select two different locations.");
    if (
      !date ||
      !time ||
      !Number.isFinite(+departure) ||
      localString(departure) !== start ||
      +departure < Date.now() - 60000
    )
      return warn("Choose a valid upcoming departure in " + zone + ".");
    if (!valid)
      return warn(
        "Enter a load from 0 to 200,000 with up to two decimal places.",
      );
    warn("");
    submit({
      origin: a.place,
      destination: b.place,
      departure_at: departure.toISOString(),
      load_unit: load.metric ? "kg" : "lb",
      load_weight: raw.replace(/\.$/, ""),
      checkpoint_interval: interval,
      distance_unit: "mi",
    });
  }
  return (
    <form
      className="trip-panel"
      noValidate
      onSubmit={send}
      onChange={() => {
        invalidate();
        warn("");
      }}
    >
      <header>
        <h2>
          <Navigation />
          Trip details
        </h2>
        <button
          type="button"
          title="Reset trip"
          onClick={() => {
            change(initial());
            choose(10);
            edit({ metric: false, value: "30,000" });
            warn("");
            reset();
          }}
          disabled={busy}
        >
          <RotateCcw />
        </button>
      </header>
      <fieldset disabled={busy}>
        <div className="stops">
          <LocationField
            label="Origin"
            value={a}
            set={(v) => preview([v, b])}
          />
          <button
            type="button"
            className="swap"
            title="Swap origin and destination"
            onClick={() => preview([b, a])}
          >
            <ArrowUpDown />
          </button>
          <LocationField
            label="Destination"
            value={b}
            set={(v) => preview([a, v])}
          />
        </div>
        <div className="dategrid">
          <label>
            Departure date
            <input
              type="date"
              value={date}
              min={localString(new Date()).slice(0, 10)}
              onChange={(e) => change(e.target.value + "T" + time)}
            />
          </label>
          <label>
            Departure time
            <input
              type="time"
              value={time}
              onChange={(e) => change(date + "T" + e.target.value)}
            />
          </label>
        </div>
        <small>
          <Clock3 />
          {zone.replaceAll("_", " ")}
        </small>
        <LoadField
          unit={unit}
          value={value}
          set={(v) => edit({ metric, value: v })}
        />
        <div>
          <span className="label">Checkpoint interval</span>
          <div
            className="switch intervals"
            role="group"
            aria-label="Checkpoint interval"
          >
            {[10, 25, 50].map((i) => (
              <button
                type="button"
                key={i}
                onClick={() => {
                  invalidate();
                  choose(i);
                }}
                aria-pressed={i === interval}
              >
                {metric ? num(i * 1.609344) + " km" : i + " mi"}
              </button>
            ))}
          </div>
        </div>
        {error && (
          <p role="alert" className="notice">
            {error}
          </p>
        )}
        <button className="primary" type="submit">
          <Route />
          {busy ? "Comparing routes..." : "Compare routes"}
        </button>
        <small className="justify-center">
          <Truck />
          Heavy goods vehicle (HGV)
        </small>
      </fieldset>
    </form>
  );
}
