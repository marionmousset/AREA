import { beforeEach, describe, expect, it, jest } from '@jest/globals';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { AuthError, AuthProvider, useAuth } from '../lib/auth/AuthContext';
import { deleteToken, getToken, saveToken } from '../lib/auth/TokenStorage';

const mockPost = jest.fn<(...args: unknown[]) => Promise<any>>();
const mockServerState = { apiUrl: 'http://api', isLoading: false };

jest.mock('@/api/client', () => ({ useApiClient: () => ({ POST: mockPost }) }));
jest.mock('@/lib/config/ServerContext', () => ({ useServer: () => mockServerState }));
jest.mock('../lib/auth/TokenStorage', () => ({
  getToken: jest.fn(),
  saveToken: jest.fn(() => Promise.resolve()),
  deleteToken: jest.fn(() => Promise.resolve()),
}));

const fetchMock = jest.fn<typeof fetch>();
globalThis.fetch = fetchMock as unknown as typeof fetch;
const getTokenMock = getToken as jest.MockedFunction<typeof getToken>;

const user = {
  id: '1',
  username: 'ari',
  email: 'ari@area.dev',
  role: 'user',
  created_at: '2026-12-13T00:00:00Z',
};

const wrapper = ({ children }: { children: ReactNode }) => <AuthProvider>{children}</AuthProvider>;

async function renderAuth() {
  const hook = await renderHook(() => useAuth(), { wrapper });
  await waitFor(() => expect(hook.result.current.isLoading).toBe(false));
  return hook;
}

beforeEach(() => {
  jest.clearAllMocks();
  mockServerState.isLoading = false;
  getTokenMock.mockResolvedValue(null);
});

describe('AuthError', () => {
  it('uses the code as message, or the HTTP status', () => {
    expect(new AuthError(401, 'invalid_credentials').message).toBe('invalid_credentials');
    expect(new AuthError(500).message).toBe('HTTP 500');
  });
});

