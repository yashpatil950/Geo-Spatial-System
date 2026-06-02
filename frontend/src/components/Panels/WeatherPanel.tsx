import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import { PanelHeader } from "./SeverityChart";

export default function WeatherPanel() {
  const { data = [] } = useQuery({
    queryKey: ["weather"],
    queryFn: api.weather,
    refetchInterval: 30_000,
  });

  const max = Math.max(1, ...data.map((d) => d.count));

  return (
    <div className="flex h-full flex-col rounded-xl glass p-3">
      <PanelHeader title="Weather × Severity" caption="weather-conditioned crash share" />
      <div className="min-h-0 flex-1 overflow-auto">
        <ul className="space-y-1.5 pr-1">
          {data.slice(0, 12).map((d) => (
            <li key={d.weather_condition} className="flex items-center gap-2">
              <span className="w-28 truncate text-[11px] text-slate-300">{d.weather_condition}</span>
              <div className="relative h-2 flex-1 rounded bg-ink-700">
                <div
                  className="h-2 rounded"
                  style={{
                    width: `${(d.count / max) * 100}%`,
                    background:
                      d.avg_severity >= 3
                        ? "linear-gradient(90deg,#fbbf24,#fb7185)"
                        : "linear-gradient(90deg,#22d3ee,#a78bfa)",
                  }}
                />
              </div>
              <span className="w-12 text-right font-mono text-[11px] text-slate-300">{d.count}</span>
              <span className="w-10 text-right font-mono text-[10px] text-accent-amber">
                {d.avg_severity.toFixed(2)}
              </span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
