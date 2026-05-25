import { useState, useEffect, useRef, useCallback } from 'react'
import './App.css'

// ─── Constants ────────────────────────────────────────────────────────────────
const KEYWORDS = [
  'Custom',
  'Investors',
  'Content Creators',
  'Video Editors',
  'Bakery Shops',
  'Clinic Owners',
  'Cafe Owners',
  'Digital Marketers',
  'Real Estate Agents',
  'Gym Owners',
  'Wedding Photographers',
  'Interior Designers',
  'CA & Accountants',
  'Coaching Centers',
  'Freelance Developers',
  'Restaurant Owners',
  'Travel Agents',
  'Event Planners',
  'Startup Founders',
  'Influencers',
]

const PLATFORMS = [
  { value: 'google_search',  label: 'Google Search',   icon: '🔍' },
  { value: 'instagram',      label: 'Instagram',        icon: '📸' },
  { value: 'facebook',       label: 'Facebook',         icon: '👥' },
  { value: 'linkedin',       label: 'LinkedIn',         icon: '💼' },
  { value: 'whatsapp_groups',label: 'WhatsApp Groups',  icon: '💬' },
  { value: 'telegram',       label: 'Telegram',         icon: '✈️' },
  { value: 'youtube',        label: 'YouTube',          icon: '▶️' },
  { value: 'twitter',        label: 'Twitter / X',      icon: '🐦' },
  { value: 'olx',            label: 'OLX',              icon: '🏷️' },
  { value: 'indiamart',      label: 'IndiaMart',        icon: '🏭' },
  { value: 'justdial',       label: 'JustDial',         icon: '📞' },
  { value: 'sulekha',        label: 'Sulekha',          icon: '🛠️' },
  { value: 'google_maps',    label: 'Google Maps',      icon: '📍' },
  { value: 'quora',          label: 'Quora',            icon: '❓' },
  { value: 'practo',         label: 'Practo',           icon: '🏥' },
  { value: 'zomato',         label: 'Zomato',           icon: '🍽️' },
  { value: '99acres',        label: '99acres',          icon: '🏠' },
  { value: 'tradeindia',     label: 'TradeIndia',       icon: '📦' },
]

const COLUMNS = [
  { key: 'platform',    label: 'Platform',      width: '110px' },
  { key: 'name',        label: 'Name / Title',  width: '160px' },
  { key: 'mobile',      label: '📱 Mobile',     width: '120px' },
  { key: 'email',       label: '✉️ Email',      width: '180px' },
  { key: 'website',     label: '🌐 Website',    width: '160px' },
  { key: 'social_link', label: '🔗 Social',     width: '140px' },
  { key: 'group_link',  label: '💬 Group/WA',   width: '140px' },
  { key: 'city',        label: '📍 City',       width: '90px'  },
  { key: 'time',        label: '🕐 Time',       width: '80px'  },
]

const ROW_OPTIONS = [25, 50, 100]

