import { AuthError } from './auth/AuthContext';
import { TFunction } from 'i18next';

export function getErrorMessage(error: unknown, t: TFunction): string {
  if (error instanceof AuthError) {
    return t(`errors.${error.code}`, { defaultValue: error.message });
  }
  if (error instanceof TypeError) return t('settings.adress.unreachable');
  return t('error');
}
