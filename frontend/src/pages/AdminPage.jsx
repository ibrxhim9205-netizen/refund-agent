import { useState, useEffect, useCallback } from 'react'
import { RefreshCw, ChevronDown, ChevronRight, Brain, Wrench, Clock, Coins, Search } from 'lucide-react'
import StatusBadge from '../components/StatusBadge.jsx'

// ── Trace detail ─────────────────────────────────────────
function TraceDrawer({ trace, messages }) {
  const [openTool, setOpenTool] = useState(null)

  if (!trace?.steps?.length) return <p className="text-slate-500 text-sm">No trace data.</p>

  return (
    <div className="space-y-2">
      {/* Stats */}
      <div className="flex gap-4 text-xs text-slate-500 pb-2 border-b border-white/10">
        <span className="flex items-center gap-1"><Coins size={11}/>{trace.total_tokens ?? 0} tokens</span>
        <span className="flex items-center gap-1"><Clock size={11}/>{trace.total_latency_ms ?? 0} ms</span>
        <span>{trace.input_tokens ?? 0} in / {trace.output_tokens ?? 0} out</span>
      </div>

      {/* Steps */}
      {trace.steps.map((step, i) => {
        if (step.type === 'reasoning') {
          return (
            <div key={i} className="flex gap-2.5 py-1">
              <Brain size={13} className="text-indigo-400 mt-0.5 shrink-0" />
              <p className="text-xs text-slate-300 leading-relaxed">{step.content}</p>
            </div>
          )
        }

        const isOpen = openTool === i
        return (
          <div key={i} className="rounded-lg border border-violet-500/20 bg-violet-500/5 overflow-hidden">
            <button
              onClick={() => setOpenTool(isOpen ? null : i)}
              className="w-full flex items-center gap-2 px-3 py-2 text-left hover:bg-white/5"
            >
              <Wrench size={12} className="text-violet-400 shrink-0" />
              <span className="font-mono text-xs text-violet-300 flex-1">{step.tool}</span>
              {isOpen ? <ChevronDown size={12}/> : <ChevronRight size={12}/>}
            </button>
            {isOpen && (
              <div className="border-t border-violet-500/20 divide-y divide-white/5">
                <div className="px-3 py-2">
                  <p className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">Input</p>
                  <pre className="text-xs text-slate-300 font-mono whitespace-pre-wrap break-all">
                    {JSON.stringify(step.input, null, 2)}
                  </pre>
                </div>
                {step.output != null && (
                  <div className="px-3 py-2">
                    <p className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">Output</p>
                    <pre className="text-xs text-slate-300 font-mono whitespace-pre-wrap break-all">
                      {typeof step.output === 'string'
                        ? step.output
                        : JSON.stringify(step.output, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            )}
          </div>
        )
      })}

      {/* Conversation replay */}
      {messages?.length > 0 && (
        <div className="pt-3 border-t border-white/10">
          <p className="text-[10px] uppercase tracking-wider text-slate-500 mb-2">Conversation</p>
          <div className="space-y-2">
            {messages.map((m, i) => (
              <div key={i} className={`text-xs px-3 py-2 rounded-lg ${
                m.role === 'user'
                  ? 'bg-indigo-600/15 border border-indigo-500/20 text-indigo-200'
                  : 'bg-surface-700 border border-white/10 text-slate-300'
              }`}>
                <span className="font-semibold text-[10px] uppercase tracking-wider opacity-60 block mb-1">
                  {m.role === 'user' ? 'Customer' : 'ARIA'}
                </span>
                {m.content}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

// ── Row ──────────────────────────────────────────────────
function SessionRow({ session }) {
  const [expanded, setExpanded]     = useState(false)
  const [detail, setDetail]         = useState(null)
  const [loadingDetail, setLoading] = useState(false)

  const load = async () => {
    if (detail) { setExpanded(e => !e); return }
    setExpanded(true)
    setLoading(true)
    try {
      const r = await fetch(`/sessions/${session.session_id}`)
      const d = await r.json()
      setDetail(d)
    } catch {
      setDetail({ error: 'Failed to load trace.' })
    } finally {
      setLoading(false)
    }
  }

  const ts = session.created_at
    ? new Date(session.created_at).toLocaleString([], {
        month: 'short', day: 'numeric',
        hour: '2-digit', minute: '2-digit',
      })
    : '—'

  return (
    <>
      <tr
        onClick={load}
        className="border-b border-white/5 hover:bg-white/5 cursor-pointer transition-colors"
      >
        <td className="px-4 py-3 font-mono text-xs text-slate-400">
          {session.session_id?.slice(0, 8)}…
        </td>
        <td className="px-4 py-3 text-xs text-slate-300">{ts}</td>
        <td className="px-4 py-3 text-xs text-slate-300">
          {session.customer_email ?? <span className="text-slate-600">—</span>}
        </td>
        <td className="px-4 py-3">
          <StatusBadge status={session.decision} />
        </td>
        <td className="px-4 py-3 text-xs text-slate-400">
          {session.total_tokens ?? 0}
        </td>
        <td className="px-4 py-3 text-xs text-slate-400">
          {session.latency_ms ?? 0} ms
        </td>
        <td className="px-4 py-3 text-xs text-slate-500 max-w-xs truncate">
          {session.last_message ?? '—'}
        </td>
        <td className="px-4 py-3 text-slate-600">
          {expanded ? <ChevronDown size={14}/> : <ChevronRight size={14}/>}
        </td>
      </tr>

      {expanded && (
        <tr className="bg-surface-800/60">
          <td colSpan={8} className="px-6 py-4">
            {loadingDetail ? (
              <p className="text-slate-500 text-xs">Loading trace…</p>
            ) : detail?.error ? (
              <p className="text-rose-400 text-xs">{detail.error}</p>
            ) : (
              <TraceDrawer trace={detail?.trace} messages={detail?.messages} />
            )}
          </td>
        </tr>
      )}
    </>
  )
}

// ── Page ─────────────────────────────────────────────────
export default function AdminPage() {
  const [sessions, setSessions]   = useState([])
  const [loading, setLoading]     = useState(true)
  const [error, setError]         = useState(null)
  const [filter, setFilter]       = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const r = await fetch('/sessions')
      setSessions(await r.json())
    } catch {
      setError('Could not reach the API. Is the backend running?')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  const filtered = sessions.filter(s =>
    !filter ||
    s.customer_email?.toLowerCase().includes(filter.toLowerCase()) ||
    s.session_id?.includes(filter) ||
    s.decision?.includes(filter.toLowerCase())
  )

  const counts = {
    total:     sessions.length,
    approved:  sessions.filter(s => s.decision === 'approved').length,
    denied:    sessions.filter(s => s.decision === 'denied').length,
    escalated: sessions.filter(s => s.decision === 'escalated').length,
  }

  return (
    <div className="max-w-7xl mx-auto w-full px-4 py-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold text-slate-100">Agent Sessions</h1>
          <p className="text-sm text-slate-500">Live log of all refund interactions. Click a row to expand its trace.</p>
        </div>
        <button
          onClick={load}
          disabled={loading}
          className="flex items-center gap-1.5 text-sm text-slate-400 hover:text-slate-200 transition-colors disabled:opacity-40"
        >
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          Refresh
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-3">
        {[
          { label: 'Total Sessions', val: counts.total,     color: 'text-slate-200' },
          { label: 'Approved',       val: counts.approved,  color: 'text-emerald-400' },
          { label: 'Denied',         val: counts.denied,    color: 'text-rose-400' },
          { label: 'Escalated',      val: counts.escalated, color: 'text-amber-400' },
        ].map(({ label, val, color }) => (
          <div key={label} className="glass rounded-xl p-4">
            <p className="text-xs text-slate-500 mb-1">{label}</p>
            <p className={`text-2xl font-bold ${color}`}>{val}</p>
          </div>
        ))}
      </div>

      {/* Filter */}
      <div className="relative max-w-xs">
        <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
        <input
          value={filter}
          onChange={e => setFilter(e.target.value)}
          placeholder="Filter by email, ID, status…"
          className="w-full bg-surface-800 border border-white/10 rounded-lg pl-8 pr-3 py-2 text-sm text-slate-300 placeholder:text-slate-600 outline-none focus:border-indigo-500"
        />
      </div>

      {/* Table */}
      {error ? (
        <div className="glass rounded-xl p-6 text-center text-rose-400 text-sm">{error}</div>
      ) : loading ? (
        <div className="glass rounded-xl p-12 text-center text-slate-500 text-sm">Loading sessions…</div>
      ) : filtered.length === 0 ? (
        <div className="glass rounded-xl p-12 text-center text-slate-500 text-sm">
          No sessions yet. Start a chat to see logs here.
        </div>
      ) : (
        <div className="glass rounded-xl overflow-hidden">
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-white/10 text-[11px] uppercase tracking-wider text-slate-500">
                {['Session', 'Time', 'Customer', 'Decision', 'Tokens', 'Latency', 'Last Message', ''].map(h => (
                  <th key={h} className="px-4 py-3 font-medium">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.map(s => <SessionRow key={s.session_id} session={s} />)}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
