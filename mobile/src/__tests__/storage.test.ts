import { beforeEach, describe, expect, it, jest } from '@jest/globals';
import * as SecureStore from 'expo-secure-store';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { deleteToken, getToken, saveToken } from '../lib/auth/TokenStorage';
import { DEFAULT_API_URL, getApiUrl, resetApiUrl, saveApiUrl } from '../lib/config/ServerStorage';
import { getServerUrl, isUrlReachable, setServerUrl } from '../lib/server';

jest.mock('expo-secure-store', () => ({
  setItemAsync: jest.fn(() => Promise.resolve()),
  getItemAsync: jest.fn(() => Promise.resolve('stored')),
  deleteItemAsync: jest.fn(() => Promise.resolve()),
}));

jest.mock('@react-native-async-storage/async-storage', () => ({
  __esModule: true,
  default: {
    getItem: jest.fn(() => Promise.resolve('http://saved')),
    setItem: jest.fn(() => Promise.resolve()),
  },
}));

const fetchMock = jest.fn<typeof fetch>();
globalThis.fetch = fetchMock as unknown as typeof fetch;

beforeEach(() => {
  jest.clearAllMocks();
});

describe('TokenStorage', () => {
  it('saves, reads and deletes the auth token', async () => {
    await saveToken('abc');
    expect(SecureStore.setItemAsync).toHaveBeenCalledWith('auth_token', 'abc');
    expect(await getToken()).toBe('stored');
    expect(SecureStore.getItemAsync).toHaveBeenCalledWith('auth_token');
    await deleteToken();
    expect(SecureStore.deleteItemAsync).toHaveBeenCalledWith('auth_token');
  });
});

describe('ServerStorage', () => {
  it('has a default API URL', () => {
    expect(DEFAULT_API_URL).toMatch(/^https?:\/\//);
  });

  it('saves, reads and resets the API URL', async () => {
    await saveApiUrl('http://x');
    expect(SecureStore.setItemAsync).toHaveBeenCalledWith('api_url', 'http://x');
    expect(await getApiUrl()).toBe('stored');
    await resetApiUrl();
    expect(SecureStore.deleteItemAsync).toHaveBeenCalledWith('api_url');
  });
});

describe('server', () => {
  it('reads and writes the server URL', async () => {
    expect(await getServerUrl()).toBe('http://saved');
    await setServerUrl('http://new');
    expect(AsyncStorage.setItem).toHaveBeenCalledWith('serverUrl', 'http://new');
  });

  it('returns true when /about.json answers OK, trimming the URL', async () => {
    fetchMock.mockResolvedValueOnce({ ok: true } as Response);
    expect(await isUrlReachable('  http://host:8080/// ')).toBe(true);
    expect(fetchMock.mock.calls[0][0]).toBe('http://host:8080/about.json');
  });

  it('returns false on a non-OK response', async () => {
    fetchMock.mockResolvedValueOnce({ ok: false } as Response);
    expect(await isUrlReachable('http://host')).toBe(false);
  });

  it('returns false when the request fails', async () => {
    fetchMock.mockRejectedValueOnce(new TypeError('Network request failed'));
    expect(await isUrlReachable('http://host')).toBe(false);
  });

  it('aborts the request after the timeout', async () => {
    jest.useFakeTimers();
    fetchMock.mockImplementationOnce(
      (_url, init) =>
        new Promise((_resolve, reject) => {
          init?.signal?.addEventListener('abort', () => reject(new Error('aborted')));
        }),
    );
    const result = isUrlReachable('http://slow');
    jest.advanceTimersByTime(5000);
    expect(await result).toBe(false);
    jest.useRealTimers();
  });
});
