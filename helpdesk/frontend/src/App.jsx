import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { useAuth } from './auth'
import Layout from './components/Layout'
import LoginPage from './pages/LoginPage'
import LinkLoginPage from './pages/LinkLoginPage'
import TicketListPage from './pages/TicketListPage'
import NewTicketPage from './pages/NewTicketPage'
import TicketDetailPage from './pages/TicketDetailPage'
import DashboardPage from './pages/DashboardPage'

function RequireAuth({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <div className="center-screen">Ładowanie…</div>
  if (!user) return <Navigate to="/logowanie" replace state={{ from: location.pathname }} />
  return <Layout>{children}</Layout>
}

function Home() {
  const { user } = useAuth()
  return <Navigate to={user.role_code === 'koordynator' ? '/panel' : '/zgloszenia'} replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/logowanie" element={<LoginPage />} />
      <Route path="/logowanie/link" element={<LinkLoginPage />} />
      <Route path="/" element={<RequireAuth><Home /></RequireAuth>} />
      <Route path="/panel" element={<RequireAuth><DashboardPage /></RequireAuth>} />
      <Route path="/zgloszenia" element={<RequireAuth><TicketListPage /></RequireAuth>} />
      <Route path="/zgloszenia/nowe" element={<RequireAuth><NewTicketPage /></RequireAuth>} />
      <Route path="/zgloszenia/:id" element={<RequireAuth><TicketDetailPage /></RequireAuth>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
