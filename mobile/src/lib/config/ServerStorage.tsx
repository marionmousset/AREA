import * as SecureStore from 'expo-secure-store';

const KEY = 'api_url';

export const DEFAULT_API_URL =
  process.env.EXPO_PUBLIC_API_URL ?? 'http://10.0.2.2:8080';

export function saveApiUrl(url: string): Promise<void> {
  return SecureStore.setItemAsync(KEY, url);
}

export function getApiUrl(): Promise<string | null> {
  return SecureStore.getItemAsync(KEY);
}

export function resetApiUrl(): Promise<void> {
  return SecureStore.deleteItemAsync(KEY);
}