import { useEffect, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { Alert } from '../components/Badges'

const DEFAULT_MAILPIT_URL = `${window.location.protocol}//${window.location.hostname}:8025`

const DEMO_ACCOUNTS = [
  ['Koordynator wsparcia', 'marek.kowalczyk@firma.pl'],
  ['Pracownik wsparcia', 'piotr.zielinski@firma.pl'],
  ['Pracownik wsparcia', 'agnieszka.wojcik@firma.pl'],
  ['Zgłaszający', 'jan.kowalski@firma.pl'],
  ['Zgłaszający', 'anna.nowak@firma.pl'],
  ['Obserwator (kierownik)', 'barbara.mazur@firma.pl'],
]

export default function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [step, setStep] = useState('email')
  const [email, setEmail] = useState('')
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [info, setInfo] = useState('')
  const [busy, setBusy] = useState(false)
  const [mailpitUrl, setMailpitUrl] = useState(DEFAULT_MAILPIT_URL)

  useEffect(() => {
    api('/public-config').then((c) => setMailpitUrl(c.mailpit_url)).catch(() => {})
  }, [])

  if (user) return <Navigate to={location.state?.from || '/'} replace />

  const requestCode = async (e) => {
    e?.preventDefault()
    setError('')
    setBusy(true)
    try {
      const r = await api('/auth/request-code', { method: 'POST', body: { email } })
      setInfo(r.message)
      setStep('code')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const verify = async (e) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const session = await api('/auth/verify-code', { method: 'POST', body: { email, code } })
      await login(session)
      navigate(location.state?.from || '/', { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-head">
          <span className="brand-logo lg">IT</span>
          <h1>System zgłoszeń IT</h1>
          <p className="muted">Logowanie bez hasła – kod jednorazowy wyślemy na Twój adres e-mail.</p>
        </div>

        <Alert onClose={() => setError('')}>{error}</Alert>

        {step === 'email' ? (
          <form onSubmit={requestCode} className="form">
            <label>
              Służbowy adres e-mail
              <input
                type="email"
                required
                autoFocus
                placeholder="imie.nazwisko@firma.pl"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>
            <button className="btn btn-primary btn-block" disabled={busy}>
              {busy ? 'Wysyłanie…' : 'Wyślij kod logowania'}
            </button>
          </form>
        ) : (
          <form onSubmit={verify} className="form">
            <Alert kind="info">{info}</Alert>
            <p className="small">
              Otwórz skrzynkę testową{' '}
              <a href={mailpitUrl} target="_blank" rel="noreferrer">
                Mailpit ({mailpitUrl})
              </a>
              , a następnie wpisz 6-cyfrowy kod lub kliknij link z wiadomości.
            </p>
            <label>
              Kod logowania
              <input
                className="code-input"
                inputMode="numeric"
                pattern="[0-9]{6}"
                maxLength={6}
                required
                autoFocus
                placeholder="000000"
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
              />
            </label>
            <button className="btn btn-primary btn-block" disabled={busy || code.length !== 6}>
              {busy ? 'Sprawdzanie…' : 'Zaloguj się'}
            </button>
            <div className="row-between small">
              <button type="button" className="link-btn" onClick={() => { setStep('email'); setCode('') }}>
                ← Zmień adres
              </button>
              <button type="button" className="link-btn" onClick={requestCode} disabled={busy}>
                Wyślij kod ponownie
              </button>
            </div>
          </form>
        )}

        <details className="demo">
          <summary>Konta testowe</summary>
          <ul>
            {DEMO_ACCOUNTS.map(([role, mail]) => (
              <li key={mail}>
                <button
                  type="button"
                  className="link-btn"
                  onClick={() => {
                    setEmail(mail)
                    setStep('email')
                  }}
                >
                  {mail}
                </button>
                <span className="muted"> – {role}</span>
              </li>
            ))}
          </ul>
        </details>
      </div>
    </div>
  )
}
