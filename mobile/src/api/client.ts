import { createApiClient } from '@area/api-client';
import { useServer } from '../lib/config/ServerContext';
import { useMemo } from 'react';

export function useApiClient() {
  const { apiUrl } = useServer();

  return useMemo(() => {
    return createApiClient(apiUrl);
  }, [apiUrl]);
}
