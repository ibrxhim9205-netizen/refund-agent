const STYLES = {
  approved:    'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30',
  denied:      'bg-rose-500/15    text-rose-400    border border-rose-500/30',
  escalated:   'bg-amber-500/15   text-amber-400   border border-amber-500/30',
  in_progress: 'bg-indigo-500/15  text-indigo-400  border border-indigo-500/30',
}

const LABELS = {
  approved:    '✓ Approved',
  denied:      '✗ Denied',
  escalated:   '⬆ Escalated',
  in_progress: '● In Progress',
}

export default function StatusBadge({ status }) {
  const key = status || 'in_progress'
  return (
    <span className={`badge ${STYLES[key] ?? STYLES.in_progress}`}>
      {LABELS[key] ?? key}
    </span>
  )
}
