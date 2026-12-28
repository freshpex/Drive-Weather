import { useRef, useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import {
  CloudSun,
  Route,
  Map,
  ListChecks,
  CircleHelp,
  X,
  ShieldCheck,
} from "lucide-react";
import { FaTruckMoving } from "react-icons/fa6";
import { compare, health } from "./services/api";
import type { Selection, Trip } from "./types";
import TripForm from "./features/planner/TripForm";
import RouteMap from "./features/map/RouteMap";
import Comparison from "./features/results/Comparison";
import { zone } from "./display";
const blank = [{ text: "" }, { text: "" }];
export default function App() {
  const status = useQuery({ queryKey: ["health"], queryFn: health });
  const [metric, units] = useState(
    () => new Intl.Locale(navigator.language).maximize().region !== "US",
  );
  const [places, preview] = useState<Selection[]>(blank),
    [id, select] = useState(""),
    [hour, setHour] = useState(0);
  const help = useRef<HTMLDialogElement>(null);
  const query = useMutation({
    mutationFn: compare,
    onSuccess: () => {
      if (window.innerWidth <= 940)
        document.getElementById("map")?.scrollIntoView();
    },
  });
  const plan = query.data,
    scenario = plan?.scenarios[hour],
    selected =
      plan?.routes.find((r) => r.id === (id || scenario?.route_id)) ??
      plan?.routes[0];
  function submit(trip: Trip) {
    setHour(0);
    select("");
    query.mutate(trip);
  }
  function clear() {
    query.reset();
    setHour(0);
    select("");
  }
  const shared = {
    plan,
    selected,
    metric,
    hour,
    select,
    busy: query.isPending,
  };
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a href="#planner" className="logo" aria-label="Drive Weather">
          <CloudSun />
        </a>
        <nav>
          <a href="#planner" title="Plan trip">
            <Route />
          </a>
          <a href="#map" title="Route map">
            <Map />
          </a>
          <a href="#comparison" title="Route comparison">
            <ListChecks />
          </a>
        </nav>
        <button
          onClick={() => help.current?.showModal()}
          title="Safety and forecast information"
        >
          <CircleHelp />
        </button>
      </aside>
      <main id="planner">
        <div className="topbar">
          <strong>
            <CloudSun />
            Drive Weather
          </strong>
          <div className="flex items-center gap-6">
            <span className="api-state">
              <i
                className={
                  status.isPending
                    ? "waiting"
                    : status.data?.status === "ok"
                      ? "online"
                      : "offline"
                }
              />
              {status.isPending
                ? "Connecting"
                : status.data?.status === "ok"
                  ? "Connected"
                  : "Offline"}
            </span>
            <div className="switch">
              <button aria-pressed={!metric} onClick={() => units(false)}>
                US
              </button>
              <button aria-pressed={metric} onClick={() => units(true)}>
                Metric
              </button>
            </div>
            <button
              className="phone"
              title="Safety information"
              onClick={() => help.current?.showModal()}
            >
              <CircleHelp />
            </button>
          </div>
        </div>
        <div className="page-content">
          <div className="between title">
            <div>
              <h1>Route planner</h1>
              <p>Compare truck routes by travel time and forecast risk.</p>
            </div>
            <span>
              <FaTruckMoving /> Heavy vehicle routing
            </span>
          </div>
          <div className="planner-grid">
            <TripForm
              invalidate={clear}
              metric={metric}
              places={places}
              busy={query.isPending}
              preview={(p) => {
                clear();
                preview(p);
              }}
              reset={() => {
                clear();
                preview(blank);
              }}
              submit={submit}
            />
            <RouteMap {...shared} places={places} setHour={setHour} />
          </div>
          {query.error && (
            <p className="notice" role="alert">
              {query.error.message}
              <button onClick={() => submit(query.variables)}>Retry</button>
            </p>
          )}
          {plan && (
            <div className="summary">
              <b>
                {query.variables.origin.label} to{" "}
                {query.variables.destination.label}
              </b>
              <span>
                {selected?.id} selected · {zone}
              </span>
              {selected?.metrics[hour].incomplete && (
                <button onClick={() => submit(query.variables)}>
                  Retry forecast
                </button>
              )}
            </div>
          )}
          <Comparison {...shared} />
          <footer>
            Routing and search ©{" "}
            <a href="https://openrouteservice.org/">
              openrouteservice / HeiGIT
            </a>{" "}
            · ©{" "}
            <a href="https://www.openstreetmap.org/copyright">
              OpenStreetMap contributors
            </a>{" "}
            · Weather by <a href="https://open-meteo.com/">Open-Meteo</a>
          </footer>
        </div>
      </main>
      <dialog ref={help}>
        <header>
          <h2>
            <ShieldCheck />
            Trip safety
          </h2>
          <button title="Close" onClick={() => help.current?.close()}>
            <X />
          </button>
        </header>
        <p>
          Truck routes use mapped HGV restrictions. Cargo weight affects weather
          risk, not legal clearance. Confirm vehicle dimensions, gross weight,
          closures, driving breaks and local advisories before departure.
        </p>
        <p>
          Times use {zone}. Each forecast offset delays departure and every
          estimated arrival by the same amount. The shaded corridor follows the
          preceding checkpoint’s hourly forecast. It is not a local radar image.
        </p>
        <p>
          Routes with No Travel or missing forecasts cannot be recommended.
          Others are compared by severe distance, high-risk distance, average
          risk (0 to 3), then travel time.
        </p>
      </dialog>
    </div>
  );
}
