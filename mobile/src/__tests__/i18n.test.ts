import { en } from '../i18n/locales/en';
import { fr } from '../i18n/locales/fr';

// Returns every key path of a translation object, e.g. "settings.adress.title".
function keyPaths(obj: object, prefix = ''): string[] {
    return Object.entries(obj).flatMap(([key, value]) => {
        const path = prefix ? `${prefix}.${key}` : key;
        return typeof value === 'object' && value !== null
            ? keyPaths(value, path)
            : [path];
    });
}

describe('i18n', () => {
    it('has the same keys in English and French', () => {
        expect(keyPaths(fr).sort()).toEqual(keyPaths(en).sort());
    });

    it('has no empty translation', () => {
        for (const locale of [en, fr]) {
        for (const path of keyPaths(locale)) {
            const value = path
            .split('.')
            .reduce<unknown>((node, key) => (node as Record<string, unknown>)[key], locale);
            expect(value).not.toBe('');
        }
        }
    });
});