// ─── App ──────────────────────────────────────────────────────────────────────
export default function App() {
  // Form state
  const [selectedKeyword, setSelectedKeyword] = useState('')
  const [customKeyword,   setCustomKeyword]   = useState('')
  const [cityInput,       setCityInput]       = useState('')
  const [cityValid,       setCityValid]       = useState(null) // null | true | false
  const [citySuggestions, setCitySuggestions] = useState([])
  const [selectedCity,    setSelectedCity]    = useState('')
  const [platform,        setPlatform]        = useState('google_search')

  // Scraper state
  const [isRunning,   setIsRunning]   = useState(false)
  const [progress,    setProgress]    = useState(0)
  const [statusMsg,   setStatusMsg]   = useState('Ready to hunt leads')
  const [wsConnected, setWsConnected] = useState(false)

  // Data state
  const [rows,     setRows]     = useState([])
  const [maxRows,  setMaxRows]  = useState(25)
  const [totalFound, setTotalFound] = useState(0)

  // Stats
  const [stats, setStats] = useState({ totalSearches: 0, foundToday: 0 })

  // Refs
  const wsRef       = useRef(null)
  const tableRef    = useRef(null)
  const cityTimer   = useRef(null)
  const allRowsRef  = useRef([])

  // ── WebSocket ──────────────────────────────────────────────────
  const connectWS = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return

    const ws = new WebSocket('ws://localhost:8000/ws')
    wsRef.current = ws

    ws.onopen = () => {
      setWsConnected(true)
      setStatusMsg('✅ Backend connected — ready to hunt')
    }

    ws.onmessage = (evt) => {
      const msg = JSON.parse(evt.data)

      if (msg.type === 'data') {
        allRowsRef.current = [msg.row, ...allRowsRef.current]
        setRows([...allRowsRef.current].slice(0, maxRows))
        setTotalFound(msg.total)
        setStats(s => ({ ...s, foundToday: msg.total }))
        // Auto-scroll
        if (tableRef.current) {
          tableRef.current.scrollTop = 0
        }
      } else if (msg.type === 'status') {
        setStatusMsg(msg.message)
        setProgress(msg.progress || 0)
      } else if (msg.type === 'done') {
        setIsRunning(false)
        setProgress(100)
        setStatusMsg(msg.message)
        setStats(s => ({ ...s, totalSearches: s.totalSearches + 1 }))
      } else if (msg.type === 'error') {
        setIsRunning(false)
        setProgress(0)
        setStatusMsg(`❌ ${msg.message}`)
      } else if (msg.type === 'cleared') {
        allRowsRef.current = []
        setRows([])
        setTotalFound(0)
        setStatusMsg('🗑️ Data cleared')
      }
    }

    ws.onclose = () => {
      setWsConnected(false)
      setIsRunning(false)
      setStatusMsg('⚠️ Backend disconnected — retrying...')
      setTimeout(connectWS, 3000)
    }

    ws.onerror = () => {
      setWsConnected(false)
      setStatusMsg('❌ Cannot connect to backend (localhost:8000)')
    }
  }, [maxRows])

  useEffect(() => {
    connectWS()
    return () => wsRef.current?.close()
  }, [])

  // Update visible rows when maxRows changes
  useEffect(() => {
    setRows([...allRowsRef.current].slice(0, maxRows))
  }, [maxRows])

  // ── City validation ───────────────────────────────────────────
  const validateCity = useCallback(async (value) => {
    if (!value || value.length < 2) {
      setCityValid(null)
      setCitySuggestions([])
      return
    }
    try {
      const res = await fetch('http://localhost:8000/validate-city', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: value })
      })
      const data = await res.json()
      setCityValid(data.valid)
      setCitySuggestions(data.suggestions || [])
      if (data.valid && data.matched) {
        setSelectedCity(data.matched)
      }
    } catch {
      // Backend not running — allow any city
      setCityValid(true)
      setSelectedCity(value)
    }
  }, [])

  const handleCityChange = (value) => {
    setCityInput(value)
    clearTimeout(cityTimer.current)
    cityTimer.current = setTimeout(() => validateCity(value), 400)
  }

  const selectSuggestedCity = (city) => {
    setCityInput(city)
    setSelectedCity(city)
    setCityValid(true)
    setCitySuggestions([])
  }

  // ── Actions ───────────────────────────────────────────────────
  const getKeyword = () => selectedKeyword === 'Custom' ? customKeyword : selectedKeyword

  const canStart = wsConnected && getKeyword() && (selectedCity || cityInput) && platform && !isRunning

  const handleStart = () => {
    if (!canStart) return
    const ws = wsRef.current
    if (!ws || ws.readyState !== WebSocket.OPEN) return

    allRowsRef.current = []
    setRows([])
    setTotalFound(0)
    setProgress(2)
    setIsRunning(true)

    ws.send(JSON.stringify({
      action: 'start',
      keyword: getKeyword(),
      city: selectedCity || cityInput,
      platform,
      pages: 3
    }))
  }

  const handleStop = () => {
    wsRef.current?.send(JSON.stringify({ action: 'stop' }))
    setIsRunning(false)
    setProgress(0)
  }

  const handleClear = () => {
    wsRef.current?.send(JSON.stringify({ action: 'clear' }))
  }

  const handleDownloadCSV = () => {
    if (allRowsRef.current.length === 0) return
    const headers = COLUMNS.map(c => c.label.replace(/[^\w\s]/g, '').trim())
    const csvRows = [
      headers.join(','),
      ...allRowsRef.current.map(row =>
        COLUMNS.map(c => `"${(row[c.key] || '').replace(/"/g, '""')}"`).join(',')
      )
    ]
    const blob = new Blob([csvRows.join('\n')], { type: 'text/csv' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `leads_${getKeyword().replace(/\s+/g,'_')}_${cityInput}_${Date.now()}.csv`
    a.click()
    URL.revokeObjectURL(url)
  }

  // ── Progress bar label ─────────────────────────────────────────
  const progressLabel = progress === 0 ? 'Idle' :
    progress < 10  ? '2%' :
    progress < 25  ? '20%' :
    progress < 50  ? '50%' :
    progress < 85  ? '75%' : '100%'

  return (
    <div className="app">
      {/* ── Background decoration ── */}
      <div className="bg-orbs" aria-hidden>
        <div className="orb orb-1" />
        <div className="orb orb-2" />
        <div className="orb orb-3" />
      </div>

      {/* ── Header ── */}
      <header className="header animate-fade-up">
        <div className="header-inner">
          <div className="brand">
            <div className="brand-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
                <circle cx="11" cy="11" r="7" stroke="currentColor" strokeWidth="2.2"/>
                <path d="M16.5 16.5L21 21" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round"/>
                <path d="M8 11h6M11 8v6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"/>
              </svg>
            </div>
            <div>
              <h1 className="brand-name">LeadHunter</h1>
              <p className="brand-sub">Smart Lead Intelligence Platform</p>
            </div>
          </div>

          <div className="header-stats">
            <StatPill icon="🔎" label="Total Searches" value={stats.totalSearches} />
            <StatPill icon="✅" label="Leads Found" value={totalFound} accent />
            <div className={`ws-badge ${wsConnected ? 'connected' : 'disconnected'}`}>
              <span className="ws-dot" />
              {wsConnected ? 'Live' : 'Offline'}
            </div>
          </div>
        </div>

        {/* Progress bar */}
        <div className="progress-bar-wrap">
          <div
            className={`progress-bar-fill ${isRunning ? 'running' : ''}`}
            style={{ width: `${progress}%` }}
          />
          <div className="progress-labels">
            {[2, 20, 50, 75, 100].map(p => (
              <span key={p} className={`progress-mark ${progress >= p ? 'active' : ''}`}>{p}%</span>
            ))}
          </div>
        </div>
      </header>

      {/* ── Main ── */}
      <main className="main">

        {/* ── Control Panel ── */}
        <section className="control-panel animate-fade-up" style={{ animationDelay: '0.1s' }}>
          <div className="panel-header">
            <h2 className="panel-title">
              <span className="panel-title-icon">⚙️</span>
              Search Configuration
            </h2>
            <div className={`status-chip ${isRunning ? 'running' : 'idle'}`}>
              {isRunning && <span className="spin-icon">⟳</span>}
              {statusMsg}
            </div>
          </div>

          <div className="form-grid">
            {/* Keyword */}
            <div className="form-group">
              <label className="form-label">🎯 Target Keyword</label>
              <select
                className="form-select"
                value={selectedKeyword}
                onChange={e => setSelectedKeyword(e.target.value)}
              >
                <option value="">— Select keyword —</option>
                {KEYWORDS.map(k => (
                  <option key={k} value={k}>{k}</option>
                ))}
              </select>
              {selectedKeyword === 'Custom' && (
                <input
                  className="form-input mt-8 animate-fade-in"
                  placeholder="Type your custom keyword..."
                  value={customKeyword}
                  onChange={e => setCustomKeyword(e.target.value)}
                />
              )}
            </div>

            {/* City */}
            <div className="form-group city-group">
              <label className="form-label">📍 City</label>
              <div className="city-input-wrap">
                <input
                  className={`form-input ${cityValid === true ? 'input-valid' : cityValid === false ? 'input-error' : ''}`}
                  placeholder="e.g. Indore, Bhopal, Mumbai..."
                  value={cityInput}
                  onChange={e => handleCityChange(e.target.value)}
                />
                {cityValid === true && <span className="city-status valid">✓</span>}
                {cityValid === false && <span className="city-status error">✗</span>}
              </div>
              {citySuggestions.length > 0 && (
                <div className="city-suggestions animate-fade-in">
                  <p className="suggestions-label">Did you mean?</p>
                  <div className="suggestions-chips">
                    {citySuggestions.map(s => (
                      <button key={s} className="suggestion-chip" onClick={() => selectSuggestedCity(s)}>
                        {s}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Platform */}
            <div className="form-group">
              <label className="form-label">🚀 Platform</label>
              <select
                className="form-select"
                value={platform}
                onChange={e => setPlatform(e.target.value)}
              >
                {PLATFORMS.map(p => (
                  <option key={p.value} value={p.value}>{p.icon} {p.label}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Action Buttons */}
          <div className="actions">
            <button
              className={`btn btn-primary ${!canStart ? 'btn-disabled' : ''}`}
              onClick={handleStart}
              disabled={!canStart}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                <path d="M8 5v14l11-7z"/>
              </svg>
              Start Search
            </button>

            <button
              className={`btn btn-danger ${!isRunning ? 'btn-disabled' : ''}`}
              onClick={handleStop}
              disabled={!isRunning}
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                <rect x="6" y="6" width="12" height="12" rx="1"/>
              </svg>
              Stop
            </button>

            <button
              className="btn btn-ghost"
              onClick={handleClear}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6M14 11v6"/>
              </svg>
              Clear All
            </button>

            <button
              className={`btn btn-success ${allRowsRef.current.length === 0 ? 'btn-disabled' : ''}`}
              onClick={handleDownloadCSV}
              disabled={allRowsRef.current.length === 0}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>
              </svg>
              Download CSV
            </button>
          </div>
        </section>

        {/* ── Data Table ── */}
        <section className="table-section animate-fade-up" style={{ animationDelay: '0.2s' }}>
          <div className="table-header">
            <div className="table-title-group">
              <h2 className="table-title">📊 Live Lead Feed</h2>
              <span className="row-count">
                {rows.length} / {totalFound} leads
              </span>
            </div>
            <div className="table-controls">
              <span className="rows-label">Show rows:</span>
              {ROW_OPTIONS.map(n => (
                <button
                  key={n}
                  className={`row-btn ${maxRows === n ? 'active' : ''}`}
                  onClick={() => setMaxRows(n)}
                >
                  {n}
                </button>
              ))}
            </div>
          </div>

          <div className="table-wrap" ref={tableRef}>
            <table className="data-table">
              <thead>
                <tr>
                  <th className="th-index">#</th>
                  {COLUMNS.map(col => (
                    <th key={col.key} style={{ minWidth: col.width }}>{col.label}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.length === 0 ? (
                  <tr className="empty-row">
                    <td colSpan={COLUMNS.length + 1}>
                      <div className="empty-state">
                        <div className="empty-icon">🎯</div>
                        <p className="empty-title">No leads yet</p>
                        <p className="empty-sub">Configure your search above and hit Start</p>
                      </div>
                    </td>
                  </tr>
                ) : (
                  rows.map((row, i) => (
                    <tr key={i} className="data-row" style={{ animationDelay: `${Math.min(i * 0.03, 0.3)}s` }}>
                      <td className="td-index">{i + 1}</td>
                      {COLUMNS.map(col => (
                        <td key={col.key} className={`td-${col.key}`}>
                          <CellValue col={col.key} value={row[col.key]} />
                        </td>
                      ))}
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {isRunning && (
            <div className="table-live-indicator">
              <span className="live-dot" />
              Live — data arriving in real time
            </div>
          )}
        </section>

      </main>
    </div>
  )
}

// ─── Sub-components ────────────────────────────────────────────────────────────
function StatPill({ icon, label, value, accent }) {
  return (
    <div className={`stat-pill ${accent ? 'accent' : ''}`}>
      <span className="stat-icon">{icon}</span>
      <div>
        <p className="stat-value">{value}</p>
        <p className="stat-label">{label}</p>
      </div>
    </div>
  )
}

function CellValue({ col, value }) {
  if (!value) return <span className="cell-empty">—</span>

  if (col === 'mobile') {
    return (
      <span className="cell-phone">
        <a href={`tel:+91${value}`}>{value}</a>
      </span>
    )
  }

  if (col === 'email') {
    return (
      <span className="cell-email">
        <a href={`mailto:${value}`}>{value}</a>
      </span>
    )
  }

  if (col === 'website' || col === 'social_link' || col === 'group_link') {
    const short = value.length > 28 ? value.slice(0, 28) + '…' : value
    return (
      <a href={value} target="_blank" rel="noreferrer" className="cell-link" title={value}>
        {short}
      </a>
    )
  }

  if (col === 'platform') {
    const match = PLATFORMS.find(p => p.label.toLowerCase() === value.toLowerCase())
    return (
      <span className="cell-platform">
        {match?.icon || '🔍'} {value}
      </span>
    )
  }

  return <span className="cell-text">{value}</span>
}
