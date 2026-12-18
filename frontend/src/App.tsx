import { Component, useEffect, useMemo, useState, type ErrorInfo, type ReactNode } from "react";
import {
  Activity, ArrowDownRight, ArrowUpRight, BarChart3, Bell, BookOpen,
  CalendarDays, CheckCircle2, ChevronDown, CircleHelp, Clock3, Database,
  Download, ExternalLink, FileText, Globe2, LayoutDashboard, LineChart,
  Menu, RefreshCw, Search, ShieldCheck, SlidersHorizontal, Sprout,
  TrendingUp, Wallet, X
} from "lucide-react";

type ApiPage<T> = { count: number; results: T[]; next?: string | null; previous?: string | null };
type Source = { id: number; name: string; institution: string; base_url: string; licence: string; terms_url: string };
type Indicator = { id: number; code: string; name: string; category: string; description: string; unit: string; methodology_url: string };
type Series = { id: number; country_code: string; frequency: string; indicator_code: string; indicator_name: string; unit: string; source_name: string };
type Observation = {
  id: number; series_id: number; indicator_code: string; indicator_name: string; unit: string;
  frequency: string; period_start: string; period_end: string; value: string | null;
  source_published_at: string | null; retrieved_at: string; source_url: string;
  source_name: string; source_status: string; is_derived: boolean;
};
type Health = { status: string; service: string; database: string; timestamp: string };
type DashboardData = {
  health: Health | null; sources: Source[]; indicators: Indicator[];
  series: Series[]; observations: Observation[]; error: string | null;
};

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const endpoint = (path: string) => `${API_BASE}/api/${path}`;
const emptyData: DashboardData = { health: null, sources: [], indicators: [], series: [], observations: [], error: null };

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(endpoint(path), { headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error(`API request failed (${response.status})`);
  return response.json() as Promise<T>;
}
function formatValue(value: string | null, unit: string) {
  if (value === null || value === undefined) return "Not available";
  const number = Number(value);
  if (!Number.isFinite(number)) return value;
  return new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 }).format(number) + (unit ? ` ${unit}` : "");
}
function dateLabel(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat("en-GB", { day: "2-digit", month: "short", year: "numeric" }).format(date);
}
function frequencyLabel(value: string) {
  return ({ D: "Daily", W: "Weekly", M: "Monthly", Q: "Quarterly", A: "Annual" } as Record<string, string>)[value] || value;
}

function MetricCard({ title, icon: Icon, observation, note }: {
  title: string; icon: typeof TrendingUp; observation?: Observation; note: string;
}) {
  return <article className="metric-card">
    <div className="metric-top"><span>{title}</span><span className="metric-icon"><Icon size={17} /></span></div>
    {observation ? <>
      <div className="metric-value">{formatValue(observation.value, observation.unit)}</div>
      <div className="metric-foot"><span>{dateLabel(observation.period_end)}</span><span className="live-dot">Latest available</span></div>
    </> : <>
      <div className="metric-value unavailable">Awaiting data</div>
      <div className="metric-foot"><span>{note}</span><span className="status-pending">Under review</span></div>
    </>}
  </article>;
}

function TrendChart({ observations }: { observations: Observation[] }) {
  const points = useMemo(() => observations
    .filter((item) => item.value !== null && Number.isFinite(Number(item.value)))
    .sort((a, b) => a.period_start.localeCompare(b.period_start))
    .slice(-36), [observations]);
  if (points.length < 2) return <div className="chart-empty">
    <div className="empty-chart-icon"><LineChart size={23} /></div>
    <strong>Historical series will appear here</strong>
    <span>There are no approved observations available for public display yet.</span>
  </div>;
  const values = points.map((point) => Number(point.value));
  const min = Math.min(...values), max = Math.max(...values);
  const spread = max - min || 1;
  const coords = values.map((value, index) => ({
    x: 8 + (index / Math.max(values.length - 1, 1)) * 584,
    y: 170 - ((value - min) / spread) * 142
  }));
  const line = coords.map((point, index) => `${index ? "L" : "M"} ${point.x} ${point.y}`).join(" ");
  const area = `${line} L 592 184 L 8 184 Z`;
  return <div className="chart-wrap">
    <svg viewBox="0 0 600 205" role="img" aria-label="Historical indicator trend">
      {[35, 82, 129, 176].map((y) => <line key={y} x1="8" x2="592" y1={y} y2={y} className="grid-line" />)}
      <path d={area} className="chart-area" /><path d={line} className="chart-line" />
      {coords.map((point, index) => <circle key={index} cx={point.x} cy={point.y} r="2.7" className="chart-point" />)}
    </svg>
    <div className="chart-axis"><span>{dateLabel(points[0].period_start)}</span><span>{dateLabel(points[points.length - 1].period_end)}</span></div>
  </div>;
}
export default function App() {
  return <DashboardErrorBoundary><DashboardApp /></DashboardErrorBoundary>;
}

