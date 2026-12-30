import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { api, type Identity, type Token } from './api'

type Session = { token: string; user: Identity }
const Context = createContext<{
  session: Session | null; login(email: string, password: string): Promise<void>;
  logout(): Promise<void>; update(user: Identity): void
} | null>(null)

export function SessionProvider({children}: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const query = useQueryClient()
  useEffect(() => {
    const expire = () => {
      setSession(null)
      void query.cancelQueries({ queryKey: ['private'] })
      query.removeQueries({ queryKey: ['private'] })
    }
    window.addEventListener('arenax-session-expired', expire)
    return () => window.removeEventListener('arenax-session-expired', expire)
  }, [query])
  return <Context.Provider value={{
    session,
    async login(email, password) {
      const result = await api<Token>('/auth/login', {method: 'POST', body: {email, password}})
      const user = await api<Identity>('/me', {token: result.access_token})
      query.removeQueries({queryKey:['private']})
      setSession({ token: result.access_token, user })
    },
    async logout() {
      try { if (session) await api('/auth/logout', { method:'POST', token: session.token }) }
      finally { window.dispatchEvent(new Event('arenax-session-expired')) }
    },
    update(user) { setSession(current => current && { ...current, user }) },
  }}>{children}</Context.Provider>
}
export function useSession() {
  const value = useContext(Context)
  if (!value) throw new Error('Session provider unavailable')
  return value
}
