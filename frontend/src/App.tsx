import { useEventStream } from "./hooks/useEventStream";
import Topbar from "./components/Layout/Topbar";
import Sidebar from "./components/Layout/Sidebar";
import StatusBar from "./components/Layout/StatusBar";
import MapView from "./components/Map/MapView";
import LiveFeed from "./components/Panels/LiveFeed";
import KpiStrip from "./components/Panels/KpiStrip";
import SeverityChart from "./components/Panels/SeverityChart";
import HourlyChart from "./components/Panels/HourlyChart";
import HotspotTable from "./components/Panels/HotspotTable";
import WeatherPanel from "./components/Panels/WeatherPanel";

export default function App() {
  useEventStream();

  return (
    <div className="cmd-bg flex h-screen w-screen flex-col text-slate-200">
      <Topbar />
      <div className="grid flex-1 min-h-0 grid-cols-[280px_minmax(0,1fr)_360px]">
        <Sidebar />
        <main className="flex min-w-0 flex-col">
          <KpiStrip />
          <div className="grid min-h-0 flex-1 grid-rows-[minmax(0,1fr)_280px] gap-3 px-3 pb-3">
            <div className="relative min-h-0 overflow-hidden rounded-xl glass-strong shadow-glow">
              <MapView />
            </div>
            <div className="grid min-h-0 grid-cols-3 gap-3">
              <SeverityChart />
              <HourlyChart />
              <WeatherPanel />
            </div>
          </div>
        </main>
        <aside className="flex min-h-0 flex-col gap-3 border-l border-ink-700 bg-ink-900/60 px-3 py-3">
          <LiveFeed />
          <HotspotTable />
        </aside>
      </div>
      <StatusBar />
    </div>
  );
}
