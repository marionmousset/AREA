import { beforeEach, describe, expect, it, jest } from '@jest/globals';
import { renderHook } from '@testing-library/react-native';
import { createApiClient } from '@area/api-client';
import { useApiClient, useAuthedApiClient } from '../api/client';

const mockUse = jest.fn();
const mockAuth = { token: null as string | null };

jest.mock('@area/api-client', () => ({
  createApiClient: jest.fn(() => ({ use: mockUse })),
}));
jest.mock('@/lib/config/ServerContext', () => ({ useServer: () => ({ apiUrl: 'http://api' }) }));
jest.mock('@/lib/auth/AuthContext', () => ({ useAuth: () => mockAuth }));

type Middleware = { onRequest: (arg: { request: Request }) => Request };

function onRequest(): Middleware['onRequest'] {
  return (mockUse.mock.calls[0][0] as Middleware).onRequest;
}

beforeEach(() => {
  jest.clearAllMocks();
  mockAuth.token = null;
});

describe('useApiClient', () => {
  it('creates a client without cookies', async () => {
    await renderHook(() => useApiClient());
    expect(createApiClient).toHaveBeenCalledWith('http://api', { credentials: 'omit' });
  });
});

describe('useAuthedApiClient', () => {
  it('adds the Bearer token to requests', async () => {
    mockAuth.token = 'tok';
    await renderHook(() => useAuthedApiClient());
    const request = new Request('http://api/x');
    expect(onRequest()({ request }).headers.get('Authorization')).toBe('Bearer tok');
  });

  it('sends no Authorization header without a token', async () => {
    await renderHook(() => useAuthedApiClient());
    const request = new Request('http://api/x');
    expect(onRequest()({ request }).headers.get('Authorization')).toBeNull();
  });
});
