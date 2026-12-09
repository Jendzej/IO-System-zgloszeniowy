import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useAuth, useMeta } from '../auth'
import { Alert } from '../components/Badges'

export default function NewTicketPage() {
  const { user } = useAuth()
  const { meta } = useMeta()
  const navigate = useNavigate()
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [parentId, setParentId] = useState('')
  const [subId, setSubId] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user.role_code !== 'zglaszajacy') return <Navigate to="/zgloszenia" replace />

  const parent = meta?.categories.find((c) => String(c.id) === parentId)

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    const categoryId = subId || parentId
    if (!categoryId) return setError('Wybierz kategorię.')
    setBusy(true)
    try {
      const r = await api('/tickets', {
        method: 'POST',
        body: { title, description, category_id: Number(categoryId) },
      })
      navigate(`/zgloszenia/${r.id}`, { state: { created: true } })
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <div className="narrow">
      <div className="page-head">
        <div>
          <h1>Nowe zgłoszenie</h1>
          <p className="muted">
            Opisz problem możliwie dokładnie. Zgłoszenie możesz też wysłać e-mailem na adres{' '}
            <strong>{meta?.config.helpdesk_email}</strong>.
          </p>
        </div>
      </div>
      <form className="card form" onSubmit={submit}>
        <Alert onClose={() => setError('')}>{error}</Alert>
        <label>
          Tytuł
          <input
            required
            minLength={5}
            maxLength={200}
            placeholder="np. Drukarka w pokoju 214 nie drukuje"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
        </label>
        <div className="grid-2">
          <label>
            Kategoria
            <select
              required
              value={parentId}
              onChange={(e) => {
                setParentId(e.target.value)
                setSubId('')
              }}
            >
              <option value="">— wybierz —</option>
              {meta?.categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Podkategoria
            <select value={subId} onChange={(e) => setSubId(e.target.value)} disabled={!parent}>
              <option value="">— wybierz —</option>
              {parent?.children.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
        </div>
        {(parent || subId) && (
          <p className="hint">
            {parent?.children.find((c) => String(c.id) === subId)?.description || parent?.description}
          </p>
        )}
        <label>
          Opis problemu
          <textarea
            required
            minLength={10}
            rows={8}
            placeholder="Co się dzieje? Od kiedy? Jakie komunikaty błędów się pojawiają? Co już próbowałeś(-aś)?"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        </label>
        <p className="hint">
          Priorytet zgłoszenia ustala koordynator wsparcia. Po wysłaniu otrzymasz potwierdzenie e-mailem.
        </p>
        <div className="actions">
          <button type="button" className="btn btn-ghost" onClick={() => navigate(-1)}>
            Anuluj
          </button>
          <button className="btn btn-primary" disabled={busy}>
            {busy ? 'Wysyłanie…' : 'Wyślij zgłoszenie'}
          </button>
        </div>
      </form>
    </div>
  )
}
