import { useEffect, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { api, timeAgo } from '../api'
import { useAuth, useMeta } from '../auth'
import { Alert, PriorityBadge, StatusBadge } from '../components/Badges'

export default function DashboardPage() {
  const { user } = useAuth()
  const { meta, statusOf } = useMeta()
  const navigate = useNavigate()
  const [stats, setStats] = useState(null)
  const [queue, setQueue] = useState([])
  const [requests, setRequests] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    if (user.role_code !== 'koordynator') return
    Promise.all([api('/stats'), api('/tickets?scope=unassigned&open_only=true'), api('/tickets?open_only=true')])
      .then(([s, q, open]) => {
        setStats(s)
        setQueue(q)
        setRequests(open.filter((t) => t.close_requested || t.sla_overdue))
      })
      .catch((e) => setError(e.message))
  }, [user])

  if (user.role_code !== 'koordynator') return <Navigate to="/zgloszenia" replace />
  if (!stats) return <div className="empty">{error ? <Alert>{error}</Alert> : 'Ładowanie…'}</div>

  const openStatuses = ['new', 'assigned', 'in_progress', 'waiting']
  const openTotal = openStatuses.reduce((a, c) => a + (stats.by_status[c] || 0), 0)

  return (
    <div>
      <div className="page-head">
        <div>
          <h1>Panel koordynatora</h1>
          <p className="muted">Stan realizacji zgłoszeń i obciążenie zespołu wsparcia.</p>
        </div>
        <Link className="btn btn-secondary" to="/zgloszenia">
          Wszystkie zgłoszenia →
        </Link>
      </div>

      <div className="kpis">
        <div className="kpi">
          <span className="kpi-value">{openTotal}</span>
          <span className="kpi-label">otwarte zgłoszenia</span>
        </div>
        <div className={`kpi ${stats.unassigned ? 'kpi-warn' : ''}`}>
          <span className="kpi-value">{stats.unassigned}</span>
          <span className="kpi-label">do przydzielenia</span>
        </div>
        <div className="kpi">
          <span className="kpi-value">{stats.by_status.resolved || 0}</span>
          <span className="kpi-label">rozwiązane, niezamknięte</span>
        </div>
        <div className={`kpi ${stats.overdue ? 'kpi-danger' : ''}`}>
          <span className="kpi-value">{stats.overdue}</span>
          <span className="kpi-label">po terminie rozwiązania</span>
        </div>
      </div>

      <div className="grid-2 dash-grid">
        <section className="card">
          <h3>Kolejka – zgłoszenia nieprzydzielone</h3>
          {queue.length === 0 ? (
            <p className="muted">Wszystkie zgłoszenia są przydzielone.</p>
          ) : (
            <ul className="list">
              {queue.map((t) => (
                <li key={t.id} className="clickable" onClick={() => navigate(`/zgloszenia/${t.id}`)}>
                  <div>
                    <span className="mono small">{t.number}</span> <strong>{t.title}</strong>
                    <div className="small muted">
                      {t.reporter.full_name} · {t.category.path} · {timeAgo(t.created_at)}
                      {t.source === 'email' && ' · e-mail'}
                    </div>
                  </div>
                  <PriorityBadge code={t.priority_code} />
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card">
          <h3>Obciążenie pracowników wsparcia</h3>
          <table className="table compact">
            <thead>
              <tr>
                <th>Pracownik</th>
                {['assigned', 'in_progress', 'waiting', 'resolved'].map((c) => (
                  <th key={c} className="num">
                    {statusOf(c).label}
                  </th>
                ))}
                <th className="num">Otwarte</th>
              </tr>
            </thead>
            <tbody>
              {stats.per_agent.map((a) => (
                <tr key={a.agent.id} className="clickable" onClick={() => navigate(`/zgloszenia?scope=all&assignee=${a.agent.id}&open=1`)}>
                  <td>{a.agent.full_name}</td>
                  {['assigned', 'in_progress', 'waiting', 'resolved'].map((c) => (
                    <td key={c} className="num">
                      {a.by_status[c] || 0}
                    </td>
                  ))}
                  <td className="num">
                    <b>{a.open}</b>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section className="card">
          <h3>Wymagają uwagi</h3>
          {requests.length === 0 ? (
            <p className="muted">Brak zgłoszeń po terminie i próśb o zamknięcie.</p>
          ) : (
            <ul className="list">
              {requests.map((t) => (
                <li key={t.id} className="clickable" onClick={() => navigate(`/zgloszenia/${t.id}`)}>
                  <div>
                    <span className="mono small">{t.number}</span> <strong>{t.title}</strong>
                    <div className="small muted">
                      {t.assignee?.full_name || 'nieprzydzielone'} ·{' '}
                      {t.close_requested && <span className="tag tag-warn">prośba o zamknięcie</span>}{' '}
                      {t.sla_overdue && <span className="tag tag-danger">po terminie</span>}
                    </div>
                  </div>
                  <StatusBadge code={t.status_code} />
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card">
          <h3>Zgłoszenia wg statusu</h3>
          <div className="bars">
            {meta?.statuses.map((s) => {
              const n = stats.by_status[s.code] || 0
              const pct = stats.total ? (n / stats.total) * 100 : 0
              return (
                <div key={s.code} className="bar-row clickable" onClick={() => navigate(`/zgloszenia?scope=all&status=${s.code}`)}>
                  <span className="bar-label">{s.label}</span>
                  <span className="bar-track">
                    <span className="bar-fill" style={{ width: `${pct}%`, background: s.color }} />
                  </span>
                  <span className="bar-num">{n}</span>
                </div>
              )
            })}
          </div>
        </section>
      </div>
    </div>
  )
}
