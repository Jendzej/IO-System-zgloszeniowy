import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'

export default function Layout({ children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const isCoord = user.role_code === 'koordynator'
  const isReporter = user.role_code === 'zglaszajacy'

  return (
    <div className="app">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand" onClick={() => navigate('/')}>
            <span className="brand-logo">IT</span>
            <span>System zgłoszeń IT</span>
          </div>
          <nav className="nav">
            {isCoord && <NavLink to="/panel">Panel koordynatora</NavLink>}
            <NavLink to="/zgloszenia" end>
              {isReporter ? 'Moje zgłoszenia' : isCoord ? 'Wszystkie zgłoszenia' : 'Moje zadania'}
            </NavLink>
            {isReporter && (
              <NavLink to="/zgloszenia/nowe" className="nav-cta">
                + Nowe zgłoszenie
              </NavLink>
            )}
          </nav>
          <div className="userbox">
            <div className="userbox-text">
              <strong>{user.full_name}</strong>
              <span>{user.role_label}</span>
            </div>
            <button
              className="btn btn-ghost btn-sm"
              onClick={() => {
                logout()
                navigate('/logowanie')
              }}
            >
              Wyloguj
            </button>
          </div>
        </div>
      </header>
      <main className="container">{children}</main>
    </div>
  )
}
