import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";

export default function KpiStrip() {
  const { data } = useQuery({
    queryKey: ["kpi"],
    queryFn: api.kpi,
    refetchInterval: 6_000,
  });

  return (
    <div className="grid grid-cols-6 gap-3 px-3 pb-2 pt-3">
      <Kpi label="Events ingested" value={fmt(data?.total_events)} accent="cyan" />
      <Kpi label="High-severity (S3+S4)" value={fmt(data?.high_severity_events)} accent="rose" />
      <Kpi label="Avg severity" value={(data?.avg_severity ?? 0).toFixed(2)} accent="violet" />
      <Kpi label="Last 5 min" value={fmt(data?.streaming_events_5m)} accent="green" pulse />
      <Kpi label="Last 60 min" value={fmt(data?.streaming_events_60m)} accent="cyan" />
      <Kpi
        label="Live avg risk (5m)"
        value={(data?.avg_risk_score_5m ?? 0).toFixed(2)}
        accent="amber"
      />
    </div>
  );
}

function Kpi({
  label, value, accent = "cyan", pulse = false,
}: { label: string; value: string; accent?: "cyan" | "violet" | "amber" | "rose" | "green"; pulse?: boolean }) {
  const color =
    accent === "cyan" ? "text-accent-cyan" :
    accent === "violet" ? "text-accent-violet" :
    accent === "amber" ? "text-accent-amber" :
    accent === "rose" ? "text-accent-rose" : "text-accent-green";
  const ring =
    accent === "cyan" ? "ring-accent-cyan/30" :
    accent === "violet" ? "ring-accent-violet/30" :
    accent === "amber" ? "ring-accent-amber/30" :
    accent === "rose" ? "ring-accent-rose/30" : "ring-accent-green/30";
  return (
    <div className={`relative rounded-xl glass px-4 py-3 ring-1 ${ring}`}>
      {pulse && (
        <span className="absolute right-3 top-3 inline-flex h-2 w-2">
          <span className={`absolute inline-flex h-full w-full rounded-full bg-accent-green opacity-60 pulse-ring`} />
          <span className="relative inline-flex h-2 w-2 rounded-full bg-accent-green" />
        </span>
      )}
      <div className="text-[10px] font-medium uppercase tracking-[0.18em] text-slate-400">{label}</div>
      <div className={`mt-1 font-mono text-2xl font-semibold ${color}`}>{value}</div>
    </div>
  );
}

function fmt(n?: number | null): string {
  if (n == null) return "—";
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}k`;
  return String(n);
}
