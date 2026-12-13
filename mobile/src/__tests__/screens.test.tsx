import { beforeAll, beforeEach, describe, expect, it, jest } from '@jest/globals';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import i18n from '../i18n';
import { en } from '../i18n/locales/en';
import { AuthError } from '../lib/auth/AuthContext';
import Index from '../app/index';
import Login from '../app/login';
import Register from '../app/register';
import SettingsScreen from '../app/settings';
import PreferencesScreen from '../app/(tabs)/preferences';
import LogoutScreen from '../app/(tabs)/logout';
import TabsLayout from '../app/(tabs)/_layout';

const mockReplace = jest.fn();
const mockAuth = {
  isLoading: false,
  isAuthenticated: false,
  login: jest.fn<(identifier: string, password: string) => Promise<void>>(),
  register: jest.fn<(username: string, email: string, password: string) => Promise<void>>(),
  logout: jest.fn<() => Promise<void>>(),
};
const mockTabPress: { listener?: (e: { preventDefault: () => void }) => void } = {};

jest.mock('@/lib/auth/AuthContext', () => ({
  ...(jest.requireActual('@/lib/auth/AuthContext') as object),
  useAuth: () => mockAuth,
}));
jest.mock('@/lib/server', () => ({
  getServerUrl: jest.fn(() => Promise.resolve(null)),
  setServerUrl: jest.fn(),
  isUrlReachable: jest.fn(),
}));
jest.mock('expo-router', () => {
  const { Text: RNText } = jest.requireActual('react-native') as typeof import('react-native');
  const Tabs = ({ children }: { children: ReactNode }) => <>{children}</>;
  Tabs.Screen = function TabScreen({
    name,
    options,
    listeners,
  }: {
    name: string;
    options: { title: string };
    listeners?: { tabPress: (e: { preventDefault: () => void }) => void };
  }) {
    if (listeners) mockTabPress.listener = listeners.tabPress;
    return <RNText testID={`tab-${name}`}>{options.title}</RNText>;
  };
  return {
    useRouter: () => ({ replace: mockReplace }),
    Redirect: ({ href }: { href: string }) => <RNText>{`redirect:${href}`}</RNText>,
    Link: ({ children }: { children: ReactNode }) => <>{children}</>,
    Tabs,
  };
});

beforeAll(async () => {
  await i18n.changeLanguage('en');
});

beforeEach(() => {
  jest.clearAllMocks();
  mockAuth.isLoading = false;
  mockAuth.isAuthenticated = false;
  mockTabPress.listener = undefined;
});

describe('Index', () => {
  it('shows a loader while the session loads', async () => {
    mockAuth.isLoading = true;
    await render(<Index />);
    expect(screen.getByText(en.loading)).toBeTruthy();
  });

  it('redirects to login when logged out', async () => {
    await render(<Index />);
    expect(screen.getByText('redirect:/login')).toBeTruthy();
  });

  it('redirects to services when logged in', async () => {
    mockAuth.isAuthenticated = true;
    await render(<Index />);
    expect(screen.getByText('redirect:/services')).toBeTruthy();
  });
});

describe('Login', () => {
  async function fillAndSubmit() {
    await render(<Login />);
    await fireEvent.changeText(screen.getByPlaceholderText(en.login.email.placeholder), 'ari');
    await fireEvent.changeText(screen.getByPlaceholderText(en.login.password.placeholder), 'pw');
    await fireEvent.press(screen.getByRole('button'));
  }

  it('logs in and goes home', async () => {
    mockAuth.login.mockResolvedValueOnce();
    await fillAndSubmit();
    expect(mockAuth.login).toHaveBeenCalledWith('ari', 'pw');
    expect(mockReplace).toHaveBeenCalledWith('/');
  });

  it('shows an error when the login fails', async () => {
    mockAuth.login.mockRejectedValueOnce(new AuthError(401, 'invalid_credentials'));
    await fillAndSubmit();
    await waitFor(() => expect(screen.getByText(en.settings.adress.unreachable)).toBeTruthy());
    expect(mockReplace).not.toHaveBeenCalled();
  });
});

describe('Register', () => {
  async function fillAndSubmit() {
    await render(<Register />);
    await fireEvent.changeText(screen.getByPlaceholderText(en.register.email.placeholder), 'a@b.c');
    await fireEvent.changeText(
      screen.getByPlaceholderText(en.register.username.placeholder),
      'ari',
    );
    await fireEvent.changeText(screen.getByPlaceholderText(en.register.password.placeholder), 'pw');
    await fireEvent.press(screen.getByRole('button'));
  }

  it('shows the success message', async () => {
    mockAuth.register.mockResolvedValueOnce();
    await fillAndSubmit();
    expect(mockAuth.register).toHaveBeenCalledWith('ari', 'a@b.c', 'pw');
    await waitFor(() => expect(screen.getByText(en.register.success)).toBeTruthy());
  });

  it('shows the translated API error', async () => {
    mockAuth.register.mockRejectedValueOnce(new AuthError(409, 'account_already_exists'));
    await fillAndSubmit();
    await waitFor(() => expect(screen.getByText(en.errors.account_already_exists)).toBeTruthy());
  });

  it('shows the loader while registering', async () => {
    let resolve: () => void = () => {};
    mockAuth.register.mockReturnValueOnce(new Promise<void>((r) => (resolve = r)));
    await render(<Register />);
    const pressing = fireEvent.press(screen.getByRole('button'));
    await waitFor(() => expect(screen.getByText(en.settings.adress.loading)).toBeTruthy());
    await act(async () => {
      resolve();
      await pressing;
    });
  });
});

describe('settings screens', () => {
  it('renders the settings form on both screens', async () => {
    await render(<SettingsScreen />);
    expect(screen.getByText(en.settings.title)).toBeTruthy();
    await render(<PreferencesScreen />);
    expect(screen.getByText(en.settings.title)).toBeTruthy();
  });

  it('renders nothing for the logout tab', async () => {
    await render(<LogoutScreen />);
    expect(screen.toJSON()).toBeNull();
  });
});

describe('TabsLayout', () => {
  it('shows a loader while the session loads', async () => {
    mockAuth.isLoading = true;
    await render(<TabsLayout />);
    expect(screen.getByText(en.loading)).toBeTruthy();
  });

  it('redirects to login when logged out', async () => {
    await render(<TabsLayout />);
    expect(screen.getByText('redirect:/login')).toBeTruthy();
  });

  it('shows the three tabs when logged in', async () => {
    mockAuth.isAuthenticated = true;
    await render(<TabsLayout />);
    expect(screen.getByText(en.tabs.services)).toBeTruthy();
    expect(screen.getByText(en.tabs.settings)).toBeTruthy();
    expect(screen.getByText(en.tabs.logout)).toBeTruthy();
  });

  it('logs out and goes to login on the logout tab', async () => {
    mockAuth.isAuthenticated = true;
    mockAuth.logout.mockResolvedValueOnce();
    await render(<TabsLayout />);
    const preventDefault = jest.fn();
    mockTabPress.listener?.({ preventDefault });
    expect(preventDefault).toHaveBeenCalled();
    await waitFor(() => expect(mockReplace).toHaveBeenCalledWith('/login'));
    expect(mockAuth.logout).toHaveBeenCalled();
  });
});
