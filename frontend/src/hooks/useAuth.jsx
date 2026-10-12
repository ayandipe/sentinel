/**
 * useAuth — demo-mode auth hook
 *
 * Provides an AuthContext + AuthProvider so App.jsx's PrivateRoute works.
 * In the hackathon demo, we auto-login a fake compliance officer so that
 * judges don't need to type credentials. The real login flow (via
 * /auth/login and /auth/me) is behind a feature flag.
 */

import { createContext, useContext, useState, useEffect } from 'react'

const AuthContext = createContext(null)

// ---- Feature flag: flip to true when the backend auth endpoints exist ----
const USE_REAL_AUTH = false

// ---- Demo user ----
const DEMO_USER = {
  id: 'demo-analyst-001',
  name: 'Demo Compliance Officer',
  email: 'compliance_officer@demo.bank',
  role: 'compliance_officer',
  bank: 'Zenith Bank',
}

// ============================================================
// Provider
// ============================================================

export function AuthProvider({ children }) {
  const [user, setUser] = useState(USE_REAL_AUTH ? null : DEMO_USER)
  const [loading, setLoading] = useState(USE_REAL_AUTH)

  useEffect(() => {
    if (!USE_REAL_AUTH) return

    const initAuth = async () => {
      const token = localStorage.getItem('access_token')
      if (token) {
        try {
          const { default: apiClient } = await import('../api/client')
          const response = await apiClient.get('/auth/me')
          setUser(response.data)
        } catch (error) {
          localStorage.removeItem('access_token')
          localStorage.removeItem('refresh_token')
        }
      }
      setLoading(false)
    }
    initAuth()
  }, [])

  const login = async (email, password) => {
    if (!USE_REAL_AUTH) {
      setUser(DEMO_USER)
      return DEMO_USER
    }
    const { default: apiClient } = await import('../api/client')
    const response = await apiClient.post('/auth/login', { email, password })
    const { access_token, refresh_token, user: userData } = response.data
    localStorage.setItem('access_token', access_token)
    localStorage.setItem('refresh_token', refresh_token)
    setUser(userData)
    return userData
  }

  const logout = () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    setUser(USE_REAL_AUTH ? null : DEMO_USER)  // stay logged in for demo
  }

  return (
    <AuthContext.Provider value={{ user, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  )
}

// ============================================================
// Hook
// ============================================================

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

export default useAuth