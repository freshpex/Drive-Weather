export const risks = [
  "Low",
  "Moderate",
  "High",
  "Severe",
  "No Travel",
  "Unavailable",
];
export const colors = [
  "#008572",
  "#cd8a08",
  "#de590d",
  "#c52c3b",
  "#710e37",
  "#687785",
];
export const routes = ["#1761c6", "#7240b9", "#196674"];
export const num = (v: number, digits = 1) =>
  v.toLocaleString("en-US", { maximumFractionDigits: digits });
export const miles = (mi: number, metric: boolean) =>
  num(mi * (metric ? 1.609344 : 1)) + (metric ? " km" : " mi");
export const distance = (m: number, metric: boolean) =>
  miles(m / 1609.344, metric);
export const timestamp = (at: string, offset = 0) =>
  new Date(Date.parse(at) + offset * 3600000).toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
export const duration = (seconds: number) => {
  const m = Math.max(1, Math.round(seconds / 60));
  return (m >= 60 ? Math.floor(m / 60) + " hr " : "") + (m % 60) + " min";
};
export function localString(date: Date) {
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
}
export function group(value: string) {
  const [integer, frac] = value.split(".");
  return (
    (integer.replace(/^0+(?=\d)/, "") || "0").replace(
      /\B(?=(\d{3})+(?!\d))/g,
      ",",
    ) + (frac === undefined ? "" : "." + frac)
  );
}
export const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
