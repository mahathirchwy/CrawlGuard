import { useCallback, useEffect, useState } from 'react'
import {
  Activity, AlertTriangle, Boxes, Building2, Check, ChevronDown, CircleHelp, Clock3,
  Database, GitBranch, Gauge, LayoutDashboard, Menu, Play, RotateCcw, Settings2,
  ShieldCheck, Smartphone, Sparkles, Users, X,
} from 'lucide-react'
import {
  getDashboardMetrics, recoverGuidedDemo, replayBatch, runBenchmark, runGuidedDemo,
  type Batch, type DashboardMetrics,
} from '../features/datasets/api'

const nav = [
  { label: 'Overview', icon: LayoutDashboard, active: true },
  { label: 'Companies', icon: Building2 }, { label: 'Employees', icon: Users },
  { label: 'Job postings', icon: Activity }, { label: 'Web technologies', icon: Boxes },
  { label: 'Mobile apps', icon: Smartphone }, { label: 'Repositories', icon: GitBranch },
]

const datasetMeta: Record<string, { icon: typeof Building2; hint: string }> = {
  companies: { icon: Building2, hint: 'Stable company profiles' },
  employees: { icon: Users, hint: 'Synthetic people records' },
  job_postings: { icon: Activity, hint: 'Role and hiring signals' },
  website_technologies: { icon: Boxes, hint: 'Detected web stack' },
  mobile_apps: { icon: Smartphone, hint: 'Synthetic store listings' },
  developer_repositories: { icon: GitBranch, hint: 'Synthetic code signals' },
}

const number = (value: number) => new Intl.NumberFormat().format(value)
const dateTime = (value: string | null) => value ? new Date(value).toLocaleString() : '—'

