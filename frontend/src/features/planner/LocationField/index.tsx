import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { MapPin, CircleDot, X, Check, Search } from "lucide-react";
import { search } from "../../../services/api";
import type { Place, Selection } from "../../../types";
export default function LocationField({
  label,
  value,
  set,
}: {
  label: string;
  value: Selection;
  set: (v: Selection) => void;
}) {
  const [open, toggle] = useState(false),
    [term, debounce] = useState(""),
    [index, highlight] = useState(0);
  const q = value.text.trim(),
    id = label + "-options";
  useEffect(() => {
    const t = setTimeout(() => debounce(q), 400);
    return () => clearTimeout(t);
  }, [q]);
  const visible = open && !value.place && q.length >= 3;
  const result = useQuery({
    queryKey: ["place", term],
    queryFn: ({ signal }) => search(term, signal),
    enabled: visible && term === q,
    retry: false,
    staleTime: 900000,
  });
  const options = term === q ? (result.data ?? []) : [];
  function choose(place: Place) {
    set({ text: place.label, place });
    toggle(false);
  }
  return (
    <div className={"location " + label}>
      <label htmlFor={label}>{label}</label>
      <div className="fieldbox">
        {label === "Origin" ? <CircleDot /> : <MapPin />}
        <input
          role="combobox"
          autoComplete="off"
          aria-expanded={visible}
          aria-autocomplete="list"
          aria-controls={id}
          aria-activedescendant={
            visible && options[index] ? id + index : undefined
          }
          id={label}
          maxLength={150}
          value={value.text}
          title={value.text}
          placeholder="City, address or postal code"
          onFocus={() => toggle(true)}
          onBlur={() => toggle(false)}
          onChange={(e) => {
            set({ text: e.target.value });
            highlight(0);
            toggle(true);
          }}
          onKeyDown={(e) => {
            if (e.key === "Escape") toggle(false);
            if (["ArrowUp", "ArrowDown"].includes(e.key)) {
              e.preventDefault();
              toggle(true);
              highlight((i) =>
                Math.max(
                  0,
                  Math.min(
                    options.length - 1,
                    i + (e.key === "ArrowDown" ? 1 : -1),
                  ),
                ),
              );
            }
            if (e.key === "Enter" && visible) {
              e.preventDefault();
              if (options[index]) choose(options[index]);
            }
          }}
        />
        {value.place && <Check className="text-teal-700" />}
        {value.text ? (
          <button
            type="button"
            title={"Clear " + label}
            onClick={() => {
              set({ text: "" });
              highlight(0);
              document.getElementById(label)?.focus();
            }}
          >
            <X />
          </button>
        ) : (
          <Search />
        )}
      </div>
      {visible && (
        <div
          className="choices"
          id={id}
          role="listbox"
          aria-label={label + " results"}
          onPointerDown={(e) => e.preventDefault()}
        >
          {term !== q || result.isPending ? (
            <div className="skeleton h-14" />
          ) : result.isError ? (
            <button type="button" onClick={() => result.refetch()}>
              Search failed. Retry
            </button>
          ) : options.length ? (
            options.map((p, i) => (
              <button
                type="button"
                role="option"
                id={id + i}
                key={i}
                aria-selected={index === i}
                onClick={() => choose(p)}
              >
                <MapPin />
                {p.label}
              </button>
            ))
          ) : (
            <p>No matches. Add the region or country.</p>
          )}
        </div>
      )}
    </div>
  );
}
