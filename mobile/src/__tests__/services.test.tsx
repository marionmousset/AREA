import { beforeAll, beforeEach, describe, expect, it, jest } from '@jest/globals';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import { Alert } from 'react-native';
import * as WebBrowser from 'expo-web-browser';
import i18n from '../i18n';
import { en } from '../i18n/locales/en';
import ServicesScreen from '../app/(tabs)/services';

type Result = { data?: unknown; error?: unknown };
const mockGet = jest.fn<(path: string, init?: unknown) => Promise<Result>>();
const mockDelete = jest.fn<(path: string, init?: unknown) => Promise<Result>>();
const mockApi = { GET: mockGet, DELETE: mockDelete };

jest.mock('@/api/client', () => ({ useAuthedApiClient: () => mockApi }));
jest.mock('expo-web-browser', () => ({
  openAuthSessionAsync: jest.fn(() => Promise.resolve({ type: 'success' })),
}));

const services = [
  {
    id: 'weather',
    oauth: false,
    actions: [{ type: 'weather.temperature_above', description: 'Hot' }],
    reactions: [],
  },
  {
    id: 'github',
    oauth: true,
    actions: [],
    reactions: [{ type: 'github.create_issue', description: 'Issue' }],
  },
  { id: 'gmail', oauth: true, actions: [], reactions: [] },
];

function mockBackend({
  about = { data: { services } } as Result,
  subs = { data: [{ service_id: 'github', connected: true }] } as Result,
  authorize = { data: { url: 'https://oauth' } } as Result,
} = {}) {
  mockGet.mockImplementation(async (path) => {
    if (path === '/about.json') return about;
    if (path === '/api/v1/subscriptions') return subs;
    return authorize;
  });
}

beforeAll(async () => {
  await i18n.changeLanguage('en');
});

beforeEach(() => {
  jest.clearAllMocks();
  jest.spyOn(Alert, 'alert').mockImplementation(() => {});
  mockDelete.mockResolvedValue({});
});

async function renderLoaded() {
  await render(<ServicesScreen />);
  await waitFor(() => expect(screen.getByText('weather')).toBeTruthy());
}

describe('ServicesScreen', () => {
  it('lists the services with their connection status', async () => {
    mockBackend();
    await renderLoaded();
    expect(screen.getByText(en.services.noAuthNeeded)).toBeTruthy();
    expect(screen.getByText(en.services.connected)).toBeTruthy();
    expect(screen.getByText(en.services.notConnected)).toBeTruthy();
    expect(screen.getByText('1 actions - 0 reactions')).toBeTruthy();
  });

  it('shows the empty state', async () => {
    mockBackend({ about: { data: { services: [] } } });
    await render(<ServicesScreen />);
    await waitFor(() => expect(screen.getByText(en.services.empty)).toBeTruthy());
  });

  it('shows the error state and retries', async () => {
    mockBackend({ about: { error: new TypeError('Network request failed') } });
    await render(<ServicesScreen />);
    await waitFor(() => expect(screen.getByText(en.settings.adress.unreachable)).toBeTruthy());
    mockBackend();
    await fireEvent.press(screen.getByText(en.retry));
    await waitFor(() => expect(screen.getByText('weather')).toBeTruthy());
  });

  it('shows the error state when subscriptions fail', async () => {
    mockBackend({ subs: { error: new Error('boom') } });
    await render(<ServicesScreen />);
    await waitFor(() => expect(screen.getByText(en.retry)).toBeTruthy());
  });

  it('opens the details of a service and closes them', async () => {
    mockBackend();
    await renderLoaded();
    await fireEvent.press(screen.getByText('weather'));
    expect(screen.getByText('weather.temperature_above')).toBeTruthy();
    expect(screen.getByText(en.services.none)).toBeTruthy();
    expect(screen.queryByText(en.services.connect)).toBeNull();
    await fireEvent.press(screen.getByText(en.services.close));
    expect(screen.queryByText('weather.temperature_above')).toBeNull();
  });

  it('connects a service through OAuth', async () => {
    mockBackend();
    await renderLoaded();
    await fireEvent.press(screen.getByText('gmail'));
    await fireEvent.press(screen.getByText(en.services.connect));
    await waitFor(() =>
      expect(WebBrowser.openAuthSessionAsync).toHaveBeenCalledWith(
        'https://oauth',
        'mobile://services',
      ),
    );
    expect(mockGet).toHaveBeenCalledWith('/api/v1/subscriptions/{service_id}/authorize', {
      params: { path: { service_id: 'gmail' }, query: { format: 'json' } },
    });
  });

  it('alerts when the OAuth URL cannot be fetched', async () => {
    mockBackend({ authorize: { error: new Error('boom') } });
    await renderLoaded();
    await fireEvent.press(screen.getByText('gmail'));
    await fireEvent.press(screen.getByText(en.services.connect));
    await waitFor(() => expect(Alert.alert).toHaveBeenCalledWith(en.error, en.error));
    expect(WebBrowser.openAuthSessionAsync).not.toHaveBeenCalled();
  });

  it('disconnects a connected service', async () => {
    mockBackend();
    await renderLoaded();
    await fireEvent.press(screen.getByText('github'));
    expect(screen.getByText('github.create_issue')).toBeTruthy();
    await fireEvent.press(screen.getByText(en.services.disconnect));
    await waitFor(() =>
      expect(mockDelete).toHaveBeenCalledWith('/api/v1/subscriptions/{service_id}', {
        params: { path: { service_id: 'github' } },
      }),
    );
  });

  it('alerts when the disconnection fails', async () => {
    mockBackend();
    mockDelete.mockResolvedValueOnce({ error: new Error('boom') });
    await renderLoaded();
    await fireEvent.press(screen.getByText('github'));
    await fireEvent.press(screen.getByText(en.services.disconnect));
    await waitFor(() => expect(Alert.alert).toHaveBeenCalled());
  });
});
