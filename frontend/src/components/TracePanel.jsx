import { useState } from 'react'
import { ChevronDown, ChevronRight, Brain, Wrench, Clock, Coins } from 'lucide-react'
import StatusBadge from './StatusBadge.jsx'

function ToolStep({ step }) {
  const [open, setOpen] = useState(false)

  return (
    <div className="rounded-lg border border-violet-500/20 bg-violet-500/5 overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-2 px-3 py-2 text-left hover:bg-white/5 transition-colors"
      >
        <Wrench size={13} className="text-violet-400 shrink-0" />
        <span className="font-mono text-xs text-violet-300 font-medium flex-1">
          {step.tool}
        </span>
        {open ? <ChevronDown size={13} className="text-slate-500" />
               : <ChevronRight size={13} className="text-slate-500" />}
      </button>

      {open && (
        <div className="border-t border-violet-500/20 divide-y divide-white/5">
          {/* Input */}
          <div className="px-3 py-2">
            <p className="text-[10px] uppercase tracking-widest text-slate-500 mb-1">Input</p>
            <pre className="text-xs text-slate-300 font-mono whitespace-pre-wrap break-all">
              {JSON.stringify(step.input, null, 2)}
            </pre>
          </div>

          {/* Output */}
          {step.output !== null && (
            <div className="px-3 py-2">
              <p className="text-[10px] uppercase tracking-widest text-slate-500 mb-1">Output</p>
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
}

function ReasoningStep({ step }) {
  return (
    <div className="flex gap-2.5">
      <div className="mt-0.5 shrink-0 w-5 h-5 rounded-full bg-indigo-500/20 border border-indigo-500/30 flex items-center justify-center">
        <Brain size={10} className="text-indigo-400" />
      </div>
      <p className="text-sm text-slate-300 leading-relaxed">{step.content}</p>
    </div>
  )
}

export default function TracePanel({ trace }) {
  const [open, setOpen] = useState(false)

  if (!trace || !trace.steps?.length) return null

  const toolCalls = trace.steps.filter(s => s.type === 'tool_call')

  return (
    <div className="mt-2 rounded-xl border border-white/10 bg-surface-700/60 overflow-hidden">
      {/* Header */}
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-2 px-4 py-2.5 hover:bg-white/5 transition-colors"
      >
        <span className="text-xs text-slate-400 font-medium flex-1 text-left">
          Agent Trace — {toolCalls.length} tool call{toolCalls.length !== 1 ? 's' : ''}
        </span>

        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1 text-[11px] text-slate-500">
            <Coins size={11} /> {trace.total_tokens ?? 0} tok
          </span>
          <span className="flex items-center gap-1 text-[11px] text-slate-500">
            <Clock size={11} /> {trace.total_latency_ms ?? 0}ms
          </span>
          <StatusBadge status={trace.decision} />
          {open ? <ChevronDown size={13} className="text-slate-500" />
                 : <ChevronRight size={13} className="text-slate-500" />}
        </div>
      </button>

      {/* Steps */}
      {open && (
        <div className="border-t border-white/10 px-4 py-3 space-y-3">
          {trace.steps.map((step, i) =>
            step.type === 'tool_call'
              ? <ToolStep key={i} step={step} />
              : <ReasoningStep key={i} step={step} />
          )}
        </div>
      )}
    </div>
  )
}
