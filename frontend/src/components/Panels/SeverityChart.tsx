import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../api/client";

const COLORS: Record<number, string> = { 1: "#22d3ee", 2: "#a78bfa", 3: "#fbbf24", 4: "#f43f5e" };

export default function SeverityChart() {
  const { data = [] } = useQuery({
    queryKey: ["severity"],
    queryFn: api.severity,
    refetchInterval: 15_000,
  });

  return (
    <div className="flex h-full flex-col rounded-xl glass p-3">
      <PanelHeader title="Severity Distribution" caption="S1 minor → S4 fatal" />
      <div className="min-h-0 flex-1">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 6, right: 6, bottom: 6, left: -16 }}>
            <XAxis dataKey="severity" stroke="#475569" fontSize={11} tickFormatter={(v) => `S${v}`} />
            <YAxis stroke="#475569" fontSize={11} />
            <Tooltip
              contentStyle={{ background: "#0a0d14", border: "1px solid #1f2533", borderRadius: 6, fontSize: 11 }}
              labelStyle={{ color: "#22d3ee" }}
            />
            <Bar dataKey="count" radius={[6, 6, 0, 0]}>
              {data.map((d) => (
                <Cell key={d.severity} fill={COLORS[d.severity] ?? "#94a3b8"} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export function PanelHeader({ title, caption }: { title: string; caption?: string }) {
  return (
    <header className="mb-2 flex items-baseline justify-between">
      <h3 className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-200">{title}</h3>
      {caption ? <span className="text-[10px] text-slate-500">{caption}</span> : null}
    </header>
  );
}
