import { useEffect, useState } from 'react'
import { Activity, Boxes, Building2, ChevronDown, CircleHelp, Database, GitBranch, LayoutDashboard, Menu, Settings2, ShieldCheck, Smartphone, Users, X } from 'lucide-react'
import { getDatasetSummary, type DatasetSummary } from '../features/datasets/api'

const nav = [
  { label: 'Overview', icon: LayoutDashboard, active: true },
  { label: 'Companies', icon: Building2 },
  { label: 'Employees', icon: Users },
  { label: 'Job postings', icon: Activity },
  { label: 'Web technologies', icon: Boxes },
  { label: 'Mobile apps', icon: Smartphone },
  { label: 'Repositories', icon: GitBranch },
]

const labels: Record<string, { icon: typeof Building2; description: string }> = {
  companies: { icon: Building2, description: 'Stable company profiles' },
  employees: { icon: Users, description: 'Synthetic people records' },
  job_postings: { icon: Activity, description: 'Open role signals' },
  website_technologies: { icon: Boxes, description: 'Detected web stack' },
  mobile_apps: { icon: Smartphone, description: 'Store listings' },
  developer_repositories: { icon: GitBranch, description: 'Public code signals' },
}

export default function App() {
  const [summary, setSummary] = useState<DatasetSummary[]>([])
  const [apiState, setApiState] = useState<'loading' | 'connected' | 'offline'>('loading')
  const [menuOpen, setMenuOpen] = useState(false)

  useEffect(() => {
    getDatasetSummary().then((rows) => { setSummary(rows); setApiState('connected') }).catch(() => setApiState('offline'))
  }, [])

  return <div className="shell">
    <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
      <div className="brand"><span className="brand-mark"><ShieldCheck size={20} strokeWidth={2.4} /></span><span>CrawlGuard</span><button className="close-menu" onClick={() => setMenuOpen(false)} aria-label="Close menu"><X size={18} /></button></div>
      <div className="workspace"><span className="workspace-icon">N</span><span className="workspace-name">Northstar workspace</span><ChevronDown size={15} /></div>
      <div className="nav-caption">WORKSPACE</div>
      <nav>{nav.map((item) => <button className={`nav-item ${item.active ? 'active' : ''}`} key={item.label}><item.icon size={17} /><span>{item.label}</span>{item.active && <span className="nav-dot" />}</button>)}</nav>
      <div className="sidebar-bottom"><button className="nav-item"><Settings2 size={17} /><span>Settings</span></button><button className="nav-item"><CircleHelp size={17} /><span>Help & docs</span></button><div className="user-card"><div className="avatar">JD</div><div className="user-info"><strong>Jordan Davis</strong><span>Workspace admin</span></div><ChevronDown size={15} /></div></div>
    </aside>
    {menuOpen && <button className="scrim" aria-label="Close navigation" onClick={() => setMenuOpen(false)} />}
    <main className="main">
      <header className="topbar"><button className="menu-toggle" onClick={() => setMenuOpen(true)} aria-label="Open menu"><Menu size={20} /></button><div className="breadcrumb">Workspace <span>/</span> <strong>Overview</strong></div><div className="topbar-right"><span className={`api-pill ${apiState}`}><i />{apiState === 'connected' ? 'API connected' : apiState === 'offline' ? 'API unavailable' : 'Connecting'}</span><div className="top-avatar">JD</div></div></header>
      <div className="content"><div className="page-heading"><div><div className="eyebrow">PHASE A · DEVELOPMENT ENVIRONMENT</div><h1>Data overview</h1><p>A clear view of your synthetic data coverage and pipeline health.</p></div><button className="range-button">Last 30 days <ChevronDown size={15} /></button></div>
        <section className="welcome-card"><div className="welcome-icon"><ShieldCheck size={22} /></div><div className="welcome-copy"><h2>Your data foundation is ready</h2><p>Explore six connected datasets built around stable company IDs. This dashboard is currently showing synthetic development data.</p></div><div className="welcome-status"><span className="status-orb" />Phase A foundation</div></section>
        <div className="section-heading"><div><h2>Dataset coverage</h2><p>Records available across your connected datasets</p></div><button className="text-button"><Database size={15} /> View data model</button></div>
        <section className="dataset-grid">{(summary.length ? summary : Object.keys(labels).map((name) => ({ name, label: labels[name] ? name.replaceAll('_', ' ') : name, count: 0 }))).map((dataset) => { const meta = labels[dataset.name]; const Icon = meta?.icon ?? Database; return <article className="dataset-card" key={dataset.name}><div className="card-top"><span className="dataset-icon"><Icon size={18} /></span><span className="healthy-tag"><i /> Healthy</span></div><div className="dataset-count">{dataset.count.toLocaleString()}</div><h3>{meta ? dataset.label : dataset.name}</h3><p>{meta?.description ?? 'Connected dataset'}</p><div className="card-footer"><span>Linked by company ID</span><span className="arrow">↗</span></div></article> })}</section>
        <div className="lower-grid"><section className="panel activity-panel"><div className="panel-heading"><div><h2>Pipeline activity</h2><p>Recent ingestion and validation signals</p></div><span className="subtle-badge">Coming soon</span></div><div className="empty-state"><div className="empty-icon"><Activity size={19} /></div><strong>No pipeline activity yet</strong><span>Ingestion monitoring will appear here as batches arrive.</span></div></section><section className="panel health-panel"><div className="panel-heading"><div><h2>System health</h2><p>Core service availability</p></div><span className="live-tag"><i /> Live</span></div><div className="health-row"><span className="health-symbol"><Activity size={16} /></span><div><strong>API service</strong><span>Health endpoint</span></div><b className={apiState}>{apiState === 'connected' ? 'Operational' : apiState === 'offline' ? 'Unavailable' : 'Checking'}</b></div><div className="health-row"><span className="health-symbol"><Database size={16} /></span><div><strong>Dataset store</strong><span>Database connection</span></div><b className={apiState}>{apiState === 'connected' ? 'Connected' : apiState === 'offline' ? 'Unknown' : 'Checking'}</b></div></section></div>
        <footer>All records shown are synthetic and intended for prototype development. CrawlGuard is an independent project with no affiliation to MixRank.</footer>
      </div>
    </main>
  </div>
}
