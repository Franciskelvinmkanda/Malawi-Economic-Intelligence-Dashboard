import { Component, useEffect, useMemo, useState, type ErrorInfo, type ReactNode } from "react";
import {
  Activity, ArrowDownRight, ArrowUpRight, BarChart3, Bell, BookOpen, CalendarDays,
  CheckCircle2, ChevronRight, CircleHelp, Clock3, Database, Download, ExternalLink,
  FileText, Globe2, LayoutDashboard, LineChart, Menu, RefreshCw, Search, ShieldCheck,
  Sprout, TrendingUp, Wallet, X
} from "lucide-react";

type Page<T> = { count: number; results: T[]; next?: string | null };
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
type Data = { health: Health | null; sources: Source[]; indicators: Indicator[]; series: Series[]; observations: Observation[]; error: string | null };
const API = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const empty: Data = { health: null, sources: [], indicators: [], series: [], observations: [], error: null };
async function get<T>(path: string): Promise<T> {
  const response = await fetch(`${API}/api/${path}`, { headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error(`API request failed (${response.status})`);
  return response.json() as Promise<T>;
}
const frequency = (value: string) => ({ D: "Daily", W: "Weekly", M: "Monthly", Q: "Quarterly", A: "Annual" } as Record<string,string>)[value] || value;
const date = (value?: string | null) => {
  if (!value) return "Not yet published";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? value : new Intl.DateTimeFormat("en-GB",{day:"2-digit",month:"short",year:"numeric"}).format(parsed);
};
const number = (value: string | null, unit: string) => value === null ? "Unavailable" : `${new Intl.NumberFormat("en-US",{maximumFractionDigits:2}).format(Number(value))}${unit ? ` ${unit}` : ""}`;

function ErrorBoundary({children}: {children: ReactNode}) {
  return <Boundary>{children}</Boundary>;
}
class Boundary extends Component<{children:ReactNode},{error:string|null}> {
  state={error:null as string|null};
  static getDerivedStateFromError(error:Error){return {error:error.message || "Unexpected rendering error"};}
  componentDidCatch(error:Error, info:ErrorInfo){console.error("MEID dashboard error",error,info);}
  render(){
    if(this.state.error) return <main className="fatal"><div><ShieldCheck/><h1>MEID could not load this view</h1><p>{this.state.error}</p><button onClick={()=>window.location.reload()}>Reload dashboard</button></div></main>;
    return this.props.children;
  }
}
function EmptyChart({title="No approved observations yet"}:{title?:string}) {
  return <div className="empty-chart"><div className="empty-chart-mark"><LineChart size={23}/></div><strong>{title}</strong><p>Historical trends will appear here when the source data is cleared for public use.</p><span>NO PUBLIC DATA AVAILABLE</span></div>;
}
function Trend({items}:{items:Observation[]}) {
  const points=useMemo(()=>items.filter(x=>x.value!==null && Number.isFinite(Number(x.value))).sort((a,b)=>a.period_start.localeCompare(b.period_start)).slice(-36),[items]);
  if(points.length<2) return <EmptyChart/>;
  const vals=points.map(x=>Number(x.value)), min=Math.min(...vals), max=Math.max(...vals), spread=max-min||1;
  const xy=vals.map((v,i)=>({x:10+i/(vals.length-1)*580,y:166-(v-min)/spread*130}));
  const path=xy.map((p,i)=>`${i?"L":"M"} ${p.x} ${p.y}`).join(" ");
  return <div className="trend-chart"><svg viewBox="0 0 600 190" role="img" aria-label="Verified historical data trend">{[30,75,120,165].map(y=><line key={y} x1="8" x2="592" y1={y} y2={y} className="gridline"/>)}<path d={path} className="trend-line"/>{xy.map((p,i)=><circle key={i} cx={p.x} cy={p.y} r="3" className="trend-point"/>)}</svg><div className="axis"><span>{date(points[0].period_start)}</span><span>{date(points[points.length-1].period_end)}</span></div></div>;
}
function Metric({title,icon:Icon,observation,source}:{title:string;icon:typeof TrendingUp;observation?:Observation;source:string}) {
  return <article className="metric"><div className="metric-head"><span>{title}</span><i><Icon size={17}/></i></div><strong className={observation?"metric-value":"metric-unavailable"}>{observation?number(observation.value,observation.unit):"Awaiting data"}</strong><div className="metric-bottom"><span>{observation?date(observation.period_end):source}</span><span className="pending"> {observation?"Latest":"Under review"}</span></div></article>;
}
function AppView() {
  const [data,setData]=useState<Data>(empty);
  const [loading,setLoading]=useState(true);
  const [checked,setChecked]=useState<Date|null>(null);
  const [view,setView]=useState("Overview");
  const [mobile,setMobile]=useState(false);
  const [query,setQuery]=useState("");
  const [notice,setNotice]=useState(false);
  const [selected,setSelected]=useState("");
  const refresh=async()=>{
    setLoading(true);
    const results=await Promise.allSettled([
      get<Health>("health/"),
      get<Page<Source>>("v1/sources/?page_size=100"),
      get<Page<Indicator>>("v1/indicators/?page_size=100"),
      get<Page<Series>>("v1/series/?page_size=100"),
      get<Page<Observation>>("v1/observations/?page_size=100")
    ]);
    const err=results.some(x=>x.status==="rejected");
    setData({
      health:results[0].status==="fulfilled"?results[0].value:null,
      sources:results[1].status==="fulfilled"?results[1].value.results:[],
      indicators:results[2].status==="fulfilled"?results[2].value.results:[],
      series:results[3].status==="fulfilled"?results[3].value.results:[],
      observations:results[4].status==="fulfilled"?results[4].value.results:[],
      error:err?"One or more API services could not be reached. Retry to check the connection.":null
    });
    setChecked(new Date()); setLoading(false);
  };
  useEffect(()=>{void refresh();},[]);
  const latest=(terms:string[])=>data.observations.filter(o=>terms.some(t=>`${o.indicator_name} ${o.indicator_code}`.toLowerCase().includes(t))).sort((a,b)=>b.period_end.localeCompare(a.period_end))[0];
  const filteredIndicators=data.indicators.filter(i=>`${i.name} ${i.code} ${i.category}`.toLowerCase().includes(query.toLowerCase()));
  const activeSeries=data.series.find(s=>(!selected||s.indicator_code===selected)&&data.observations.filter(o=>o.series_id===s.id).length>1);
  const trend=activeSeries?data.observations.filter(o=>o.series_id===activeSeries.id):[];
  const nav=[
    {label:"Overview",icon:LayoutDashboard},
    {label:"Economic indicators",icon:Activity},
    {label:"Data explorer",icon:BarChart3},
    {label:"Sources & methodology",icon:BookOpen},
    {label:"Reports",icon:FileText}
  ];
  const exportCsv=()=>{
    const headers=["Indicator","Code","Value","Unit","Frequency","Period start","Period end","Source","Source URL","Retrieved at"];
    const rows=data.observations.map(o=>[o.indicator_name,o.indicator_code,o.value??"",o.unit,frequency(o.frequency),o.period_start,o.period_end,o.source_name,o.source_url,o.retrieved_at]);
    const csv=[headers,...rows].map(row=>row.map(v=>`"${String(v).replace(/"/g,'""')}"`).join(",")).join("\n");
    const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
    const a=document.createElement("a");a.href=url;a.download="meid-approved-observations.csv";a.click();URL.revokeObjectURL(url);
  };
  const exportStatus=()=>{
    const rows=[["MEID data availability report"],["Generated",new Date().toISOString()],["API status",data.health?.status??"Not confirmed"],["Database",data.health?.database??"Not confirmed"],["Public indicators",data.indicators.length],["Public series",data.series.length],["Public observations",data.observations.length],["Sources returned by public API",data.sources.length],["Publication policy","Sources under review are not exposed publicly."]];
    const csv=rows.map(r=>r.map(v=>`"${String(v).replace(/"/g,'""')}"`).join(",")).join("\n");
    const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));const a=document.createElement("a");a.href=url;a.download="meid-data-availability-report.csv";a.click();URL.revokeObjectURL(url);
  };
  const sourceRows=[
    ["Reserve Bank of Malawi","Official exchange-rate releases","Exchange rates"],
    ["National Statistical Office","Consumer price index","Inflation and prices"],
    ["National Statistical Office","Merchandise trade statistics","Imports and exports"],
    ["World Bank","World Development Indicators","Long-run development indicators"]
  ];
  const selectView=(v:string)=>{setView(v);setMobile(false);setNotice(false);};
  return <div className="shell">
    {mobile&&<button className="scrim" aria-label="Close menu" onClick={()=>setMobile(false)}/>}
    <aside className={mobile?"sidebar open":"sidebar"}>
      <div className="brand"><div className="brand-icon">M</div><div><b>MEID</b><small>MALAWI ECONOMIC INTELLIGENCE</small></div><button className="close-mobile" onClick={()=>setMobile(false)} aria-label="Close navigation"><X/></button></div>
      <div className="nav-caption">WORKSPACE</div>
      <nav>{nav.map(({label,icon:Icon})=><button key={label} className={view===label?"nav-link selected":"nav-link"} onClick={()=>selectView(label)}><Icon size={17}/><span>{label}</span>{view===label&&<i/>}</button>)}</nav>
      <div className="side-rule"/>
      <div className="nav-caption">COUNTRY PROFILE</div>
      <div className="country"><span className="flag"><i/><i/><i/></span><b>Malawi</b><span className="country-code">MWI</span></div>
      <div className="sidebar-bottom"><div className="integrity"><ShieldCheck size={18}/><div><b>Data integrity first</b><span>Every published figure is traceable to its source.</span></div></div><button className="nav-link help-link" onClick={()=>selectView("Help & documentation")}><CircleHelp size={17}/>Help & documentation</button><div className="profile"><div className="avatar">ME</div><div><b>MEID Research</b><span>Public workspace</span></div></div></div>
    </aside>
    <main className="main">
      <header className="topbar"><div className="crumb"><button className="mobile-menu" onClick={()=>setMobile(true)} aria-label="Open menu"><Menu/></button><span>Malawi</span><i>/</i><b>{view}</b></div><div className="top-actions"><label className="search"><Search size={16}/><input value={query} onChange={e=>{setQuery(e.target.value);if(view==="Overview")setView("Economic indicators");}} placeholder="Search indicators" aria-label="Search indicators"/><kbd>⌘ K</kbd></label><div className="notice-wrap"><button className="notice-button" onClick={()=>setNotice(!notice)} aria-label="Notifications"><Bell size={17}/><i/></button>{notice&&<div className="notice-pop"><b>Platform notifications</b><p>No new publication alerts.</p><span>Alerts will appear when approved datasets are updated.</span></div>}</div><span className="top-divider"/><span className="language"><Globe2 size={15}/> EN</span></div></header>
      <div className="content">
        <div className="heading"><div><div className="eyebrow"><span/> NATIONAL ECONOMIC OVERVIEW</div><h1>{view==="Overview"?"Malawi Economic Intelligence":view}</h1><p>{view==="Overview"?"A clear view of Malawi's economy, backed by verified data.":view==="Economic indicators"?"Explore approved indicators and their publication status.":view==="Data explorer"?"Search and export source-traceable economic observations.":view==="Sources & methodology"?"Understand where data comes from and how it is reviewed.":view==="Reports"?"Download the currently available public data and status reports.":"How MEID publishes, validates and presents economic information."}</p></div><div className="heading-actions"><button className="btn-secondary" onClick={()=>void refresh()} disabled={loading}><RefreshCw size={15} className={loading?"spin":""}/>{loading?"Refreshing":"Refresh data"}</button><button className="btn-primary" onClick={view==="Reports"?exportStatus:exportCsv}><Download size={15}/>{view==="Reports"?"Export status":"Export data"}</button></div></div>
        {data.error&&<div className="api-error"><CircleHelp size={16}/><span>{data.error}</span><button onClick={()=>void refresh()}>Retry</button></div>}
        {view==="Overview"&&<>
          <div className="publication"><div className="pub-icon"><ShieldCheck size={19}/></div><div><b>Verified data publication is in progress</b><p>Our source feeds are being reviewed for reuse and redistribution. Public figures will appear once those checks are complete.</p></div><span className="review-tag"><i/> SOURCE REVIEW</span></div>
          <section className="block"><div className="section-title"><div><h2>Economic snapshot</h2><p>Latest approved observations across key indicators</p></div><span className="time-label"><CalendarDays size={14}/> Latest available</span></div>
            <div className="metrics"><Metric title="Inflation" icon={TrendingUp} observation={latest(["inflation","consumer price","cpi"])} source="NSO consumer price index"/><Metric title="Exchange rate" icon={Wallet} observation={latest(["exchange rate","mwk","usd"])} source="RBM official rates"/><Metric title="Trade balance" icon={ArrowDownRight} observation={latest(["trade balance"])} source="NSO merchandise trade"/><Metric title="Agriculture" icon={Sprout} observation={latest(["agriculture","crop"])} source="Agriculture indicators"/></div>
          </section>
          <section className="primary-grid">
            <article className="panel trend-panel"><div className="panel-title"><div><h3>Economic performance</h3><p>{activeSeries?.indicator_name||"Historical trend analysis"}</p></div><span className="time-label">All available history</span></div><div className="legend"><span><i/>Verified observations</span><span>Source: approved publishers</span></div><Trend items={trend}/><div className="panel-foot"><ShieldCheck size={14}/> Source frequency is preserved. No synthetic daily values.</div></article>
            <article className="panel coverage"><div className="panel-title"><div><h3>Malawi economy at a glance</h3><p>Public data coverage</p></div><Globe2 size={17}/></div><div className="coverage-main"><b>{data.observations.length.toLocaleString("en-US")}</b><span>published observations</span></div><div className="coverage-row"><span><i className="dot amber"/>Indicators</span><b>{data.indicators.length}</b></div><div className="coverage-row"><span><i className="dot blue"/>Data series</span><b>{data.series.length}</b></div><div className="coverage-row"><span><i className="dot green"/>Public sources</span><b>{data.sources.length}</b></div><div className="coverage-note"><Clock3 size={14}/> Coverage grows as data is approved.</div></article>
          </section>
          <section className="secondary-grid">
            <article className="panel"><div className="panel-title"><div><h3>Source registry</h3><p>Official publishers in the MEID pipeline</p></div><button className="inline-action" onClick={()=>selectView("Sources & methodology")}>View sources <ChevronRight size={14}/></button></div><div className="source-list">{sourceRows.map(([name,detail,category])=><div className="source-item" key={name+detail}><div className="source-symbol"><Database size={16}/></div><div><b>{name}</b><span>{detail}</span></div><em>Under review</em></div>)}</div><div className="small-note"><ShieldCheck size={14}/> Under-review sources are not published through the public API.</div></article>
            <article className="panel"><div className="panel-title"><div><h3>Platform status</h3><p>API and database connectivity</p></div><span className={data.health?.status==="ok"?"health healthy":"health"}><i/>{data.health?.status==="ok"?"Operational":loading?"Checking":"Not confirmed"}</span></div><div className="service"><span><Activity size={15}/>MEID API</span><b>{data.health?.status==="ok"?"Connected":"Not confirmed"}</b></div><div className="service"><span><Database size={15}/>Neon database</span><b>{data.health?.database==="connected"?"Connected":"Not confirmed"}</b></div><div className="service"><span><ShieldCheck size={15}/>Publication gate</span><b className="gold">Active</b></div><div className="last-check"><Clock3 size={14}/>Last checked {checked?checked.toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"}):"—"}</div><button className="inline-action" onClick={()=>void refresh()}>Check services <ArrowUpRight size={14}/></button></article>
          </section>
        </>}
        {view==="Economic indicators"&&<section className="panel full-panel"><div className="panel-title"><div><h3>Indicator catalogue</h3><p>{data.indicators.length} indicators currently approved for public access</p></div><span className="review-tag"><i/> PUBLICATION CONTROL</span></div>{data.indicators.length?<div className="table-scroll"><table><thead><tr><th>Indicator</th><th>Category</th><th>Unit</th><th>Code</th></tr></thead><tbody>{filteredIndicators.map(i=><tr key={i.id}><td><b>{i.name}</b><small>{i.description}</small></td><td>{i.category}</td><td>{i.unit}</td><td>{i.code}</td></tr>)}</tbody></table></div>:<EmptyState title="No indicators are publicly approved yet" body="The research database contains a catalogue, but the public API only exposes indicators after their source and reuse conditions are approved."/>}</section>}
        {view==="Data explorer"&&<section className="panel full-panel"><div className="panel-title"><div><h3>Observation explorer</h3><p>Search, inspect and export published observations</p></div><button className="btn-secondary" onClick={exportCsv}><Download size={14}/>Download CSV</button></div><div className="filter-bar"><label><Search size={15}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Filter by indicator, code or category"/></label><select value={selected} onChange={e=>setSelected(e.target.value)}><option value="">All indicators</option>{data.indicators.map(i=><option key={i.id} value={i.code}>{i.name}</option>)}</select></div>{data.observations.length?<div className="table-scroll"><table><thead><tr><th>Indicator</th><th>Value</th><th>Frequency</th><th>Period</th><th>Source</th></tr></thead><tbody>{data.observations.filter(o=>`${o.indicator_name} ${o.indicator_code}`.toLowerCase().includes(query.toLowerCase())&&(!selected||o.indicator_code===selected)).map(o=><tr key={o.id}><td><b>{o.indicator_name}</b><small>{o.indicator_code}</small></td><td>{number(o.value,o.unit)}</td><td>{frequency(o.frequency)}</td><td>{date(o.period_start)} – {date(o.period_end)}</td><td>{o.source_name}</td></tr>)}</tbody></table></div>:<EmptyState title="No public observations available" body="This is an intentional publication gate, not a loading failure. Data will appear here after source permissions are approved."/>}</section>}
        {view==="Sources & methodology"&&<section className="panel full-panel"><div className="panel-title"><div><h3>Official source registry</h3><p>Publishers feeding the national economic intelligence pipeline</p></div><span className="review-tag"><i/> 4 SOURCES UNDER REVIEW</span></div><div className="registry-grid">{sourceRows.map(([name,detail,category])=><article className="registry-card" key={name+detail}><div className="source-symbol"><Database size={18}/></div><span className="status-review">Under review</span><h4>{name}</h4><p>{detail}</p><small>{category}</small></article>)}</div><div className="method-note"><ShieldCheck size={18}/><div><b>Publication and data-quality policy</b><p>Each dataset is checked for publisher authority, reuse and redistribution terms, source frequency, observation period, units, revisions and retrieval history. Provisional or delayed observations are labelled. Data is not published until the source review is complete.</p></div></div></section>}
        {view==="Reports"&&<section className="report-grid"><article className="panel report-card"><div className="report-icon"><FileText/></div><h3>Public observations export</h3><p>Download all currently approved observations as a CSV file. The file contains headers even when no observations have been approved yet.</p><button className="btn-primary" onClick={exportCsv}><Download size={15}/>Download observations CSV</button></article><article className="panel report-card"><div className="report-icon"><BarChart3/></div><h3>Data availability report</h3><p>Export a compact report with API health, database connectivity, public catalogue counts and publication status.</p><button className="btn-primary" onClick={exportStatus}><Download size={15}/>Download status report</button></article></section>}
        {view==="Help & documentation"&&<section className="panel full-panel"><h3>Using the MEID dashboard</h3><div className="help-list"><div><b>Where do the figures come from?</b><p>MEID uses official publisher feeds and documented international datasets. Every released observation retains its source and reference period.</p></div><div><b>Why are some values unavailable?</b><p>Data remains hidden until source authority and redistribution conditions are reviewed. An unavailable value is not a zero.</p></div><div><b>How often is data updated?</b><p>Updates follow each publisher's original release frequency. Monthly or annual data is never converted into invented daily values.</p></div><div><b>Can I download the data?</b><p>Use Reports or Data explorer to export approved public observations and data-availability information.</p></div></div></section>}
        <footer className="footer"><span>© 2026 Malawi Economic Intelligence Dashboard</span><span><i/> Built on verified sources <i/> Methodology-led research</span></footer>
      </div>
    </main>
  </div>;
}
export default function App(){return <ErrorBoundary><AppView/></ErrorBoundary>;}

function EmptyState({title,body}:{title:string;body:string}){return <div className="empty-state"><div><ShieldCheck size={24}/></div><h3>{title}</h3><p>{body}</p></div>}
