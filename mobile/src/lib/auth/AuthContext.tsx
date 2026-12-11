import { createContext, useContext, useEffect, useState, ReactNode } from 'react';
import { useServer } from '@/lib/config/ServerContext';
import { deleteToken, getToken, saveToken } from './TokenStorage';
import { useApiClient } from '@/api/client';

export type User = {
  id: string;
  username: string | null;
  email: string;
  role: string;
  created_at: string;
};

type AuthContextValue = {
  token: string | null;
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (identifier: string, password: string) => Promise<void>;
  register: (username: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
};

export class AuthError extends Error {
  constructor(
    public status: number,
    public code?: string,
  ) {
    super(code ?? `HTTP ${status}`);
  }
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const { apiUrl, isLoading: isServerLoading } = useServer();
  const api = useApiClient();
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Au démarrage (et quand l'URL du serveur est chargée) : relit le token et le valide avec /me.
  useEffect(() => {
    if (isServerLoading) return;
    let cancelled = false;

    async function bootstrap() {
      try {
        const stored = await getToken();
        if (!stored) return;
        const res = await fetch(`${apiUrl}/api/v1/auth/me`, {
          headers: { Authorization: `Bearer ${stored}` },
        });
        if (res.ok) {
          const me: User = await res.json();
          if (!cancelled) {
            setToken(stored);
            setUser(me);
          }
        } else if (res.status === 401) {
          await deleteToken();
        }
      } catch {
        // Serveur injoignable : on reste déconnecté sans supprimer le token.
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }
    bootstrap();
    return () => {
      cancelled = true;
    };
  }, [apiUrl, isServerLoading]);

  async function login(identifier: string, password: string) {
    const res = await api.POST('/api/v1/auth/login', {
      body: { identifier, password, client: 'mobile' },
    });
    if (!res.response.ok) {
      const body = res.error as any;
      throw new AuthError(res.response.status, body?.code ?? body?.error?.code);
    }
    if (!res.data?.access_token) {
      throw new AuthError(res.response.status, 'missing_access_token');
    }
    await saveToken(res.data.access_token);
    setToken(res.data.access_token);
    setUser(res.data.user);
  }

  async function register(username: string, email: string, password: string) {
    const res = await api.POST('/api/v1/auth/register', { body: { username, email, password } });
    if (!res.response.ok) {
      const body = res.error as any;
      throw new AuthError(res.response.status, body?.code ?? body?.error?.code);
    }
    // Pas de token ici : le compte doit d'abord être confirmé par email.
  }

  async function logout() {
    try {
      if (token) {
        await api.POST('/api/v1/auth/logout', { headers: { Authorization: `Bearer ${token}` } });
      }
    } catch {
      // On déconnecte localement même si le serveur ne répond pas.
    } finally {
      await deleteToken();
      setToken(null);
      setUser(null);
    }
  }

  return (
    <AuthContext.Provider
      value={{ token, user, isAuthenticated: token !== null, isLoading, login, logout, register }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth doit être utilisé dans AuthProvider');
  return ctx;
}
