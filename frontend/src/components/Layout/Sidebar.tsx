import { useAppStore, type LayerKey } from "../../store/useAppStore";

const LAYER_LABELS: Record<LayerKey, { name: string; hint: string; accent: string }> = {
  heatmap: { name: "Risk Heatmap",      hint: "GPU heatmap weighted by severity",      accent: "text-accent-cyan" },
  h3:      { name: "H3 Hex Aggregation", hint: "Uber H3 R7 cells coloured by risk",     accent: "text-accent-violet" },
  clusters:{ name: "Spatial Clusters",   hint: "DBSCAN / HDBSCAN density clusters",     accent: "text-accent-amber" },
  events:  { name: "Live Event Pulses",  hint: "Streaming Kafka crash events",          accent: "text-accent-green" },
};

export default function Sidebar() {
  const layers = useAppStore((s) => s.layers);
  const toggleLayer = useAppStore((s) => s.toggleLayer);
  const hourRange = useAppStore((s) => s.hourRange);
  const setHourRange = useAppStore((s) => s.setHourRange);
  const sevRange = useAppStore((s) => s.severityRange);
  const setSevRange = useAppStore((s) => s.setSeverityRange);
  const weather = useAppStore((s) => s.weatherFilter);
  const setWeather = useAppStore((s) => s.setWeatherFilter);

  return (
    <aside className="flex min-h-0 flex-col gap-4 border-r border-ink-700 bg-ink-900/60 px-4 py-4">
      <SidebarSection title="Layers" subtitle="Visual analytics overlays">
        <div className="flex flex-col gap-2">
          {(Object.keys(LAYER_LABELS) as LayerKey[]).map((k) => (
            <button
              key={k}
              onClick={() => toggleLayer(k)}
              className={
                "group flex items-center justify-between rounded-md border px-3 py-2 text-left transition-all " +
                (layers[k]
                  ? "border-accent-cyan/40 bg-accent-cyan/5 shadow-glow"
                  : "border-ink-600 bg-ink-800/50 hover:border-ink-500")
              }
            >
              <div className="flex flex-col">
                <span className={`text-sm font-medium ${LAYER_LABELS[k].accent}`}>
                  {LAYER_LABELS[k].name}
                </span>
                <span className="text-[11px] text-slate-400">{LAYER_LABELS[k].hint}</span>
              </div>
              <span
                className={
                  "h-2 w-2 rounded-full " +
                  (layers[k] ? "bg-accent-cyan animate-pulse" : "bg-ink-500")
                }
              />
            </button>
          ))}
        </div>
      </SidebarSection>

      <SidebarSection title="Spatiotemporal Filter" subtitle="WHERE × WHEN × WEATHER">
        <div className="space-y-3">
          <RangeRow
            label="Hour of day"
            value={`${hourRange[0]}:00 – ${hourRange[1]}:00`}
          >
            <DualRange
              min={0}
              max={23}
              value={hourRange}
              onChange={setHourRange}
            />
          </RangeRow>
          <RangeRow
            label="Severity"
            value={`S${sevRange[0]} – S${sevRange[1]}`}
          >
            <DualRange
              min={1}
              max={4}
              value={sevRange}
              onChange={setSevRange}
            />
          </RangeRow>

          <div className="flex flex-col gap-1">
            <label className="text-[11px] uppercase tracking-wide text-slate-500">
              Weather contains
            </label>
            <input
              type="text"
              value={weather}
              onChange={(e) => setWeather(e.target.value)}
              placeholder="e.g. Rain, Fog, Snow"
              className="rounded-md border border-ink-600 bg-ink-800/70 px-3 py-2 text-sm text-slate-200 outline-none transition focus:border-accent-cyan/60"
            />
          </div>
        </div>
      </SidebarSection>

      <SidebarSection title="System">
        <ul className="space-y-1 font-mono text-[11px] text-slate-400">
          <li>• Streaming: Kafka simulator → Consumer → PostGIS → WS</li>
          <li>• ML: HistGradientBoosting / XGBoost / RF</li>
          <li>• Spatial idx: PostGIS GiST + H3 multi-resolution</li>
          <li>• Clustering: DBSCAN / HDBSCAN haversine</li>
        </ul>
      </SidebarSection>
    </aside>
  );
}

function SidebarSection({
  title, subtitle, children,
}: { title: string; subtitle?: string; children: React.ReactNode }) {
  return (
    <section>
      <header className="mb-2">
        <h3 className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-300">{title}</h3>
        {subtitle ? <p className="text-[10px] text-slate-500">{subtitle}</p> : null}
      </header>
      {children}
    </section>
  );
}

function RangeRow({
  label, value, children,
}: { label: string; value: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="mb-1 flex items-center justify-between">
        <span className="text-[11px] uppercase tracking-wide text-slate-500">{label}</span>
        <span className="font-mono text-[11px] text-accent-cyan">{value}</span>
      </div>
      {children}
    </div>
  );
}

function DualRange({
  min, max, value, onChange,
}: {
  min: number; max: number;
  value: [number, number];
  onChange: (v: [number, number]) => void;
}) {
  const [a, b] = value;
  return (
    <div className="flex items-center gap-2">
      <input
        type="range" min={min} max={max} value={a}
        onChange={(e) => onChange([Math.min(+e.target.value, b), b])}
        className="w-full accent-accent-cyan"
      />
      <input
        type="range" min={min} max={max} value={b}
        onChange={(e) => onChange([a, Math.max(+e.target.value, a)])}
        className="w-full accent-accent-violet"
      />
    </div>
  );
}
