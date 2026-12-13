import { beforeAll, describe, expect, it, jest } from '@jest/globals';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import i18n from '../i18n';
import { en } from '../i18n/locales/en';
import EmptyState from '../components/empty-state';
import ErrorState from '../components/error-state';
import LoadingState from '../components/loading-state';
import SettingsForm from '../components/settings-form';
import { getServerUrl, isUrlReachable, setServerUrl } from '../lib/server';

jest.mock('../lib/server', () => ({
  getServerUrl: jest.fn(() => Promise.resolve('http://saved')),
  setServerUrl: jest.fn(() => Promise.resolve()),
  isUrlReachable: jest.fn(),
}));

const reachableMock = isUrlReachable as jest.MockedFunction<typeof isUrlReachable>;
const getServerUrlMock = getServerUrl as jest.MockedFunction<typeof getServerUrl>;

beforeAll(async () => {
  await i18n.changeLanguage('en');
});

describe('EmptyState', () => {
  it('shows the title only', async () => {
    await render(<EmptyState title="Nothing" />);
    expect(screen.getByText('Nothing')).toBeTruthy();
    expect(screen.queryByRole('button')).toBeNull();
  });

  it('shows the description and the action', async () => {
    const onAction = jest.fn();
    await render(
      <EmptyState title="Nothing" description="Add one" actionLabel="Add" onAction={onAction} />,
    );
    expect(screen.getByText('Add one')).toBeTruthy();
    await fireEvent.press(screen.getByRole('button'));
    expect(onAction).toHaveBeenCalled();
  });
});

describe('ErrorState', () => {
  it('shows the message without retry', async () => {
    await render(<ErrorState message="Boom" />);
    expect(screen.getByText(en.error)).toBeTruthy();
    expect(screen.getByText('Boom')).toBeTruthy();
    expect(screen.queryByText(en.retry)).toBeNull();
  });

  it('calls onRetry', async () => {
    const onRetry = jest.fn();
    await render(<ErrorState message="Boom" onRetry={onRetry} />);
    await fireEvent.press(screen.getByText(en.retry));
    expect(onRetry).toHaveBeenCalled();
  });
});

describe('LoadingState', () => {
  it('shows the default message', async () => {
    await render(<LoadingState />);
    expect(screen.getByText(en.loading)).toBeTruthy();
  });

  it('shows a custom message', async () => {
    await render(<LoadingState message="Please wait" />);
    expect(screen.getByText('Please wait')).toBeTruthy();
  });
});

describe('SettingsForm', () => {
  it('prefills the saved URL', async () => {
    await render(<SettingsForm />);
    await waitFor(() => expect(screen.getByDisplayValue('http://saved')).toBeTruthy());
  });

  it('starts empty when nothing is saved', async () => {
    getServerUrlMock.mockResolvedValueOnce(null);
    await render(<SettingsForm />);
    await waitFor(() =>
      expect(screen.getByPlaceholderText(en.settings.adress.placeholder).props.value).toBe(''),
    );
  });

  it('saves a reachable URL without trailing slashes', async () => {
    reachableMock.mockResolvedValueOnce(true);
    await render(<SettingsForm />);
    await fireEvent.changeText(
      screen.getByPlaceholderText(en.settings.adress.placeholder),
      ' http://new:8080/ ',
    );
    await fireEvent.press(screen.getByText(en.settings.adress.button));
    await waitFor(() => expect(screen.getByText(en.settings.adress.saved)).toBeTruthy());
    expect(setServerUrl).toHaveBeenCalledWith('http://new:8080');
  });

  it('shows an error for an unreachable URL', async () => {
    reachableMock.mockResolvedValueOnce(false);
    await render(<SettingsForm />);
    await fireEvent.changeText(
      screen.getByPlaceholderText(en.settings.adress.placeholder),
      'http://down',
    );
    await fireEvent.press(screen.getByText(en.settings.adress.button));
    await waitFor(() => expect(screen.getByText(en.settings.adress.unreachable)).toBeTruthy());
  });

  it('shows the loading state while checking', async () => {
    let resolve: (value: boolean) => void = () => {};
    reachableMock.mockReturnValueOnce(new Promise((r) => (resolve = r)));
    await render(<SettingsForm />);
    await fireEvent.changeText(
      screen.getByPlaceholderText(en.settings.adress.placeholder),
      'http://slow',
    );
    const pressing = fireEvent.press(screen.getByText(en.settings.adress.button));
    await waitFor(() => expect(screen.getByText(en.settings.adress.loading)).toBeTruthy());
    await act(async () => {
      resolve(false);
      await pressing;
    });
  });
});
