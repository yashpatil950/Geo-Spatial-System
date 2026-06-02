import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";

export default function HotspotTable() {
  const { data = [] } = useQuery({
    queryKey: ["dangerous-roads"],
    queryFn: () => api.dangerousRoads(15),
    refetchInterval: 30_000,
  });

  return (
    <section className="flex min-h-0 flex-col rounded-xl glass p-3">
      <header className="mb-2">
        <h3 className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-200">
          Top Dangerous Roads
        </h3>
        <p className="text-[10px] text-slate-500">avg risk-weighted ranking</p>
      </header>
      <ul className="min-h-0 max-h-72 overflow-auto space-y-1 pr-1">
        {data.map((d, i) => (
          <li
            key={`${d.street}-${d.city}-${i}`}
            className="flex items-center justify-between gap-2 rounded-md border border-ink-700 bg-ink-800/50 px-2.5 py-1.5"
          >
            <div className="min-w-0">
              <div className="truncate text-[11px] text-slate-200">
                <span className="mr-1.5 font-mono text-accent-cyan">#{i + 1}</span>
                {d.street}
              </div>
              <div className="truncate text-[10px] text-slate-500">
                {d.city ?? "—"}, {d.state ?? "—"} · {d.event_count} events
              </div>
            </div>
            <div className="flex flex-col items-end">
              <span
                className="font-mono text-[11px]"
                style={{ color: riskColor(d.risk_score) }}
              >
                {d.risk_score.toFixed(2)}
              </span>
              <span className="font-mono text-[10px] text-slate-500">
                S{d.avg_severity.toFixed(1)}
              </span>
            </div>
          </li>
        ))}
        {data.length === 0 && (
          <li className="rounded-md border border-dashed border-ink-600 bg-ink-800/40 px-3 py-4 text-center text-[11px] text-slate-500">
            Aggregating roadway-level risk…
          </li>
        )}
      </ul>
    </section>
  );
}

function riskColor(score: number): string {
  if (score >= 0.8) return "#f43f5e";
  if (score >= 0.6) return "#fb7185";
  if (score >= 0.35) return "#fbbf24";
  return "#22d3ee";
}
