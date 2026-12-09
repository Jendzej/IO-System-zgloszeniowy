import { useCallback, useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { api, fmtDate, timeAgo } from '../api'
import { useAuth, useMeta } from '../auth'
import { Alert, PriorityBadge, StatusBadge } from '../components/Badges'

const RELATION_INFO = {
  zglaszajacy: 'Jesteś zgłaszającym',
  przydzielony: 'Zgłoszenie przydzielone do Ciebie',
  koordynator: 'Koordynator wsparcia',
  obserwator: 'Jesteś obserwatorem',
  podglad_it: 'Podgląd (dział IT)',
}

function EventText({ ev, statusOf, priorityOf }) {
  const s = (c) => statusOf(c).label
  switch (ev.event_type) {
    case 'created':
      return <>utworzył(a) zgłoszenie{ev.note ? ` (${ev.note.toLowerCase()})` : ''}</>
    case 'status':
      return (
        <>
          zmienił(a) status: <b>{s(ev.old_value)}</b> → <b>{s(ev.new_value)}</b>
          {ev.note && <span className="muted"> – {ev.note}</span>}
        </>
      )
    case 'assigned':
      return ev.old_value ? (
        <>
          przekazał(a) zgłoszenie: <b>{ev.old_value}</b> → <b>{ev.new_value}</b>
        </>
      ) : (
        <>
          przydzielił(a) zgłoszenie do: <b>{ev.new_value}</b>
        </>
      )
    case 'priority':
      return (
        <>
          ustalił(a) priorytet: {priorityOf(ev.old_value).label} → <b>{priorityOf(ev.new_value).label}</b>
        </>
      )
    case 'category':
      return (
        <>
          zmienił(a) kategorię: {ev.old_value} → <b>{ev.new_value}</b>
        </>
      )
    case 'resolution':
      return <>zapisał(a) rozwiązanie</>
    case 'close_requested':
      return <>poprosił(a) o zamknięcie zgłoszenia</>
    case 'observer_added':
      return (
        <>
          udostępnił(a) zgłoszenie obserwatorowi: <b>{ev.new_value}</b>
        </>
      )
    case 'observer_removed':
      return (
        <>
          usunął(-ęła) obserwatora: <b>{ev.old_value}</b>
        </>
      )
    default:
      return <>{ev.event_type}</>
  }
}

function Section({ title, children, className = '' }) {
  return (
    <section className={`card side-card ${className}`}>
      <h3>{title}</h3>
      {children}
    </section>
  )
}

export default function TicketDetailPage() {
  const { id } = useParams()
  const location = useLocation()
  const { user } = useAuth()
  const { meta, statusOf, priorityOf } = useMeta()
  const [t, setT] = useState(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState(location.state?.created ? 'Zgłoszenie zostało utworzone. Potwierdzenie wysłano e-mailem.' : '')
  const [busy, setBusy] = useState(false)
  const [agents, setAgents] = useState([])

  // formularze
  const [comment, setComment] = useState('')
  const [internal, setInternal] = useState(false)
  const [resolution, setResolution] = useState('')
  const [statusComment, setStatusComment] = useState('')
  const [closeComment, setCloseComment] = useState('')
  const [reopenText, setReopenText] = useState('')
  const [showReopen, setShowReopen] = useState(false)
  const [observerEmail, setObserverEmail] = useState('')
  const [directory, setDirectory] = useState([])

  const load = useCallback(() => {
    api(`/tickets/${id}`)
      .then(setT)
      .catch((e) => setError(e.message))
  }, [id])

  useEffect(load, [load])
  useEffect(() => {
    if (user.role_code === 'koordynator') api('/users/agents').then(setAgents).catch(() => {})
  }, [user])

  useEffect(() => {
    if (!t?.permissions.can_manage_observers || observerEmail.length < 2) {
      setDirectory([])
      return
    }
    const h = setTimeout(() => {
      api(`/users/directory?q=${encodeURIComponent(observerEmail)}`).then(setDirectory).catch(() => {})
    }, 250)
    return () => clearTimeout(h)
  }, [observerEmail, t?.permissions.can_manage_observers])

  const act = async (path, body, okMsg, after) => {
    setError('')
    setNotice('')
    setBusy(true)
    try {
      const updated = await api(`/tickets/${id}${path}`, { method: body === null ? 'DELETE' : 'POST', body: body ?? undefined })
      setT(updated)
      if (okMsg) setNotice(okMsg)
      after?.()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  if (error && !t)
    return (
      <div className="narrow">
        <Alert>{error}</Alert>
        <Link to="/zgloszenia">← Wróć do listy</Link>
      </div>
    )
  if (!t) return <div className="empty">Ładowanie…</div>

  const p = t.permissions
  const closed = t.status_code === 'closed'
  const flatCategories = meta?.categories.flatMap((c) => [
    { id: c.id, label: c.name },
    ...c.children.map((s) => ({ id: s.id, label: `${c.name} › ${s.name}` })),
  ])

  return (
    <div>
      <div className="breadcrumbs">
        <Link to="/zgloszenia">← Zgłoszenia</Link>
      </div>

      <div className="ticket-head">
        <div>
          <div className="ticket-number mono">{t.number}</div>
          <h1>{t.title}</h1>
          <div className="head-badges">
            <StatusBadge code={t.status_code} />
            <PriorityBadge code={t.priority_code} />
            <span className="tag">{t.category.path}</span>
            {t.source === 'email' && <span className="tag">utworzone e-mailem</span>}
            {t.sla_overdue && <span className="tag tag-danger">przekroczony docelowy czas rozwiązania</span>}
          </div>
        </div>
        <div className={`relation-chip rel-${p.relation}`}>{RELATION_INFO[p.relation]}</div>
      </div>

      {p.read_only && (
        <Alert kind="info">
          {p.relation === 'obserwator'
            ? 'Zgłoszenie zostało Ci udostępnione do wglądu. Jako obserwator możesz przeglądać treść, odpowiedzi i zmiany statusu – nie możesz dodawać komentarzy, modyfikować ani zamykać zgłoszenia.'
            : 'Podgląd tylko do odczytu – zgłoszenie nie jest przydzielone do Ciebie.'}
        </Alert>
      )}
      <Alert onClose={() => setError('')}>{error}</Alert>
      <Alert kind="success" onClose={() => setNotice('')}>
        {notice}
      </Alert>

      <div className="detail-grid">
        <div className="detail-main">
          <section className="card">
            <h3>Opis problemu</h3>
            <div className="prewrap">{t.description}</div>
          </section>

          {t.resolution && (
            <section className="card resolution">
              <h3>Rozwiązanie</h3>
              <div className="prewrap">{t.resolution}</div>
              {t.resolved_at && <div className="small muted">Rozwiązano: {fmtDate(t.resolved_at)}</div>}
            </section>
          )}

          {closed && (
            <section className="card closed-info">
              <strong>{t.close_reason_label}</strong>
              <div className="small muted">
                {fmtDate(t.closed_at)} · {t.closed_by?.full_name}
              </div>
            </section>
          )}

          <section className="card">
            <h3>Przebieg obsługi</h3>
            <ol className="timeline">
              {t.timeline.map((item) =>
                item.kind === 'comment' ? (
                  <li key={item.id} className={`tl-comment ${item.is_internal ? 'internal' : ''} ${item.author?.id === t.reporter.id ? 'from-reporter' : ''}`}>
                    <div className="tl-head">
                      <span className="avatar">{item.author?.full_name.split(' ').map((x) => x[0]).join('')}</span>
                      <strong>{item.author?.full_name}</strong>
                      <span className="muted small">
                        {item.author?.id === t.reporter.id ? 'zgłaszający' : item.author?.role_code === 'koordynator' ? 'koordynator' : item.author?.role_code === 'wsparcie' ? 'dział IT' : ''}
                      </span>
                      {item.is_internal && <span className="tag tag-internal">notatka wewnętrzna</span>}
                      {item.source === 'email' && <span className="tag">e-mail</span>}
                      <span className="muted small push" title={fmtDate(item.created_at)}>
                        {timeAgo(item.created_at)}
                      </span>
                    </div>
                    <div className="prewrap tl-body">{item.body}</div>
                  </li>
                ) : (
                  <li key={item.id} className="tl-event">
                    <span className="tl-dot" />
                    <span>
                      <b>{item.author?.full_name || 'System'}</b>{' '}
                      <EventText ev={item} statusOf={statusOf} priorityOf={priorityOf} />
                    </span>
                    <span className="muted small push" title={fmtDate(item.created_at)}>
                      {fmtDate(item.created_at)}
                    </span>
                  </li>
                ),
              )}
            </ol>

            {p.can_comment ? (
              <form
                className="form comment-form"
                onSubmit={(e) => {
                  e.preventDefault()
                  act('/comments', { body: comment, is_internal: internal }, internal ? 'Dodano notatkę wewnętrzną.' : 'Dodano odpowiedź.', () => {
                    setComment('')
                    setInternal(false)
                  })
                }}
              >
                <textarea
                  rows={4}
                  required
                  placeholder={
                    p.relation === 'zglaszajacy'
                      ? t.status_code === 'waiting'
                        ? 'Uzupełnij informacje, o które prosi pracownik wsparcia…'
                        : 'Dodaj informacje do zgłoszenia…'
                      : 'Odpowiedz zgłaszającemu…'
                  }
                  value={comment}
                  onChange={(e) => setComment(e.target.value)}
                />
                <div className="row-between">
                  {p.can_add_internal_note ? (
                    <label className="check">
                      <input type="checkbox" checked={internal} onChange={(e) => setInternal(e.target.checked)} />
                      Notatka wewnętrzna (widoczna tylko dla działu IT)
                    </label>
                  ) : (
                    <span className="small muted">
                      {t.status_code === 'waiting' && p.relation === 'zglaszajacy' && meta?.config.auto_resume_on_reporter_reply
                        ? 'Po Twojej odpowiedzi zgłoszenie wróci do realizacji.'
                        : ''}
                    </span>
                  )}
                  <button className="btn btn-primary" disabled={busy || !comment.trim()}>
                    {internal ? 'Dodaj notatkę' : p.relation === 'zglaszajacy' ? 'Wyślij' : 'Odpowiedz'}
                  </button>
                </div>
              </form>
            ) : (
              !closed && p.read_only && <p className="small muted">Komentowanie niedostępne – tylko odczyt.</p>
            )}
            {closed && <p className="small muted">Zgłoszenie zamknięte – dodawanie komentarzy jest wyłączone.</p>}
          </section>
        </div>

        <aside className="detail-side">
          <Section title="Szczegóły">
            <dl className="dl">
              <dt>Status</dt>
              <dd><StatusBadge code={t.status_code} /></dd>
              <dt>Priorytet</dt>
              <dd><PriorityBadge code={t.priority_code} /></dd>
              <dt>Kategoria</dt>
              <dd>{t.category.path}</dd>
              <dt>Zgłaszający</dt>
              <dd>
                {t.reporter.full_name}
                <div className="small muted">{t.reporter.department}</div>
              </dd>
              <dt>Przydzielone do</dt>
              <dd>{t.assignee?.full_name || <span className="muted">nieprzydzielone</span>}</dd>
              <dt>Utworzono</dt>
              <dd>{fmtDate(t.created_at)}</dd>
              <dt>Ostatnia zmiana</dt>
              <dd>{fmtDate(t.updated_at)}</dd>
              {!closed && t.sla_deadline && (
                <>
                  <dt>Termin rozwiązania</dt>
                  <dd className={t.sla_overdue ? 'text-danger' : ''}>{fmtDate(t.sla_deadline)}</dd>
                </>
              )}
              {t.close_requested_at && !closed && (
                <>
                  <dt>Prośba o zamknięcie</dt>
                  <dd>{fmtDate(t.close_requested_at)}</dd>
                </>
              )}
            </dl>
          </Section>

          {/* ---------------- Koordynator ---------------- */}
          {(p.can_assign || p.can_set_priority) && (
            <Section title="Koordynacja" className="panel-coord">
              <label className="field">
                Pracownik wsparcia
                <select
                  value={t.assignee?.id || ''}
                  disabled={busy}
                  onChange={(e) => e.target.value && act('/assign', { assignee_id: Number(e.target.value) }, 'Zgłoszenie przydzielone.')}
                >
                  <option value="">— wybierz, aby przydzielić —</option>
                  {agents.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.full_name} ({a.open_tickets} otwartych)
                    </option>
                  ))}
                </select>
              </label>
              <label className="field">
                Priorytet
                <select
                  value={t.priority_code}
                  disabled={busy}
                  onChange={(e) => act('/priority', { priority_code: e.target.value }, 'Zmieniono priorytet.')}
                >
                  {meta?.priorities.map((pr) => (
                    <option key={pr.code} value={pr.code}>
                      {pr.label} (rozwiązanie do {pr.resolution_time_hours} h)
                    </option>
                  ))}
                </select>
              </label>
              {p.can_set_category && (
                <label className="field">
                  Kategoria
                  <select
                    value={t.category.id}
                    disabled={busy}
                    onChange={(e) => act('/category', { category_id: Number(e.target.value) }, 'Zmieniono kategorię.')}
                  >
                    {flatCategories?.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.label}
                      </option>
                    ))}
                  </select>
                </label>
              )}
            </Section>
          )}

          {/* ---------------- Pracownik wsparcia ---------------- */}
          {(p.status_transitions.length > 0 || p.can_resolve) && (
            <Section title="Obsługa zgłoszenia" className="panel-agent">
              {p.status_transitions.length > 0 && (
                <>
                  <textarea
                    rows={2}
                    placeholder="Komentarz do zmiany statusu (wymagany przy prośbie o informacje)"
                    value={statusComment}
                    onChange={(e) => setStatusComment(e.target.value)}
                  />
                  <div className="btn-col">
                    {p.status_transitions.map((code) => (
                      <button
                        key={code}
                        className="btn btn-secondary"
                        disabled={busy}
                        onClick={() =>
                          act('/status', { status_code: code, comment: statusComment || null }, `Status: ${statusOf(code).label}.`, () =>
                            setStatusComment(''),
                          )
                        }
                      >
                        {code === 'in_progress' && (t.status_code === 'resolved' ? 'Wznów realizację' : 'Rozpocznij realizację')}
                        {code === 'waiting' && 'Poproś zgłaszającego o informacje'}
                        {!['in_progress', 'waiting'].includes(code) && statusOf(code).label}
                      </button>
                    ))}
                  </div>
                </>
              )}
              {p.can_resolve && (
                <form
                  className="form resolve-form"
                  onSubmit={(e) => {
                    e.preventDefault()
                    act('/resolve', { resolution }, 'Zapisano rozwiązanie – zgłoszenie oznaczone jako rozwiązane.', () => setResolution(''))
                  }}
                >
                  <label>
                    Rozwiązanie
                    <textarea
                      rows={4}
                      required
                      minLength={5}
                      placeholder="Opisz, jak rozwiązano problem…"
                      value={resolution}
                      onChange={(e) => setResolution(e.target.value)}
                    />
                  </label>
                  <button className="btn btn-success" disabled={busy || resolution.trim().length < 5}>
                    Zapisz rozwiązanie
                  </button>
                </form>
              )}
            </Section>
          )}

          {/* ---------------- Zamykanie ---------------- */}
          {!closed && (p.relation === 'zglaszajacy' || p.relation === 'przydzielony') && (
            <Section title="Zamknięcie zgłoszenia" className="panel-close">
              {p.can_close ? (
                <>
                  <p className="small">
                    {p.close_reason === 'zglaszajacy' && 'Problem rozwiązany? Możesz zamknąć zgłoszenie.'}
                    {p.close_reason === 'prosba_zglaszajacego' && 'Zgłaszający poprosił o zamknięcie – możesz zamknąć zgłoszenie.'}
                    {p.close_reason === 'brak_aktywnosci' &&
                      `Zgłaszający nie wykazał aktywności przez ${t.inactivity?.days_required} dni od rozwiązania – możesz zamknąć zgłoszenie bez jego potwierdzenia.`}
                  </p>
                  <textarea rows={2} placeholder="Komentarz (opcjonalnie)" value={closeComment} onChange={(e) => setCloseComment(e.target.value)} />
                  <button
                    className="btn btn-dark btn-block"
                    disabled={busy}
                    onClick={() => {
                      if (window.confirm('Czy na pewno zamknąć zgłoszenie? Zamkniętego zgłoszenia nie można modyfikować.'))
                        act('/close', { comment: closeComment || null }, 'Zgłoszenie zamknięte.', () => setCloseComment(''))
                    }}
                  >
                    Zamknij zgłoszenie
                  </button>
                </>
              ) : (
                p.close_block_reason && <p className="small muted">{p.close_block_reason}</p>
              )}

              {p.relation === 'przydzielony' && t.inactivity && !t.inactivity.eligible && !t.close_requested_at && (
                <p className="small muted">
                  Zamknięcie bez potwierdzenia możliwe od: <b>{fmtDate(t.inactivity.eligible_at)}</b>
                </p>
              )}

              {p.can_request_close && (
                <button
                  className="btn btn-secondary btn-block"
                  disabled={busy}
                  onClick={() => act('/request-close', { comment: null }, 'Wysłano prośbę o zamknięcie do pracownika wsparcia.')}
                >
                  Poproś pracownika wsparcia o zamknięcie
                </button>
              )}
              {t.close_requested_at && p.relation === 'zglaszajacy' && (
                <p className="small muted">Prośba o zamknięcie wysłana {fmtDate(t.close_requested_at)}.</p>
              )}

              {p.can_reopen &&
                (showReopen ? (
                  <form
                    className="form"
                    onSubmit={(e) => {
                      e.preventDefault()
                      act('/reopen', { comment: reopenText }, 'Zgłoszenie wróciło do realizacji.', () => {
                        setReopenText('')
                        setShowReopen(false)
                      })
                    }}
                  >
                    <textarea rows={3} required placeholder="Co nadal nie działa?" value={reopenText} onChange={(e) => setReopenText(e.target.value)} />
                    <div className="row-between">
                      <button type="button" className="link-btn" onClick={() => setShowReopen(false)}>
                        Anuluj
                      </button>
                      <button className="btn btn-danger" disabled={busy || reopenText.trim().length < 3}>
                        Zgłoś ponownie
                      </button>
                    </div>
                  </form>
                ) : (
                  <button className="btn btn-ghost btn-block" onClick={() => setShowReopen(true)}>
                    Problem nadal występuje
                  </button>
                ))}
            </Section>
          )}

          {/* ---------------- Obserwatorzy ---------------- */}
          <Section title={`Obserwatorzy (${t.observers.length})`}>
            {t.observers.length === 0 && <p className="small muted">Zgłoszenie nie jest nikomu udostępnione.</p>}
            <ul className="observers">
              {t.observers.map((o) => (
                <li key={o.user.id}>
                  <span>
                    {o.user.full_name}
                    <span className="small muted"> · {o.user.department}</span>
                  </span>
                  {p.can_manage_observers && (
                    <button
                      className="link-btn danger"
                      disabled={busy}
                      onClick={() => act(`/observers/${o.user.id}`, null, 'Usunięto obserwatora.')}
                    >
                      usuń
                    </button>
                  )}
                </li>
              ))}
            </ul>
            {p.can_manage_observers && (
              <form
                className="form observer-form"
                onSubmit={(e) => {
                  e.preventDefault()
                  act('/observers', { email: observerEmail }, 'Dodano obserwatora – otrzyma powiadomienie e-mail.', () => setObserverEmail(''))
                }}
              >
                <input
                  list="directory"
                  placeholder="Nazwisko lub e-mail, np. przełożonego"
                  value={observerEmail}
                  onChange={(e) => setObserverEmail(e.target.value)}
                />
                <datalist id="directory">
                  {directory.map((u) => (
                    <option key={u.id} value={u.email}>
                      {u.full_name} – {u.department}
                    </option>
                  ))}
                </datalist>
                <button className="btn btn-secondary" disabled={busy || !observerEmail.includes('@')}>
                  Udostępnij
                </button>
                <p className="hint">Obserwator ma wyłącznie prawo odczytu tego zgłoszenia.</p>
              </form>
            )}
          </Section>
        </aside>
      </div>
    </div>
  )
}