describe('AuthProvider bootstrap', () => {
  it('stays logged out without a stored token', async () => {
    const { result } = await renderAuth();
    expect(result.current.isAuthenticated).toBe(false);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('waits for the server URL before loading', async () => {
    mockServerState.isLoading = true;
    const { result } = await renderHook(() => useAuth(), { wrapper });
    expect(result.current.isLoading).toBe(true);
    expect(getToken).not.toHaveBeenCalled();
  });

  it('restores the session when /me accepts the stored token', async () => {
    getTokenMock.mockResolvedValue('tok');
    fetchMock.mockResolvedValueOnce({ ok: true, status: 200, json: async () => user } as Response);
    const { result } = await renderAuth();
    expect(fetchMock).toHaveBeenCalledWith('http://api/api/v1/auth/me', {
      headers: { Authorization: 'Bearer tok' },
    });
    expect(result.current.token).toBe('tok');
    expect(result.current.user).toEqual(user);
    expect(result.current.isAuthenticated).toBe(true);
  });

  it('deletes an expired token', async () => {
    getTokenMock.mockResolvedValue('old');
    fetchMock.mockResolvedValueOnce({ ok: false, status: 401 } as Response);
    const { result } = await renderAuth();
    expect(deleteToken).toHaveBeenCalled();
    expect(result.current.isAuthenticated).toBe(false);
  });

  it('keeps the token when the server answers another error', async () => {
    getTokenMock.mockResolvedValue('tok');
    fetchMock.mockResolvedValueOnce({ ok: false, status: 500 } as Response);
    const { result } = await renderAuth();
    expect(deleteToken).not.toHaveBeenCalled();
    expect(result.current.isAuthenticated).toBe(false);
  });

  it('keeps the token when the server is unreachable', async () => {
    getTokenMock.mockResolvedValue('tok');
    fetchMock.mockRejectedValueOnce(new TypeError('Network request failed'));
    const { result } = await renderAuth();
    expect(deleteToken).not.toHaveBeenCalled();
    expect(result.current.isAuthenticated).toBe(false);
  });
});

describe('login', () => {
  it('stores the token and the user', async () => {
    mockPost.mockResolvedValueOnce({
      response: { ok: true, status: 200 },
      data: { access_token: 'new', user },
    });
    const { result } = await renderAuth();
    await act(() => result.current.login('ari', 'pw'));
    expect(mockPost).toHaveBeenCalledWith('/api/v1/auth/login', {
      body: { identifier: 'ari', password: 'pw', client: 'mobile' },
    });
    expect(saveToken).toHaveBeenCalledWith('new');
    expect(result.current.isAuthenticated).toBe(true);
    expect(result.current.user).toEqual(user);
  });

  it('throws an AuthError with the API code', async () => {
    mockPost.mockResolvedValueOnce({
      response: { ok: false, status: 401 },
      error: { code: 'invalid_credentials' },
    });
    const { result } = await renderAuth();
    await expect(result.current.login('ari', 'bad')).rejects.toMatchObject({
      status: 401,
      code: 'invalid_credentials',
    });
  });

  it('reads a nested error code', async () => {
    mockPost.mockResolvedValueOnce({
      response: { ok: false, status: 403 },
      error: { error: { code: 'email_not_confirmed' } },
    });
    const { result } = await renderAuth();
    await expect(result.current.login('ari', 'pw')).rejects.toMatchObject({
      code: 'email_not_confirmed',
    });
  });

  it('throws when the response has no token', async () => {
    mockPost.mockResolvedValueOnce({ response: { ok: true, status: 200 }, data: {} });
    const { result } = await renderAuth();
    await expect(result.current.login('ari', 'pw')).rejects.toMatchObject({
      code: 'missing_access_token',
    });
    expect(saveToken).not.toHaveBeenCalled();
  });
});

describe('register', () => {
  it('calls the API without logging in', async () => {
    mockPost.mockResolvedValueOnce({ response: { ok: true, status: 201 } });
    const { result } = await renderAuth();
    await act(() => result.current.register('ari', 'ari@area.dev', 'pw'));
    expect(mockPost).toHaveBeenCalledWith('/api/v1/auth/register', {
      body: { username: 'ari', email: 'ari@area.dev', password: 'pw' },
    });
    expect(result.current.isAuthenticated).toBe(false);
  });

  it('throws an AuthError on failure', async () => {
    mockPost.mockResolvedValueOnce({
      response: { ok: false, status: 409 },
      error: { code: 'account_already_exists' },
    });
    const { result } = await renderAuth();
    await expect(result.current.register('ari', 'a@b.c', 'pw')).rejects.toBeInstanceOf(AuthError);
  });
});

describe('logout', () => {
  async function loggedIn() {
    mockPost.mockResolvedValueOnce({
      response: { ok: true, status: 200 },
      data: { access_token: 'tok', user },
    });
    const hook = await renderAuth();
    await act(() => hook.result.current.login('ari', 'pw'));
    return hook;
  }

  it('calls the API and clears the session', async () => {
    const { result } = await loggedIn();
    mockPost.mockResolvedValueOnce({ response: { ok: true, status: 204 } });
    await act(() => result.current.logout());
    expect(mockPost).toHaveBeenLastCalledWith('/api/v1/auth/logout', {
      headers: { Authorization: 'Bearer tok' },
    });
    expect(deleteToken).toHaveBeenCalled();
    expect(result.current.isAuthenticated).toBe(false);
    expect(result.current.user).toBeNull();
  });

  it('clears the session even if the server fails', async () => {
    const { result } = await loggedIn();
    mockPost.mockRejectedValueOnce(new Error('down'));
    await act(() => result.current.logout());
    expect(result.current.isAuthenticated).toBe(false);
  });

  it('skips the API call when not logged in', async () => {
    const { result } = await renderAuth();
    await act(() => result.current.logout());
    expect(mockPost).not.toHaveBeenCalled();
    expect(deleteToken).toHaveBeenCalled();
  });
});

describe('useAuth', () => {
  it('throws when used outside the provider', async () => {
    jest.spyOn(console, 'error').mockImplementation(() => {});
    await expect(renderHook(() => useAuth())).rejects.toThrow('AuthProvider');
  });
});
