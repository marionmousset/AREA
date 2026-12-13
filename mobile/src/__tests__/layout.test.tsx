import { describe, expect, it, jest } from '@jest/globals';
import { render, screen } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import RootLayout from '../app/_layout';

jest.mock('../../global.css', () => ({}));
jest.mock('@/lib/config/ServerContext', () => ({
  ServerProvider: ({ children }: { children: ReactNode }) => children,
}));
jest.mock('@/lib/auth/AuthContext', () => ({
  AuthProvider: ({ children }: { children: ReactNode }) => children,
}));
jest.mock('@rn-primitives/portal', () => ({ PortalHost: () => null }));
jest.mock('expo-status-bar', () => ({ StatusBar: () => null }));
jest.mock('expo-router', () => {
  const { Text } = jest.requireActual('react-native') as typeof import('react-native');
  return { Stack: () => <Text>stack</Text> };
});
jest.mock('expo-router/react-navigation', () => ({
  ...(jest.requireActual('expo-router/react-navigation') as object),
  ThemeProvider: ({ children }: { children: ReactNode }) => children,
}));

describe('RootLayout', () => {
  it('renders the navigation stack inside the providers', async () => {
    await render(<RootLayout />);
    expect(screen.getByText('stack')).toBeTruthy();
  });
});
