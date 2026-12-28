export type Point = [number, number];
export type Place = {
  label: string;
  latitude: number;
  longitude: number;
  country_code?: string;
};
export type Trip = {
  origin: Place;
  destination: Place;
  load_weight: string;
  load_unit: "lb" | "kg";
  departure_at: string;
  checkpoint_interval: number;
  distance_unit: "mi";
};
export type Weather = {
  at: string;
  wind: number | null;
  rain: number | null;
  snow: number | null;
  risk: number | null;
};
export type Checkpoint = {
  distance_m: number;
  position: Point;
  vertex: number;
  eta: string;
  forecast: (Weather | null)[];
};
export type Metrics = {
  total_distance_m: number;
  travel_time_seconds: number;
  average_risk: number | null;
  affected_checkpoints: number;
  severe_miles: number;
  high_miles: number;
  moderate_miles: number;
  low_miles: number;
  no_travel_miles: number;
  unknown_miles: number;
  blocked: boolean;
  incomplete: boolean;
  no_travel_segments: { start_distance_m: number; end_distance_m: number }[];
};
export type RouteData = {
  id: string;
  via: string;
  geometry: Point[];
  checkpoints: Checkpoint[];
  metrics: Metrics[];
};
export type Plan = {
  departure_at: string;
  routes: RouteData[];
  scenarios: {
    route_id: string | null;
    order: string[];
    explanation: string;
  }[];
};
export type Selection = { text: string; place?: Place };
