import { AuthError } from './auth/AuthContext';
import type { TFunction } from 'i18next';

export function getErrorMessage(error: unknown, t: TFunction): string {
  if (error instanceof AuthError) {
    return t(`errors.${error.code}`, { defaultValue: error.message });
  }
  // fetch rejects with this TypeError when the request never reaches the server.
  // Any other TypeError is a bug in our code, not a network problem.
  if (error instanceof TypeError && error.message.includes('Network request failed')) {
    return t('settings.adress.unreachable');
  }
  return t('error');
}