function SourceRow({ name, organisation, detail }: { name: string; organisation: string; detail: string }) {
  return <div className="source-row">
    <div className="source-mark"><Database size={16} /></div>
    <div className="source-copy"><strong>{name}</strong><span>{organisation}</span></div>
    <div className="source-state"><span className="state-dot" />{detail}</div>
  </div>;
}

class DashboardErrorBoundary extends Component<{ children: ReactNode }, { error: string | null }> {
  state = { error: null as string | null };
  static getDerivedStateFromError(error: Error) { return { error: error.message || 'Unexpected rendering error.' }; }
  componentDidCatch(error: Error, info: ErrorInfo) { console.error('MEID dashboard render error', error, info); }
  render() {
    if (this.state.error) return <main className="fatal-error"><div className="fatal-error-card"><strong>MEID could not render this page</strong><p>{this.state.error}</p><button onClick={() => window.location.reload()}>Reload dashboard</button></div></main>;
    return this.props.children;
  }
}
function DashboardApp() {
  const [data, setData] = useState<DashboardData>(emptyData);
  const [loading, setLoading] = useState(true);
  const [lastChecked, setLastChecked] = useState<Date | null>(null);
  const [activeNav, setActiveNav] = useState("Overview");
  const [mobileNav, setMobileNav] = useState(false);
  const [search, setSearch] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [selectedIndicator, setSelectedIndicator] = useState<Indicator | null>(null);

  const refresh = async () => {
    setLoading(true);
    try {
      const results = await Promise.allSettled([
        getJson<Health>("health/"),
        getJson<ApiPage<Source>>("v1/sources/?page_size=100"),
        getJson<ApiPage<Indicator>>("v1/indicators/?page_size=500"),
        getJson<ApiPage<Series>>("v1/series/?page_size=500"),
        getJson<ApiPage<Observation>>("v1/observations/?page_size=500")
      ]);
      const failed = results.find((result) => result.status === "rejected") as PromiseRejectedResult | undefined;
      setData({
        health: results[0].status === "fulfilled" ? results[0].value : null,
        sources: results[1].status === "fulfilled" ? results[1].value.results : [],
        indicators: results[2].status === "fulfilled" ? results[2].value.results : [],
        series: results[3].status === "fulfilled" ? results[3].value.results : [],
        observations: results[4].status === "fulfilled" ? results[4].value.results : [],
        error: failed ? "Some data services could not be reached. Please try again." : null
      });
      setLastChecked(new Date());
    } catch {
      setData({ ...emptyData, error: "The dashboard could not connect to the MEID API." });
    } finally { setLoading(false); }
  };

  useEffect(() => { void refresh(); }, []);

  const latestFor = (terms: string[]) => {
    const matches = data.observations.filter((item) => terms.some((term) => `${item.indicator_name} ${item.indicator_code} ${item.source_name}`.toLowerCase().includes(term)));
    return matches.sort((a, b) => b.period_end.localeCompare(a.period_end))[0];
  };
  const visibleIndicators = data.indicators.filter((item) =>
    `${item.name} ${item.category} ${item.code}`.toLowerCase().includes(search.toLowerCase()));
  const chartSeries = data.series.find((item) =>
    (!selectedIndicator || item.indicator_code === selectedIndicator.code) &&
    data.observations.filter((observation) => observation.series_id === item.id).length > 1);
  const chartObservations = chartSeries
    ? data.observations.filter((item) => item.series_id === chartSeries.id)
    : [];
  const navItems = [
    { label: "Overview", icon: LayoutDashboard },
    { label: "Economic indicators", icon: Activity },
    { label: "Data explorer", icon: BarChart3 },
    { label: "Sources & methodology", icon: BookOpen },
    { label: "Reports", icon: FileText }
  ];

  const selectNav = (label: string) => { setActiveNav(label); setMobileNav(false); };
  const exportReport = () => {
    if (!data.observations.length) return;
    const columns = ["Indicator", "Code", "Value", "Unit", "Frequency", "Period start", "Period end", "Source", "Source URL", "Retrieved at"];
    const rows = data.observations.map((item) => [
      item.indicator_name, item.indicator_code, item.value ?? "", item.unit,
      frequencyLabel(item.frequency), item.period_start, item.period_end,
      item.source_name, item.source_url, item.retrieved_at
    ]);
    const csv = [columns, ...rows].map((row) => row.map((value) => `"${String(value).replace(/"/g, '""')}"`).join(",")).join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "meid-approved-observations.csv";
    anchor.click();
    URL.revokeObjectURL(url);
  };
  return <div className="app-shell">
    {mobileNav && <button className="mobile-scrim" aria-label="Close navigation" onClick={() => setMobileNav(false)} />}
    <aside className={`sidebar ${mobileNav ? "sidebar-open" : ""}`}>
      <div className="brand">
        <div className="brand-symbol"><span>M</span></div>
        <div><strong>MEID</strong><small>ECONOMIC INTELLIGENCE</small></div>
        <button className="close-nav" onClick={() => setMobileNav(false)} aria-label="Close menu"><X size={18} /></button>
      </div>
      <div className="workspace-label">WORKSPACE</div>
      <nav className="main-nav">
        {navItems.map(({ label, icon: Icon }) => <button key={label} onClick={() => selectNav(label)} className={activeNav === label ? "nav-item active" : "nav-item"}>
          <Icon size={18} strokeWidth={1.8} /><span>{label}</span>{label === "Overview" && <span className="nav-active-mark" />}
        </button>)}
      </nav>
      <div className="sidebar-divider" />
      <div className="workspace-label">YOUR COUNTRY</div>
      <button className="country-select"><span className="malawi-flag"><i /><i /><i /></span><span>Malawi</span><ChevronDown size={15} /></button>
      <div className="sidebar-bottom">
        <div className="integrity-card"><ShieldCheck size={18} /><div><strong>Data integrity first</strong><span>Every published figure is source-traceable.</span></div></div>
        <button className="nav-item support-item" onClick={() => selectNav("Help & documentation")}><CircleHelp size={18} /><span>Help & documentation</span></button>
        <div className="user-profile"><div className="avatar">ME</div><div><strong>MEID Research</strong><span>Public workspace</span></div><ChevronDown size={15} /></div>
      </div>
    </aside>

    <main className="main-content">
      <header className="topbar">
        <div className="topbar-left"><button className="menu-toggle" onClick={() => setMobileNav(true)} aria-label="Open menu"><Menu size={20} /></button><div className="breadcrumb">Malawi <span>/</span> <strong>{activeNav}</strong></div></div>
        <div className="topbar-actions">
          <div className="search-wrap"><div className="search-box"><Search size={16} /><input value={search} onFocus={() => setSearchOpen(true)} onChange={(event) => { setSearch(event.target.value); setSelectedIndicator(null); setSearchOpen(true); }} onKeyDown={(event) => { if (event.key === "Escape") setSearchOpen(false); }} placeholder="Search indicators..." aria-label="Search indicators" /><kbd>⌘ K</kbd></div>
            {searchOpen && search.trim() && <div className="search-results">{visibleIndicators.length ? visibleIndicators.slice(0, 6).map((item) => <button key={item.id} onClick={() => { setSelectedIndicator(item); setSearch(item.name); setSearchOpen(false); }}><strong>{item.name}</strong><span>{item.category} · {item.code}</span></button>) : <div className="search-no-results">No approved indicators match this search.</div>}</div>}</div>
          <button className="icon-button" aria-label="Notifications"><Bell size={18} /><i /></button>
          <div className="top-divider" />
          <button className="language-button"><Globe2 size={16} /> EN <ChevronDown size={14} /></button>
        </div>
      </header>

      <div className="page-content">
        <div className="page-heading">
          <div><div className="eyebrow"><span className="eyebrow-line" /> NATIONAL ECONOMIC OVERVIEW</div>
            <h1>Malawi Economic <span>Intelligence</span></h1>
            <p>A clear view of Malawi's economy, backed by verified data.</p></div>
          <div className="heading-actions"><button className="outline-button" onClick={() => void refresh()} disabled={loading}><RefreshCw size={15} className={loading ? "spin" : ""} /> Refresh data</button><button className="primary-button" onClick={exportReport} disabled={!data.observations.length}><Download size={15} /> Export data</button></div>
        </div>

        {data.error && <div className="api-alert"><CircleHelp size={16} />{data.error}<button onClick={() => void refresh()}>Retry</button></div>}

        <div className="status-banner">
          <div className="status-banner-icon"><ShieldCheck size={18} /></div>
          <div><strong>Verified data publication is in progress</strong><span>Source feeds are connected to the research pipeline. Public figures will appear after reuse and redistribution checks are completed.</span></div>
          <span className="review-pill"><span /> SOURCE REVIEW</span>
        </div>

        <section className="section-block">
          <div className="section-heading"><div><h2>Economic snapshot</h2><p>Latest approved observations across key indicators</p></div>
            <span className="period-label"><CalendarDays size={15} /> Latest available</span></div>
          <div className="metrics-grid">
            <MetricCard title="Inflation" icon={TrendingUp} observation={latestFor(["inflation", "consumer price", "cpi"])} note="NSO CPI series" />
            <MetricCard title="Exchange rate" icon={Wallet} observation={latestFor(["exchange rate", "mwk", "usd"])} note="RBM official rates" />
            <MetricCard title="Trade balance" icon={ArrowDownRight} observation={latestFor(["trade balance"])} note="NSO merchandise trade" />
            <MetricCard title="Agriculture" icon={Sprout} observation={latestFor(["agriculture", "crop", "agricultural value"])} note="Agriculture indicators" />
          </div>
        </section>

        <section className="analysis-grid">
          <article className="panel trend-panel">
            <div className="panel-heading"><div><h3>Economic performance</h3><p>{chartSeries ? chartSeries.indicator_name : "Historical trend analysis"}</p></div>
              <span className="period-label">All available history</span></div>
            <div className="chart-legend"><span><i className="legend-dot" /> {chartSeries?.indicator_name || "Indicator trend"}</span><span className="muted-legend">Source-verified observations</span></div>
            <TrendChart observations={chartObservations} />
            <div className="panel-footnote"><ShieldCheck size={14} /> Only approved source observations are shown. Frequency is preserved.</div>
          </article>

          <article className="panel coverage-panel">
            <div className="panel-heading"><div><h3>Data coverage</h3><p>Published information available in MEID</p></div><button className="more-button" aria-label="Data coverage information"><SlidersHorizontal size={17} /></button></div>
            <div className="coverage-total"><strong>{data.observations.length.toLocaleString("en-US")}</strong><span>public observations</span></div>
            <div className="coverage-list">
              <div><span className="coverage-label"><i className="coverage-dot amber" /> Indicators</span><strong>{data.indicators.length}</strong></div>
              <div><span className="coverage-label"><i className="coverage-dot blue" /> Data series</span><strong>{data.series.length}</strong></div>
              <div><span className="coverage-label"><i className="coverage-dot green" /> Approved sources</span><strong>{data.sources.length}</strong></div>
            </div>
            <div className="coverage-note"><Clock3 size={14} /> Figures update as approved releases become available.</div>
          </article>
        </section>

        <section className="lower-grid">
          <article className="panel sources-panel">
            <div className="panel-heading"><div><h3>Source registry</h3><p>Publisher feeds and publication status</p></div><button className="text-action" onClick={() => selectNav("Sources & methodology")}>View methodology <ExternalLink size={13} /></button></div>
            <div className="source-list">
              <SourceRow name="Reserve Bank of Malawi" organisation="Exchange rates" detail="Under review" />
              <SourceRow name="National Statistical Office" organisation="Consumer price index" detail="Under review" />
              <SourceRow name="National Statistical Office" organisation="Merchandise trade" detail="Under review" />
              <SourceRow name="World Bank" organisation="World Development Indicators" detail="Under review" />
            </div>
            <div className="source-disclaimer"><ShieldCheck size={15} /> Sources are not published until dataset-level reuse conditions are cleared.</div>
          </article>

          <article className="panel updates-panel">
            <div className="panel-heading"><div><h3>Platform status</h3><p>Data services and latest check</p></div><span className={data.health?.status === "ok" ? "health-pill healthy" : "health-pill"}><i />{data.health?.status === "ok" ? "Operational" : loading ? "Checking" : "Unavailable"}</span></div>
            <div className="service-row"><span><span className="service-icon"><Activity size={15} /></span>MEID API</span><strong>{data.health?.status === "ok" ? "Connected" : "Not confirmed"}</strong></div>
            <div className="service-row"><span><span className="service-icon"><Database size={15} /></span>Database</span><strong>{data.health?.database === "connected" ? "Connected" : "Not confirmed"}</strong></div>
            <div className="service-row"><span><span className="service-icon"><ShieldCheck size={15} /></span>Publication gate</span><strong className="text-amber">Active</strong></div>
            <div className="last-updated"><Clock3 size={14} /> Last checked {lastChecked ? lastChecked.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "—"}</div>
            <button className="updates-link" onClick={() => void refresh()}>Check services <ArrowUpRight size={14} /></button>
          </article>
        </section>

        <footer className="page-footer"><div>© 2026 Malawi Economic Intelligence Dashboard</div><div><span>Built on verified sources</span><span className="footer-dot" /> <span>Methodology-led research</span></div></footer>
      </div>
    </main>
  </div>;
}