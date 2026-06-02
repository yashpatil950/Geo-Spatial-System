import { useAppStore } from "../../store/useAppStore";

export default function Topbar() {
  const wsConnected = useAppStore((s) => s.wsConnected);

  return (
    <header className="flex h-14 items-center justify-between border-b border-ink-700 bg-ink-900/80 px-5 backdrop-blur">
      <div className="flex items-center gap-3">
        <div className="grid h-8 w-8 place-items-center rounded-md border border-accent-cyan/30 bg-accent-cyan/10">
          <svg viewBox="0 0 32 32" className="h-5 w-5 text-accent-cyan">
            <path
              d="M6 22 L16 6 L26 22 Z"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinejoin="round"
            />
          </svg>
        </div>
        <div className="flex items-baseline gap-3">
          <h1 className="font-mono text-[15px] font-semibold tracking-tight text-slate-50">
            CrashIntel
            <span className="ml-2 text-[11px] font-normal text-slate-400">
              Geospatial Crash Risk Intelligence
            </span>
          </h1>
          <span className="rounded border border-accent-violet/30 bg-accent-violet/10 px-1.5 py-0.5 font-mono text-[10px] text-accent-violet">
            v0.1
          </span>
        </div>
      </div>

      <div className="flex items-center gap-4 text-xs text-slate-400">
        <span className="hidden sm:inline">PostGIS · H3 · Kafka · FastAPI · Deck.gl</span>
        <div className="flex items-center gap-2">
          <span
            className={
              "h-2 w-2 rounded-full " +
              (wsConnected ? "bg-accent-green animate-pulse" : "bg-accent-rose")
            }
          />
          <span className="font-mono text-[11px]">
            {wsConnected ? "STREAM LIVE" : "STREAM OFFLINE"}
          </span>
        </div>
      </div>
    </header>
  );
}
