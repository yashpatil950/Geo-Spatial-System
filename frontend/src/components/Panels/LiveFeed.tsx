import { useAppStore } from "../../store/useAppStore";
import type { LiveEvent, RiskBand } from "../../types";

const BAND_COLOR: Record<string, string> = {
  low: "text-accent-cyan border-accent-cyan/40 bg-accent-cyan/5",
  med: "text-accent-amber border-accent-amber/40 bg-accent-amber/5",
  high: "text-accent-rose border-accent-rose/40 bg-accent-rose/5",
  extreme: "text-risk-extreme border-risk-extreme/50 bg-risk-extreme/10",
};

export default function LiveFeed() {
  const events = useAppStore((s) => s.liveEvents);
  const wsConnected = useAppStore((s) => s.wsConnected);

  return (
    <section className="flex min-h-0 flex-1 flex-col rounded-xl glass p-3">
      <header className="mb-2 flex items-center justify-between">
        <div>
          <h3 className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-200">
            Live Crash Stream
          </h3>
          <p className="text-[10px] text-slate-500">
            Kafka <span className="text-accent-cyan">crash-events</span> · WS fan-out
          </p>
        </div>
        <span
          className={
            "rounded border px-1.5 py-0.5 font-mono text-[10px] " +
            (wsConnected
              ? "border-accent-green/40 bg-accent-green/10 text-accent-green"
              : "border-accent-rose/40 bg-accent-rose/10 text-accent-rose")
          }
        >
          {wsConnected ? "● live" : "● reconnecting"}
        </span>
      </header>
      <ul className="min-h-0 flex-1 space-y-1.5 overflow-auto pr-1">
        {events.length === 0 && (
          <li className="rounded-md border border-dashed border-ink-600 bg-ink-800/40 px-3 py-4 text-center text-[11px] text-slate-500">
            Awaiting events from streaming pipeline…
          </li>
        )}
        {events.map((e: LiveEvent) => (
          <li
            key={`${e.id ?? e.source_id ?? e.start_time}-${e.lat}-${e.lon}`}
            className="feed-in rounded-md border border-ink-600 bg-ink-800/60 px-2.5 py-2"
          >
            <div className="flex items-center justify-between gap-2">
              <span
                className={
                  "rounded border px-1.5 py-0.5 font-mono text-[10px] " +
                  (BAND_COLOR[e.risk_band ?? "low"] ?? "")
                }
              >
                {(e.risk_band ?? "low").toUpperCase()} · S{e.severity}
              </span>
              <span className="font-mono text-[10px] text-slate-400">
                {timeAgo(e.start_time)}
              </span>
            </div>
            <div className="mt-1 truncate text-[11px] text-slate-200">
              {e.city ?? "—"}, {e.state ?? "—"}
              {e.weather_condition ? (
                <span className="ml-2 text-slate-400">· {e.weather_condition}</span>
              ) : null}
            </div>
            <div className="mt-1 flex items-center justify-between font-mono text-[10px] text-slate-500">
              <span>{e.lat.toFixed(3)}, {e.lon.toFixed(3)}</span>
              <span>risk {e.risk_score?.toFixed(2) ?? "—"}</span>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}

function timeAgo(iso: string): string {
  const t = new Date(iso).getTime();
  if (Number.isNaN(t)) return "—";
  const diff = Math.max(0, (Date.now() - t) / 1000);
  if (diff < 60) return `${Math.floor(diff)}s ago`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  return `${Math.floor(diff / 3600)}h ago`;
}
