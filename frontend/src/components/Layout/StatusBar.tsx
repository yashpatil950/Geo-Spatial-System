import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import { useAppStore } from "../../store/useAppStore";

export default function StatusBar() {
  const { data: ml } = useQuery({ queryKey: ["ml-status"], queryFn: api.mlStatus });
  const { data: windows } = useQuery({
    queryKey: ["stream-windows"],
    queryFn: api.streamWindows,
    refetchInterval: 5_000,
  });
  const liveCount = useAppStore((s) => s.liveEvents.length);

  return (
    <footer className="flex h-7 items-center justify-between border-t border-ink-700 bg-ink-950/90 px-4 font-mono text-[11px] text-slate-500">
      <div className="flex items-center gap-4">
        <span>● PostGIS connected</span>
        <span>● Kafka topic: <span className="text-accent-cyan">crash-events</span></span>
        <span>● ML: {ml?.model_loaded ? <span className="text-accent-green">loaded</span> : <span className="text-accent-amber">heuristic</span>}</span>
      </div>
      <div className="flex items-center gap-4">
        <span>buffer: {liveCount}</span>
        {windows?.map((w) => (
          <span key={w.window_label}>
            {w.window_label}: <span className="text-accent-cyan">{w.event_count}</span>
            {" · risk "}<span className="text-accent-amber">{(w.avg_risk_score ?? 0).toFixed(2)}</span>
          </span>
        ))}
      </div>
    </footer>
  );
}
