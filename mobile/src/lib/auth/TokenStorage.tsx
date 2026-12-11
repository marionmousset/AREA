import * as SecureStore from 'expo-secure-store';

const KEY = 'auth_token';

export function saveToken(token: string): Promise<void> {
  return SecureStore.setItemAsync(KEY, token);
}

export function getToken(): Promise<string | null> {
  return SecureStore.getItemAsync(KEY);
}

export function deleteToken(): Promise<void> {
  return SecureStore.deleteItemAsync(KEY);
}
