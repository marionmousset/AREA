import { createApiClient } from '@area/api-client';
import { useServer } from '@/lib/config/ServerContext';
import { useMemo } from 'react';
import { useAuth } from '@/lib/auth/AuthContext';

// The mobile app authenticates with a Bearer token, not a cookie: no credentials.
export function useApiClient() {
  const { apiUrl } = useServer();

  return useMemo(() => {
    return createApiClient(apiUrl, { credentials: 'omit' });
  }, [apiUrl]);
}

export function useAuthedApiClient() {
  const { apiUrl } = useServer();
  const { token } = useAuth();
  return useMemo(() => {
    const client = createApiClient(apiUrl, { credentials: 'omit' });
    client.use({
      onRequest({ request }) {
        if (token) request.headers.set('Authorization', `Bearer ${token}`);
        return request;
      },
    });
    return client;
  }, [apiUrl, token]);
}
