import { Weight } from "lucide-react";
import { group } from "../../../display";
export default function LoadField({
  value,
  set,
  unit,
}: {
  value: string;
  set: (s: string) => void;
  unit: string;
}) {
  return (
    <div>
      <label htmlFor="load">Load weight ({unit})</label>
      <div className="fieldbox">
        <Weight />
        <input
          id="load"
          inputMode="decimal"
          autoComplete="off"
          value={value}
          placeholder="0"
          onKeyDown={(e) => {
            const el = e.currentTarget,
              pos = el.selectionStart ?? 0;
            if (el.selectionEnd !== pos) return;
            if (e.key === "Backspace" && value[pos - 1] === ",")
              el.setSelectionRange(pos - 1, pos - 1);
            if (e.key === "Delete" && value[pos] === ",")
              el.setSelectionRange(pos + 1, pos + 1);
          }}
          onChange={(e) => {
            const el = e.currentTarget,
              raw = el.value,
              cursor = el.selectionStart ?? raw.length;
            const bare = raw.replaceAll(",", "");
            if (
              !/^\d{0,6}(\.\d{0,2})?$/.test(bare) ||
              (raw.includes(",") &&
                e.nativeEvent instanceof InputEvent &&
                (e.nativeEvent.inputType === "insertFromPaste" ||
                  (e.nativeEvent.data?.length ?? 0) > 1) &&
                !/^\d{1,3}(,\d{3})+(\.\d{1,2})?$/.test(raw))
            ) {
              set(raw);
              return;
            }
            const text = bare ? group(bare) : "";
            let count = raw.slice(0, cursor).replaceAll(",", "").length,
              pos = 0;
            while (count > 0 && pos < text.length)
              if (text[pos++] !== ",") count--;
            set(text);
            requestAnimationFrame(() => {
              if (el.value === text) el.setSelectionRange(pos, pos);
            });
          }}
        />
        <span>{unit}</span>
      </div>
    </div>
  );
}
