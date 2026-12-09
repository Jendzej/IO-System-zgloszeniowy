import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'

export default function LinkLoginPage() {
  const [params] = useSearchParams()
  const { login } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const started = useRef(false)

  useEffect(() => {
    if (started.current) return
    started.current = true
    const token = params.get('token')
    if (!token) {
      setError('Brak tokenu w linku logowania.')
      return
    }
    api('/auth/verify-link', { method: 'POST', body: { token } })
      .then(async (session) => {
        await login(session)
        navigate('/', { replace: true })
      })
      .catch((e) => setError(e.message))
  }, [params, login, navigate])

  return (
    <div className="login-page">
      <div className="login-card">
        {error ? (
          <>
            <h2>Nie udało się zalogować</h2>
            <p className="muted">{error}</p>
            <Link className="btn btn-primary" to="/logowanie">
              Przejdź do logowania
            </Link>
          </>
        ) : (
          <p>Logowanie…</p>
        )}
      </div>
    </div>
  )
}
