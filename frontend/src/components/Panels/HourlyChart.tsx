import { useQuery } from "@tanstack/react-query";
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../api/client";
import { PanelHeader } from "./SeverityChart";

export default function HourlyChart() {
  const { data = [] } = useQuery({
    queryKey: ["hourly"],
    queryFn: api.hourly,
    refetchInterval: 30_000,
  });

  return (
    <div className="flex h-full flex-col rounded-xl glass p-3">
      <PanelHeader title="Crashes by Hour of Day" caption="diurnal pattern · risk shading" />
      <div className="min-h-0 flex-1">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 6, right: 6, bottom: 6, left: -16 }}>
            <defs>
              <linearGradient id="hourArea" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.55} />
                <stop offset="100%" stopColor="#22d3ee" stopOpacity={0.0} />
              </linearGradient>
            </defs>
            <XAxis dataKey="hour" stroke="#475569" fontSize={11} />
            <YAxis stroke="#475569" fontSize={11} />
            <Tooltip
              contentStyle={{ background: "#0a0d14", border: "1px solid #1f2533", borderRadius: 6, fontSize: 11 }}
              labelStyle={{ color: "#22d3ee" }}
              formatter={(value: any, key: string) => {
                if (key === "avg_severity") return [Number(value).toFixed(2), "avg severity"];
                return [value, "events"];
              }}
              labelFormatter={(h) => `${h}:00`}
            />
            <Area
              type="monotone"
              dataKey="count"
              stroke="#22d3ee"
              strokeWidth={2}
              fill="url(#hourArea)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
