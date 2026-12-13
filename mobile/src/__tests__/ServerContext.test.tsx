import { beforeEach, describe, expect, it, jest } from '@jest/globals';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { ServerProvider, testApiUrl, useServer } from '../lib/config/ServerContext';
import { DEFAULT_API_URL, getApiUrl, resetApiUrl, saveApiUrl } from '../lib/config/ServerStorage';

jest.mock('../lib/config/ServerStorage', () => ({
  DEFAULT_API_URL: 'http://default:8080',
  getApiUrl: jest.fn(),
  saveApiUrl: jest.fn(() => Promise.resolve()),
  resetApiUrl: jest.fn(() => Promise.resolve()),
}));

const fetchMock = jest.fn<typeof fetch>();
globalThis.fetch = fetchMock as unknown as typeof fetch;
const getApiUrlMock = getApiUrl as jest.MockedFunction<typeof getApiUrl>;

const wrapper = ({ children }: { children: ReactNode }) => (
  <ServerProvider>{children}</ServerProvider>
);

beforeEach(() => {
  jest.clearAllMocks();
});

describe('testApiUrl', () => {
  it('calls /about.json on the normalized URL', async () => {
    fetchMock.mockResolvedValueOnce({ ok: true } as Response);
    expect(await testApiUrl(' http://host/ ')).toBe(true);
    expect(fetchMock.mock.calls[0][0]).toBe('http://host/about.json');
  });

  it('returns false when the server is unreachable', async () => {
    fetchMock.mockRejectedValueOnce(new Error('down'));
    expect(await testApiUrl('http://host')).toBe(false);
  });
});

describe('ServerProvider', () => {
  it('starts with the default URL when nothing is stored', async () => {
    getApiUrlMock.mockResolvedValueOnce(null);
    const { result } = await renderHook(() => useServer(), { wrapper });
    await waitFor(() => expect(result.current.isLoading).toBe(false));
    expect(result.current.apiUrl).toBe(DEFAULT_API_URL);
  });

  it('loads the stored URL', async () => {
    getApiUrlMock.mockResolvedValueOnce('http://stored:8080');
    const { result } = await renderHook(() => useServer(), { wrapper });
    await waitFor(() => expect(result.current.apiUrl).toBe('http://stored:8080'));
  });

  it('saves a normalized URL', async () => {
    getApiUrlMock.mockResolvedValueOnce(null);
    const { result } = await renderHook(() => useServer(), { wrapper });
    await waitFor(() => expect(result.current.isLoading).toBe(false));
    await act(() => result.current.setApiUrl(' https://api.example.com// '));
    expect(saveApiUrl).toHaveBeenCalledWith('https://api.example.com');
    expect(result.current.apiUrl).toBe('https://api.example.com');
  });

  it('rejects a URL without http(s)', async () => {
    getApiUrlMock.mockResolvedValueOnce(null);
    const { result } = await renderHook(() => useServer(), { wrapper });
    await waitFor(() => expect(result.current.isLoading).toBe(false));
    await expect(result.current.setApiUrl('ftp://nope')).rejects.toThrow('URL invalide');
    expect(saveApiUrl).not.toHaveBeenCalled();
  });

  it('resets to the default URL', async () => {
    getApiUrlMock.mockResolvedValueOnce('http://stored');
    const { result } = await renderHook(() => useServer(), { wrapper });
    await waitFor(() => expect(result.current.apiUrl).toBe('http://stored'));
    await act(() => result.current.resetApiUrlToDefault());
    expect(resetApiUrl).toHaveBeenCalled();
    expect(result.current.apiUrl).toBe(DEFAULT_API_URL);
  });

  it('throws when used outside the provider', async () => {
    jest.spyOn(console, 'error').mockImplementation(() => {});
    await expect(renderHook(() => useServer())).rejects.toThrow('ServerProvider');
  });
});
