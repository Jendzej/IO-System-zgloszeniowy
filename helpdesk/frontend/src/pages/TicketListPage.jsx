import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, fmtDate, timeAgo } from '../api'
import { useAuth, useMeta } from '../auth'
import { Alert, PriorityBadge, StatusBadge } from '../components/Badges'

const RELATION_LABELS = {
  zglaszajacy: 'Moje',
  obserwator: 'Obserwuję',
  przydzielony: 'Przydzielone',
  koordynator: null,
  podglad_it: 'Podgląd',
}

function tabsFor(user, meta) {
  if (user.role_code === 'zglaszajacy')
    return [
      { key: 'reported', label: 'Moje zgłoszenia' },
      { key: 'observed', label: 'Udostępnione mi (obserwuję)' },
    ]
  if (user.role_code === 'wsparcie') {
    const t = [{ key: 'assigned', label: 'Przydzielone do mnie' }]
    if (meta?.config.agents_see_all_tickets) t.push({ key: 'all', label: 'Wszystkie (podgląd)' })
    return t
  }
  return [
    { key: 'all', label: 'Wszystkie' },
    { key: 'unassigned', label: 'Nieprzydzielone' },
  ]
}

export default function TicketListPage() {
  const { user } = useAuth()
  const { meta } = useMeta()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const tabs = useMemo(() => tabsFor(user, meta), [user, meta])
  const scope = params.get('scope') || tabs[0].key
  const status = params.get('status') || ''
  const priority = params.get('priority') || ''
  const assignee = params.get('assignee') || ''
  const openOnly = params.get('open') === '1'
  const [q, setQ] = useState(params.get('q') || '')
  const [tickets, setTickets] = useState(null)
  const [agents, setAgents] = useState([])
  const [error, setError] = useState('')

  const setParam = (k, v) => {
    const p = new URLSearchParams(params)
    if (v) p.set(k, v)
    else p.delete(k)
    setParams(p, { replace: true })
  }

  useEffect(() => {
    if (user.role_code === 'koordynator') api('/users/agents').then(setAgents).catch(() => {})
  }, [user])

  useEffect(() => {
    const p = new URLSearchParams({ scope })
    if (status) p.set('status', status)
    if (priority) p.set('priority', priority)
    if (assignee) p.set('assignee_id', assignee)
    if (openOnly) p.set('open_only', 'true')
    if (params.get('q')) p.set('q', params.get('q'))
    setTickets(null)
    api(`/tickets?${p}`)
      .then(setTickets)
      .catch((e) => setError(e.message))
  }, [scope, status, priority, assignee, openOnly, params])

  return (
    <div>
      <div className="page-head">
        <div>
          <h1>{user.role_code === 'zglaszajacy' ? 'Zgłoszenia' : user.role_code === 'wsparcie' ? 'Moje zadania' : 'Zgłoszenia'}</h1>
          <p className="muted">
            {user.role_code === 'zglaszajacy' &&
              'Twoje zgłoszenia oraz zgłoszenia udostępnione Ci do wglądu przez innych pracowników.'}
            {user.role_code === 'wsparcie' && 'Zgłoszenia przydzielone Ci przez koordynatora wsparcia.'}
            {user.role_code === 'koordynator' && 'Przeglądaj, przydzielaj i ustalaj priorytety zgłoszeń.'}
          </p>
        </div>
        {user.role_code === 'zglaszajacy' && (
          <Link to="/zgloszenia/nowe" className="btn btn-primary">
            + Nowe zgłoszenie
          </Link>
        )}
      </div>

      <div className="tabs">
        {tabs.map((t) => (
          <button key={t.key} className={`tab ${scope === t.key ? 'active' : ''}`} onClick={() => setParam('scope', t.key)}>
            {t.label}
          </button>
        ))}
      </div>

      <div className="filters card">
        <form
          className="search"
          onSubmit={(e) => {
            e.preventDefault()
            setParam('q', q.trim())
          }}
        >
          <input placeholder="Szukaj: numer (ZG-12), tytuł, opis…" value={q} onChange={(e) => setQ(e.target.value)} />
        </form>
        <select value={status} onChange={(e) => setParam('status', e.target.value)}>
          <option value="">Wszystkie statusy</option>
          {meta?.statuses.map((s) => (
            <option key={s.code} value={s.code}>
              {s.label}
            </option>
          ))}
        </select>
        <select value={priority} onChange={(e) => setParam('priority', e.target.value)}>
          <option value="">Wszystkie priorytety</option>
          {meta?.priorities.map((p) => (
            <option key={p.code} value={p.code}>
              {p.label}
            </option>
          ))}
        </select>
        {user.role_code === 'koordynator' && (
          <select value={assignee} onChange={(e) => setParam('assignee', e.target.value)}>
            <option value="">Wszyscy pracownicy</option>
            {agents.map((a) => (
              <option key={a.id} value={a.id}>
                {a.full_name}
              </option>
            ))}
          </select>
        )}
        <label className="check">
          <input type="checkbox" checked={openOnly} onChange={(e) => setParam('open', e.target.checked ? '1' : '')} />
          Tylko niezamknięte
        </label>
      </div>

      <Alert onClose={() => setError('')}>{error}</Alert>

      <div className="card table-card">
        {tickets === null ? (
          <div className="empty">Ładowanie…</div>
        ) : tickets.length === 0 ? (
          <div className="empty">Brak zgłoszeń spełniających kryteria.</div>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Nr</th>
                <th>Tytuł</th>
                <th>Status</th>
                <th>Priorytet</th>
                <th>Kategoria</th>
                <th>Zgłaszający</th>
                <th>Przydzielone do</th>
                <th>Aktualizacja</th>
              </tr>
            </thead>
            <tbody>
              {tickets.map((t) => (
                <tr key={t.id} onClick={() => navigate(`/zgloszenia/${t.id}`)} className="clickable">
                  <td className="mono">{t.number}</td>
                  <td>
                    <div className="title-cell">
                      <span>{t.title}</span>
                      <span className="tags">
                        {RELATION_LABELS[t.relation] && t.relation === 'obserwator' && (
                          <span className="tag tag-observer">Obserwuję</span>
                        )}
                        {t.source === 'email' && <span className="tag">e-mail</span>}
                        {t.close_requested && t.status_code !== 'closed' && (
                          <span className="tag tag-warn">prośba o zamknięcie</span>
                        )}
                        {t.sla_overdue && <span className="tag tag-danger">po terminie</span>}
                      </span>
                    </div>
                  </td>
                  <td>
                    <StatusBadge code={t.status_code} />
                  </td>
                  <td>
                    <PriorityBadge code={t.priority_code} />
                  </td>
                  <td className="small">{t.category.path}</td>
                  <td className="small">{t.reporter.full_name}</td>
                  <td className="small">{t.assignee?.full_name || <span className="muted">— nieprzydzielone</span>}</td>
                  <td className="small" title={fmtDate(t.updated_at)}>
                    {timeAgo(t.updated_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
