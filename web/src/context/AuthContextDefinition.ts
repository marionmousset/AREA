import { createContext } from 'react'

export interface AuthContextValue {
  isAuthenticated: boolean
  setAuthenticated: (value: boolean) => void
}

export const AuthContext = createContext<AuthContextValue | null>(null)