export default function App() {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null)
  const [apiState, setApiState] = useState<'loading' | 'connected' | 'offline'>('loading')
  const [menuOpen, setMenuOpen] = useState(false)
  const [working, setWorking] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [benchmarkSize, setBenchmarkSize] = useState(100)

  const refresh = useCallback(async () => {
    try {
      setMetrics(await getDashboardMetrics())
      setApiState('connected')
    } catch {
      setApiState('offline')
    }
  }, [])

  useEffect(() => {
    void refresh()
    const timer = window.setInterval(() => void refresh(), 15000)
    return () => window.clearInterval(timer)
  }, [refresh])

  const perform = async (task: () => Promise<string>) => {
    setWorking(true)
    setError('')
    setNotice('')
    try {
      setNotice(await task())
      await refresh()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Request failed.')
    } finally {
      setWorking(false)
    }
  }

  const handleDemo = () => perform(async () => {
    const result = await runGuidedDemo()
    return `Guided run saved ${result.batches.reduce((sum, batch) => sum + batch.inserted_count, 0)} new records and injected validation defects.`
  })
  const handleRecovery = () => perform(async () => {
    const batch = await recoverGuidedDemo()
    return `Recovery replay ${batch.id.slice(0, 8)} completed: ${batch.inserted_count} inserted, ${batch.duplicate_count} duplicate, ${batch.rejected_count} rejected.`
  })
  const handleBenchmark = () => perform(async () => {
    const result = await runBenchmark(benchmarkSize)
    return `Measured ${number(result.total_records)} records in ${result.elapsed_ms.toFixed(1)} ms (${number(Math.round(result.records_per_second))} records/sec).`
  })
  const handleReplay = (batch: Batch) => perform(async () => {
    const replay = await replayBatch(batch.id)
    return `Replay ${replay.status}: ${replay.inserted_count} inserted, ${replay.duplicate_count} duplicate, ${replay.rejected_count} rejected.`
  })

  const totalRecords = metrics?.total_records ?? 0
  const latestBenchmark = metrics?.benchmarks[0]

  return <div className="shell">
    <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
      <div className="brand"><span className="brand-mark"><ShieldCheck size={20} strokeWidth={2.4} /></span><span>CrawlGuard</span><button className="close-menu" onClick={() => setMenuOpen(false)} aria-label="Close menu"><X size={18} /></button></div>
      <div className="workspace"><span className="workspace-icon">CG</span><span className="workspace-name">Synthetic workspace</span><ChevronDown size={15} /></div>
      <div className="nav-caption">WORKSPACE</div>
      <nav>{nav.map((item) => <button className={`nav-item ${item.active ? 'active' : ''}`} key={item.label}><item.icon size={17} /><span>{item.label}</span>{item.active && <span className="nav-dot" />}</button>)}</nav>
      <div className="sidebar-bottom"><button className="nav-item"><Settings2 size={17} /><span>Settings</span></button><button className="nav-item"><CircleHelp size={17} /><span>API docs</span></button><div className="user-card"><div className="avatar">CG</div><div className="user-info"><strong>Local prototype</strong><span>Development workspace</span></div><Database size={15} /></div></div>
    </aside>
    {menuOpen && <button className="scrim" aria-label="Close navigation" onClick={() => setMenuOpen(false)} />}
    <main className="main">
      <header className="topbar"><button className="menu-toggle" onClick={() => setMenuOpen(true)} aria-label="Open menu"><Menu size={20} /></button><div className="breadcrumb">Workspace <span>/</span> <strong>Overview</strong></div><div className="topbar-right"><span className={`api-pill ${apiState}`}><i />{apiState === 'connected' ? 'API connected' : apiState === 'offline' ? 'API unavailable' : 'Connecting'}</span><div className="top-avatar">CG</div></div></header>
      <div className="content">
        <div className="page-heading"><div><div className="eyebrow">PIPELINE RELIABILITY · SYNTHETIC ENVIRONMENT</div><h1>Data overview</h1><p>Live ingestion, quality and throughput from your local data store.</p></div><button className="range-button" onClick={() => void refresh()}><RotateCcw size={14} /> Refresh metrics</button></div>

        <section className="welcome-card"><div className="welcome-icon"><ShieldCheck size={22} /></div><div className="welcome-copy"><h2>Your data pipeline is observable</h2><p>Explore six linked synthetic datasets, create ingestion batches, detect data quality issues and replay repaired records.</p></div><div className="welcome-status"><span className="status-orb" />SQLite dev · PostgreSQL ready</div></section>

        {error && <div className="feedback error"><AlertTriangle size={16} /><span>{error}</span><button onClick={() => setError('')} aria-label="Dismiss error"><X size={15} /></button></div>}
        {notice && <div className="feedback success"><Check size={16} /><span>{notice}</span><button onClick={() => setNotice('')} aria-label="Dismiss notice"><X size={15} /></button></div>}

        <section className="metric-grid">
          <article className="metric-card"><span className="metric-icon green"><Database size={17} /></span><div><span>Total records</span><strong>{number(totalRecords)}</strong></div><small>Across six datasets</small></article>
          <article className="metric-card"><span className="metric-icon blue"><Activity size={17} /></span><div><span>Ingestion batches</span><strong>{number(metrics?.total_batches ?? 0)}</strong></div><small>{number(metrics?.successful_batches ?? 0)} completed in last 24h</small></article>
          <article className="metric-card"><span className="metric-icon amber"><AlertTriangle size={17} /></span><div><span>Open incidents</span><strong>{number(metrics?.open_incidents ?? 0)}</strong></div><small>{number(metrics?.failed_batches ?? 0)} partial or failed batches</small></article>
          <article className="metric-card"><span className="metric-icon purple"><Gauge size={17} /></span><div><span>Latest throughput</span><strong>{latestBenchmark ? `${number(Math.round(latestBenchmark.records_per_second))}` : '—'}</strong></div><small>{latestBenchmark ? `records/sec · ${latestBenchmark.elapsed_ms.toFixed(0)} ms elapsed` : 'Run a measured benchmark'}</small></article>
        </section>

        <div className="section-heading"><div><h2>Dataset coverage</h2><p>Persisted records grouped by connected dataset</p></div><span className="section-live"><i /> Live database counts</span></div>
        <section className="dataset-grid">{(metrics?.datasets ?? Object.keys(datasetMeta).map((name) => ({ name, label: name.replace(/_/g, ' '), count: 0 }))).map((dataset) => { const meta = datasetMeta[dataset.name]; const Icon = meta?.icon ?? Database; return <article className="dataset-card" key={dataset.name}><div className="card-top"><span className="dataset-icon"><Icon size={18} /></span><span className="healthy-tag"><i /> Tracked</span></div><div className="dataset-count">{number(dataset.count)}</div><h3>{dataset.label}</h3><p>{meta?.hint ?? 'Linked synthetic dataset'}</p><div className="card-footer"><span>Stable company references</span><span className="arrow">↗</span></div></article> })}</section>

        <div className="section-heading action-heading"><div><h2>Guided demo</h2><p>Generate sample data, detect defects, then replay repaired records.</p></div><span className="demo-tag"><Sparkles size={13} /> Interactive</span></div>
        <section className="demo-panel"><div className="demo-step"><span className="step-num">01</span><div><strong>Generate & inject</strong><p>Ingest six datasets and intentionally add missing, stale and broken-reference records.</p></div><button className="primary-button" onClick={handleDemo} disabled={working}><Play size={14} /> Run guided demo</button></div><div className="demo-step"><span className="step-num">02</span><div><strong>Recover & verify</strong><p>Repair the synthetic defect batch, replay it and resolve its incidents.</p></div><button className="secondary-button" onClick={handleRecovery} disabled={working}><RotateCcw size={14} /> Recover failed batch</button></div><div className="demo-step benchmark-step"><span className="step-num">03</span><div><strong>Measure throughput</strong><p>Run an actual timed write workload against the configured database.</p></div><div className="benchmark-controls"><label><input type="number" min={1} max={5000} value={benchmarkSize} onChange={(event) => setBenchmarkSize(Math.min(5000, Math.max(1, Number(event.target.value))))} /> rows per dataset</label><button className="secondary-button" onClick={handleBenchmark} disabled={working}><Gauge size={14} /> Run benchmark</button></div></div></section>

        <div className="lower-grid">
          <section className="panel activity-panel"><div className="panel-heading"><div><h2>Recent ingestion</h2><p>Batch status, record outcomes and manual replay</p></div><span className="subtle-badge">Last 10</span></div>
            <div className="table-wrap"><table><thead><tr><th>Dataset / source</th><th>Status</th><th>Received</th><th>Inserted</th><th>Rejected</th><th>Started</th><th></th></tr></thead><tbody>{metrics?.recent_batches.length ? metrics.recent_batches.map((batch) => <tr key={batch.id}><td><strong>{batch.dataset_name.replace(/_/g, ' ')}</strong><span>{batch.source}{batch.attempt > 1 ? ` · attempt ${batch.attempt}` : ''}</span></td><td><span className={`status-tag ${batch.status}`}>{batch.status}</span></td><td>{number(batch.records_received)}</td><td>{number(batch.inserted_count + batch.updated_count)}</td><td>{number(batch.rejected_count)}</td><td>{dateTime(batch.started_at)}</td><td>{(batch.status === 'failed' || batch.status === 'partial') && <button className="icon-button" title="Replay original payload" onClick={() => void handleReplay(batch)} disabled={working}><RotateCcw size={14} /></button>}</td></tr>) : <tr><td colSpan={7} className="empty-row">{apiState === 'loading' ? 'Loading batch activity…' : 'No ingestion batches yet. Run the guided demo to get started.'}</td></tr>}</tbody></table></div>
          </section>
          <section className="panel health-panel"><div className="panel-heading"><div><h2>Open validation incidents</h2><p>Detected schema and data quality issues</p></div><span className="incident-count">{number(metrics?.open_incidents ?? 0)} open</span></div>
            <div className="incident-list">{metrics?.incidents.length ? metrics.incidents.slice(0, 8).map((incident) => <div className="incident-row" key={incident.id}><span className={`incident-symbol ${incident.severity}`}><AlertTriangle size={14} /></span><div><strong>{incident.category.replace(/_/g, ' ')}</strong><span>{incident.message}</span><small>{incident.dataset_name.replace(/_/g, ' ')} · {dateTime(incident.created_at)}</small></div></div>) : <div className="empty-state compact"><span className="empty-icon"><Check size={18} /></span><strong>No open incidents</strong><span>Quality checks are clear, or run the demo to inject defects.</span></div>}</div>
          </section>
        </div>

        <section className="panel benchmark-history"><div className="panel-heading"><div><h2>Measured benchmark history</h2><p>Observed write throughput on this database configuration</p></div><span className="subtle-badge"><Clock3 size={12} /> Wall-clock timed</span></div><div className="benchmark-list">{metrics?.benchmarks.length ? metrics.benchmarks.map((run) => <div className="benchmark-row" key={run.id}><span className="benchmark-mark"><Gauge size={15} /></span><div><strong>{number(run.total_records)} records</strong><span>{run.records_per_dataset.toLocaleString()} per dataset · {dateTime(run.created_at)}</span></div><b>{number(Math.round(run.records_per_second))}<small> records/sec</small></b><span className="benchmark-time">{run.elapsed_ms.toFixed(1)} ms</span></div>) : <div className="empty-state compact"><span className="empty-icon"><Gauge size={17} /></span><strong>No benchmark runs yet</strong><span>Measured results will appear here after a run.</span></div>}</div></section>

        <footer>All records are synthetic. SQLite is for local development; validate production behavior against PostgreSQL. CrawlGuard is independent and unaffiliated with MixRank.</footer>
      </div>
    </main>
  </div>
}
