import { useMeta } from '../auth'

export function StatusBadge({ code }) {
  const { statusOf } = useMeta()
  const s = statusOf(code)
  return (
    <span className="badge" style={{ color: s.color, background: `${s.color}18`, borderColor: `${s.color}40` }}>
      {s.label}
    </span>
  )
}

export function PriorityBadge({ code }) {
  const { priorityOf } = useMeta()
  const p = priorityOf(code)
  return (
    <span className="badge badge-prio" style={{ color: p.color, borderColor: `${p.color}60` }}>
      <span className="dot" style={{ background: p.color }} />
      {p.label}
    </span>
  )
}

export function Alert({ kind = 'error', children, onClose }) {
  if (!children) return null
  return (
    <div className={`alert alert-${kind}`}>
      <span>{children}</span>
      {onClose && (
        <button className="alert-close" onClick={onClose} aria-label="Zamknij">
          ×
        </button>
      )}
    </div>
  )
}
