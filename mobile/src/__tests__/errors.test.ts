import { beforeAll, describe, expect, it, jest } from '@jest/globals';
import { createInstance, type TFunction } from 'i18next';
import { en } from '../i18n/locales/en';
import { AuthError } from '../lib/auth/AuthContext';
import { getErrorMessage } from '../lib/errors';

jest.mock('@/api/client', () => ({ useApiClient: jest.fn() }));
jest.mock('@/lib/config/ServerContext', () => ({ useServer: jest.fn() }));
jest.mock('../lib/auth/TokenStorage', () => ({
  getToken: jest.fn(),
  saveToken: jest.fn(),
  deleteToken: jest.fn(),
}));

let t: TFunction;

beforeAll(async () => {
  const i18n = createInstance();
  await i18n.init({ lng: 'en', resources: { en: { translation: en } } });
  t = i18n.t;
});

describe('getErrorMessage', () => {
  it('translates a known API error code', () => {
    expect(getErrorMessage(new AuthError(401, 'invalid_credentials'), t)).toBe(
      en.errors.invalid_credentials,
    );
  });

  it('falls back to the raw message for an unknown API error code', () => {
    expect(getErrorMessage(new AuthError(418, 'teapot'), t)).toBe('teapot');
  });

  it('falls back to the HTTP status when the API sent no code', () => {
    expect(getErrorMessage(new AuthError(500), t)).toBe('HTTP 500');
  });

  it('reports an unreachable server on a network failure', () => {
    expect(getErrorMessage(new TypeError('Network request failed'), t)).toBe(
      en.settings.adress.unreachable,
    );
  });

  it('returns a generic message for anything else', () => {
    expect(getErrorMessage(new Error('boom'), t)).toBe(en.error);
  });
});
