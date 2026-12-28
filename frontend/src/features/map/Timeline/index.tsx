import { CloudSun, ChevronLeft, ChevronRight } from "lucide-react";
import { timestamp } from "../../../display";
export default function Timeline({
  start,
  hour,
  set,
}: {
  start?: string;
  hour: number;
  set: (v: number) => void;
}) {
  return (
    <div className="timeline">
      <div className="between">
        <h3>
          <CloudSun />
          Forecast offset
        </h3>
        <output>
          {start
            ? timestamp(start, hour) + " (+" + hour + " hr)"
            : "No departure selected"}
        </output>
      </div>
      <div className="slider">
        <button
          type="button"
          disabled={!hour}
          title="Previous hour"
          onClick={() => set(hour - 1)}
        >
          <ChevronLeft />
        </button>
        <div>
          <input
            type="range"
            min={0}
            max={48}
            step={1}
            value={hour}
            aria-label="Forecast offset"
            aria-valuetext={hour + " hours"}
            disabled={!start}
            onChange={(e) => set(Number(e.target.value))}
          />
          <div className="between">
            {[0, 12, 24, 36, 48].map((t) => (
              <span key={t}>{t ? "+" + t : "0"} hr</span>
            ))}
          </div>
        </div>
        <button
          type="button"
          title="Next hour"
          disabled={!start || hour === 48}
          onClick={() => set(hour + 1)}
        >
          <ChevronRight />
        </button>
      </div>
    </div>
  );
}
