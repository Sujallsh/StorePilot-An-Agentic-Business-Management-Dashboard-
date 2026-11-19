import { useEffect, useMemo, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  BarChart3,
  Bot,
  Boxes,
  CircleDollarSign,
  Download,
  Ellipsis,
  LayoutDashboard,
  LoaderCircle,
  Menu,
  PackageSearch,
  Send,
  ShoppingBag,
  Sparkles,
  Target,
  TrendingUp,
  Upload,
  X,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

const API_URL = globalThis.STOREPILOT_API_URL || 'http://localhost:8000'

const navigation = [
  { label: 'Overview', icon: LayoutDashboard, active: true },
  { label: 'Loss analysis', icon: CircleDollarSign },
  { label: 'Products', icon: ShoppingBag },
  { label: 'Inventory', icon: Boxes },
  { label: 'AI manager', icon: Bot },
]

const metricIcons = [TrendingUp, CircleDollarSign, Target, BarChart3]
const pieColors = ['#5b6cff', '#ff9d5c', '#34b89a', '#f0657a']

function formatMoney(value) {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(value)
}

function formatShortDate(value) {
  return new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' }).format(new Date(`${value}T00:00:00`))
}

function Sidebar({ open, onClose }) {
  return (
    <>
      {open && <button className="sidebar-backdrop" aria-label="Close navigation" onClick={onClose} />}
      <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
        <div className="brand-row">
          <div className="brand-mark"><TrendingUp size={20} strokeWidth={2.5} /></div>
          <div>
            <strong>StorePilot</strong>
            <span>Business intelligence</span>
          </div>
          <button className="icon-button sidebar-close" onClick={onClose} aria-label="Close navigation"><X size={19} /></button>
        </div>

        <nav className="navigation" aria-label="Main navigation">
          <p className="nav-label">Workspace</p>
          {navigation.map(({ label, icon: Icon, active }) => (
            <button key={label} className={`nav-item ${active ? 'active' : ''}`}>
              <Icon size={18} />
              <span>{label}</span>
              {label === 'Loss analysis' && <span className="nav-alert">3</span>}
            </button>
          ))}
        </nav>

        <div className="sidebar-card">
          <Sparkles size={20} />
          <strong>Store health</strong>
          <span>3 issues need your attention this month.</span>
          <button>Review insights</button>
        </div>

        <div className="profile-row">
          <div className="avatar">AS</div>
          <div><strong>Alex's Store</strong><span>Owner workspace</span></div>
        </div>
      </aside>
    </>
  )
}

function MetricCard({ metric, index }) {
  const Icon = metricIcons[index]
  const positive = metric.trend === 'up'
  const expenseMetric = metric.label === 'Total expenses'
  const goodTrend = expenseMetric ? !positive : positive
  const TrendIcon = positive ? ArrowUpRight : ArrowDownRight

  return (
    <article className="metric-card">
      <div className={`metric-icon metric-${index}`}><Icon size={19} /></div>
      <div className="metric-copy">
        <span>{metric.label}</span>
        <strong>{metric.formatted}</strong>
      </div>
      {metric.change_percent !== null && (
        <div className={`metric-change ${goodTrend ? 'positive' : 'negative'}`}>
          <TrendIcon size={14} /> {Math.abs(metric.change_percent)}%
        </div>
      )}
    </article>
  )
}

function InsightCard({ insight, rank }) {
  return (
    <article className="insight-card">
      <div className="insight-rank">{String(rank).padStart(2, '0')}</div>
      <div className="insight-content">
        <div className="insight-heading">
          <span className={`severity ${insight.severity}`}>{insight.severity} priority</span>
          <span className="impact">{formatMoney(insight.impact)} impact</span>
        </div>
        <h3>{insight.title}</h3>
        <p>{insight.explanation}</p>
        <div className="recommendation"><Sparkles size={15} /><span>{insight.recommendation}</span></div>
      </div>
      <button className="icon-button" aria-label={`More details about ${insight.title}`}><Ellipsis size={19} /></button>
    </article>
  )
}

function ManagerPanel({ open, onClose, dashboard }) {
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: `I have reviewed the ${dashboard?.period || 'current'} business data. Ask me about profit, products or where the store is losing money.`,
      evidence: [],
    },
  ])
  const [sending, setSending] = useState(false)
  const [suggestions, setSuggestions] = useState([
    'Why did profit change?',
    'Which product is weakest?',
  ])
  const [activeModel, setActiveModel] = useState('Business data connected')
  const messagesEndRef = useRef(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, sending])

  async function ask(questionText) {
    const cleanQuestion = questionText.trim()
    if (!cleanQuestion || sending) return
    setMessages((current) => [...current, { role: 'user', text: cleanQuestion }])
    setQuestion('')
    setSending(true)
    try {
      const response = await fetch(`${API_URL}/api/manager/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: cleanQuestion }),
      })
      if (!response.ok) throw new Error('Unable to reach StorePilot')
      const result = await response.json()
      setMessages((current) => [...current, {
        role: 'assistant',
        text: result.answer,
        evidence: result.evidence,
        mode: result.mode,
        model: result.model,
        warning: result.warning,
      }])
      if (result.suggested_questions?.length) setSuggestions(result.suggested_questions.slice(0, 3))
      setActiveModel(result.mode === 'openrouter' && result.model ? result.model : 'Local business analysis')
    } catch (error) {
      setMessages((current) => [...current, { role: 'assistant', text: 'I could not reach the analysis service. Check that the StorePilot API is running.', evidence: [] }])
    } finally {
      setSending(false)
    }
  }

  return (
    <aside className={`manager-panel ${open ? 'manager-open' : ''}`} aria-label="StorePilot AI manager">
      <div className="manager-header">
        <div className="manager-avatar"><Bot size={20} /></div>
        <div><strong>StorePilot Manager</strong><span><i /> {activeModel}</span></div>
        <button className="icon-button" onClick={onClose} aria-label="Close AI manager"><X size={19} /></button>
      </div>
      <div className="messages">
        {messages.map((message, index) => (
          <div key={`${message.role}-${index}`} className={`message ${message.role}`}>
            <p>{message.text}</p>
            {message.mode && (
              <span className={`response-mode ${message.mode}`}>
                {message.mode === 'openrouter' ? `OpenRouter AI · ${message.model}` : 'Local analysis'}
              </span>
            )}
            {message.warning && <div className="manager-warning"><AlertTriangle size={14} />{message.warning}</div>}
            {message.evidence?.length > 0 && (
              <div className="evidence-list">
                {message.evidence.map((item) => <span key={item.label}><b>{item.label}</b>{item.value}</span>)}
              </div>
            )}
          </div>
        ))}
        {sending && <div className="message assistant typing"><LoaderCircle size={17} className="spin" /> Investigating your data…</div>}
        <div ref={messagesEndRef} />
      </div>
      <div className="suggestions">
        {suggestions.map((text) => (
          <button key={text} onClick={() => ask(text)}>{text}</button>
        ))}
      </div>
      <form className="manager-input" onSubmit={(event) => { event.preventDefault(); ask(question) }}>
        <input value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Ask about your business…" />
        <button type="submit" disabled={!question.trim() || sending} aria-label="Send question"><Send size={18} /></button>
      </form>
    </aside>
  )
}

function App() {
  const [dashboard, setDashboard] = useState(null)
  const [error, setError] = useState('')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [managerOpen, setManagerOpen] = useState(false)

  useEffect(() => {
    fetch(`${API_URL}/api/dashboard`)
      .then((response) => {
        if (!response.ok) throw new Error('Dashboard API unavailable')
        return response.json()
      })
      .then(setDashboard)
      .catch((caught) => setError(caught.message))
  }, [])

  const currentSeries = useMemo(() => {
    if (!dashboard) return []
    return dashboard.revenue_series.filter((point) => point.date.startsWith('2026-11'))
  }, [dashboard])

  if (error) {
    return (
      <main className="status-screen">
        <div className="status-icon"><AlertTriangle size={28} /></div>
        <h1>StorePilot API is offline</h1>
        <p>Start the backend on port 8000, then refresh this page.</p>
        <code>uvicorn app.main:app --reload</code>
      </main>
    )
  }

  if (!dashboard) {
    return <main className="status-screen"><LoaderCircle size={30} className="spin" /><h1>Preparing your business briefing</h1></main>
  }

  return (
    <div className="app-shell">
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <main className="main-content">
        <header className="topbar">
          <button className="icon-button mobile-menu" onClick={() => setSidebarOpen(true)} aria-label="Open navigation"><Menu size={20} /></button>
          <div className="topbar-copy">
            <span>Business overview</span>
            <h1>Good morning, Alex</h1>
          </div>
          <div className="topbar-actions">
            <button className="secondary-button"><Upload size={17} /> Import data</button>
            <button className="primary-button" onClick={() => setManagerOpen(true)}><Sparkles size={17} /> Ask StorePilot</button>
          </div>
        </header>

        <div className="content-wrap">
          <section className="briefing-banner">
            <div>
              <span className="eyebrow"><Sparkles size={14} /> AI business briefing · {dashboard.period}</span>
              <h2>Your sales are growing, but profit is under pressure.</h2>
              <p>StorePilot found {dashboard.insights.length} issues that deserve attention. Marketing and product returns have the largest impact.</p>
            </div>
            <button onClick={() => setManagerOpen(true)}>Discuss with StorePilot</button>
          </section>

          <section className="metric-grid" aria-label="Key performance indicators">
            {dashboard.kpis.map((metric, index) => <MetricCard key={metric.label} metric={metric} index={index} />)}
          </section>

          <section className="chart-grid">
            <article className="panel revenue-panel">
              <div className="panel-heading">
                <div><span>Performance</span><h2>Revenue trend</h2></div>
                <button className="text-button">This month</button>
              </div>
              <div className="chart-area">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={currentSeries} margin={{ top: 15, right: 8, left: -18, bottom: 0 }}>
                    <defs>
                      <linearGradient id="revenueGradient" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="#5b6cff" stopOpacity={0.3} />
                        <stop offset="100%" stopColor="#5b6cff" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid vertical={false} stroke="#e9ebf3" strokeDasharray="4 4" />
                    <XAxis dataKey="date" tickFormatter={formatShortDate} axisLine={false} tickLine={false} tick={{ fill: '#8c91a4', fontSize: 12 }} />
                    <YAxis tickFormatter={(value) => `$${value}`} axisLine={false} tickLine={false} tick={{ fill: '#8c91a4', fontSize: 12 }} />
                    <Tooltip formatter={(value) => [formatMoney(value), 'Revenue']} labelFormatter={formatShortDate} contentStyle={{ border: 'none', borderRadius: 12, boxShadow: '0 12px 35px rgba(24, 29, 55, .14)' }} />
                    <Area type="monotone" dataKey="revenue" stroke="#5b6cff" strokeWidth={3} fill="url(#revenueGradient)" activeDot={{ r: 5, fill: '#5b6cff', stroke: '#fff', strokeWidth: 3 }} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </article>

            <article className="panel expense-panel">
              <div className="panel-heading"><div><span>Cost structure</span><h2>Expense breakdown</h2></div></div>
              <div className="expense-content">
                <div className="donut-wrap">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={dashboard.expense_breakdown.map((item, index) => ({ ...item, fill: pieColors[index] }))}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={55}
                        outerRadius={76}
                        paddingAngle={4}
                        stroke="none"
                      />
                      <Tooltip formatter={(value) => formatMoney(value)} />
                    </PieChart>
                  </ResponsiveContainer>
                  <div><strong>{formatMoney(dashboard.expense_breakdown.reduce((total, item) => total + item.value, 0))}</strong><span>Total</span></div>
                </div>
                <div className="legend">
                  {dashboard.expense_breakdown.map((item, index) => (
                    <div key={item.name}><i style={{ background: pieColors[index] }} /><span>{item.name}</span><strong>{formatMoney(item.value)}</strong></div>
                  ))}
                </div>
              </div>
            </article>
          </section>

          <section className="lower-grid">
            <article className="panel insights-panel">
              <div className="panel-heading">
                <div><span>Loss detector</span><h2>What needs attention</h2></div>
                <button className="text-button">View all</button>
              </div>
              <div className="insights-list">
                {dashboard.insights.slice(0, 3).map((insight, index) => <InsightCard key={insight.id} insight={insight} rank={index + 1} />)}
              </div>
            </article>

            <article className="panel products-panel">
              <div className="panel-heading">
                <div><span>Catalog</span><h2>Product performance</h2></div>
                <button className="icon-button" aria-label="Download product report"><Download size={18} /></button>
              </div>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Product</th><th>Revenue</th><th>Margin</th><th>Stock</th></tr></thead>
                  <tbody>
                    {dashboard.products.slice(0, 5).map((product) => (
                      <tr key={product.product}>
                        <td><span className="product-icon"><PackageSearch size={16} /></span><div><strong>{product.product}</strong><small>{product.units_sold} sold</small></div></td>
                        <td>{formatMoney(product.revenue)}</td>
                        <td><span className={`margin-pill ${product.margin_percent < 15 ? 'weak' : ''}`}>{product.margin_percent}%</span></td>
                        <td>{product.stock}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </article>
          </section>
        </div>
      </main>
      <button className="floating-manager" onClick={() => setManagerOpen(true)} aria-label="Open StorePilot AI manager"><Bot size={21} /></button>
      {managerOpen && <button className="manager-backdrop" onClick={() => setManagerOpen(false)} aria-label="Close AI manager" />}
      <ManagerPanel open={managerOpen} onClose={() => setManagerOpen(false)} dashboard={dashboard} />
    </div>
  )
}

export default App

