import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api, getToken, setToken } from './api'

const AuthContext = createContext(null)
const MetaContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [meta, setMeta] = useState(null)
  const [loading, setLoading] = useState(!!getToken())

  const loadSession = useCallback(async () => {
    if (!getToken()) {
      setLoading(false)
      return
    }
    try {
      const [me, m] = await Promise.all([api('/auth/me'), api('/meta')])
      setUser(me)
      setMeta(m)
    } catch {
      setToken(null)
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadSession()
    const onLogout = () => {
      setUser(null)
      setMeta(null)
    }
    window.addEventListener('helpdesk:logout', onLogout)
    return () => window.removeEventListener('helpdesk:logout', onLogout)
  }, [loadSession])

  const login = async (session) => {
    setToken(session.access_token)
    setLoading(true)
    await loadSession()
  }

  const logout = () => {
    setToken(null)
    setUser(null)
    setMeta(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      <MetaContext.Provider value={meta}>{children}</MetaContext.Provider>
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)

export function useMeta() {
  const meta = useContext(MetaContext)
  const statusOf = (code) => meta?.statuses.find((s) => s.code === code) || { code, label: code, color: '#64748b' }
  const priorityOf = (code) => meta?.priorities.find((p) => p.code === code) || { code, label: code, color: '#64748b' }
  return { meta, statusOf, priorityOf }
}
