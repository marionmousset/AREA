import { createContext, useContext, useEffect, useState, ReactNode } from 'react';
import { DEFAULT_API_URL, getApiUrl, saveApiUrl, resetApiUrl } from './ServerStorage';

type ServerContextValue = {
  apiUrl: string;
  isLoading: boolean;
  setApiUrl: (url: string) => Promise<void>;
  resetApiUrlToDefault: () => Promise<void>;
};

const ServerContext = createContext<ServerContextValue | undefined>(undefined);

function normalize(url: string): string {
  return url.trim().replace(/\/+$/, '');
}

export async function testApiUrl(url: string): Promise<boolean> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 5000);
  try {
    const res = await fetch(`${normalize(url)}/about.json`, { signal: controller.signal });
    return res.ok;
  } catch {
    return false;
  } finally {
    clearTimeout(timeout);
  }
}

export function ServerProvider({ children }: { children: ReactNode }) {
  const [apiUrl, setApiUrlState] = useState(DEFAULT_API_URL);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    getApiUrl()
      .then((stored) => {
        if (stored) setApiUrlState(stored);
      })
      .finally(() => setIsLoading(false));
  }, []);

  async function setApiUrl(url: string) {
    const clean = normalize(url);
    if (!/^https?:\/\/.+/.test(clean)) {
      throw new Error('URL invalide (doit commencer par http:// ou https://)');
    }
    await saveApiUrl(clean);
    setApiUrlState(clean);
  }

  async function resetApiUrlToDefault() {
    await resetApiUrl();
    setApiUrlState(DEFAULT_API_URL);
  }

  return (
    <ServerContext.Provider value={{ apiUrl, isLoading, setApiUrl, resetApiUrlToDefault }}>
      {children}
    </ServerContext.Provider>
  );
}

export function useServer() {
  const ctx = useContext(ServerContext);
  if (!ctx) throw new Error('useServer doit être utilisé dans ServerProvider');
  return ctx;
}
