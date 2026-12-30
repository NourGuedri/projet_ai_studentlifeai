"use client";
import { cx } from "@/components/ui";

const COLORS = { cours: "bg-blue-50 border-blue-500", examen: "bg-red-50 border-red-500", reunion: "bg-slate-200", projet: "bg-violet-50 border-violet-500", sport: "bg-green-50 border-green-500", personnel: "bg-yellow-50 border-yellow-500", session: "bg-orange-50 border-orange-500" };
const HOUR = 44;
const KIND = { cours: "Cours universitaire", session: "Session planifiée", proposal: "Proposée par l’IA", event: "Événement ponctuel" };
const mins = (t) => Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5));
const clock = (m) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
const color = (x) => x.kind === "proposal" ? "border-2 border-dashed border-orange-400 bg-orange-50" : cx("border-l-4", COLORS[x.category || x.kind] || COLORS.personnel);
const label = (day) => new Date(`${day}T12:00`).toLocaleDateString("fr-FR", { weekday: "short", day: "numeric" });

export default function Calendar({ view, month, days, items, onSelect, onDay, onMove }) {
  if (view === "month") {
    return (
      <div className="grid grid-cols-7 gap-px rounded-xl border border-brand-100 bg-brand-100">
        {days.map((day) => {
          const rows = items.filter((x) => x.date === day);
          return (
            <button key={day} onClick={() => onDay(day)} className={cx("min-h-24 min-w-0 p-1 text-left text-xs", Number(day.slice(5, 7)) === month ? "bg-white" : "bg-slate-50 text-slate-400")}>
              <b>{Number(day.slice(8))}</b>
              {rows.slice(0, 3).map((x) => <span key={`${x.kind}${x.id}`} className={cx("mt-1 block truncate rounded px-1", color(x))}>{x.title}</span>)}
              {rows.length > 3 && <span>+{rows.length - 3}</span>}
            </button>
          );
        })}
      </div>
    );
  }
  const first = Math.min(8, ...items.map((x) => Math.floor(mins(x.start) / 60)));
  const last = Math.max(19, ...items.map((x) => Math.ceil(mins(x.end) / 60)));
  const hours = Array.from({ length: last - first }, (_, n) => first + n);
  const drop = (e, day) => {
    e.preventDefault();
    const { item, offset } = JSON.parse(e.dataTransfer.getData("text"));
    const start = Math.round((first * 60 + ((e.clientY - e.currentTarget.getBoundingClientRect().top - offset) * 60) / HOUR) / 15) * 15;
    const end = start + mins(item.end) - mins(item.start);
    if (start >= 0 && end < 1440) onMove(item, day, clock(start), clock(end));
  };
  return (
    <div className="overflow-x-auto rounded-xl border border-brand-100 bg-white">
      <div className={cx("flex", view === "week" && "min-w-[720px]")}>
        <div className="w-12 shrink-0 pt-8 text-xs text-slate-500">
          {hours.map((h) => <div key={h} style={{ height: HOUR }} className="px-1">{h} h</div>)}
        </div>
        {days.map((day) => {
          const ends = [];
          const rows = items.filter((x) => x.date === day).map((x) => {
            let lane = ends.findIndex((end) => end <= mins(x.start));
            if (lane < 0) lane = ends.length;
            ends[lane] = mins(x.end);
            return { ...x, lane };
          });
          return (
            <div key={day} className="min-w-0 flex-1 border-l border-brand-100">
              <button onClick={() => onDay(day)} className="h-8 w-full text-sm font-semibold">{label(day)}</button>
              <div className="relative" style={{ height: hours.length * HOUR }} onDragOver={(e) => e.preventDefault()} onDrop={(e) => drop(e, day)}>
                {hours.map((h) => <div key={h} style={{ height: HOUR }} className="border-t border-brand-50" />)}
                {rows.map((x) => (
                  <button key={`${x.kind}${x.id}`} onClick={() => onSelect(x)} draggable={x.kind === "event" || x.kind === "session"}
                    onDragStart={(e) => e.dataTransfer.setData("text", JSON.stringify({ item: x, offset: e.clientY - e.currentTarget.getBoundingClientRect().top }))}
                    className={cx("absolute overflow-hidden rounded-md p-1 text-left text-xs", color(x), x.conflict && "ring-2 ring-red-500")}
                    style={{ top: ((mins(x.start) - first * 60) * HOUR) / 60, height: Math.max(20, ((mins(x.end) - mins(x.start)) * HOUR) / 60), left: `${(x.lane * 100) / ends.length}%`, width: `${100 / ends.length}%` }}>
                    <b className="block truncate">{x.done ? "✓ " : ""}{x.title}</b>{x.start} à {x.end}{mins(x.end) - mins(x.start) > 60 && <span className="block truncate text-slate-500">{KIND[x.kind]}</span>}
                  </button>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
