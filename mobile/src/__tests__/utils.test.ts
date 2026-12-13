import { describe, expect, it } from '@jest/globals';
import { cn } from '../lib/utils';
import { NAV_THEME, THEME } from '../lib/theme';

describe('cn', () => {
  it('joins classes and drops falsy values', () => {
    expect(cn('a', false && 'b', undefined, 'c')).toBe('a c');
  });

  it('lets the last Tailwind class win on conflicts', () => {
    expect(cn('p-2', 'p-4')).toBe('p-4');
  });
});

describe('theme', () => {
  it('builds the navigation themes from the palette', () => {
    for (const scheme of ['light', 'dark'] as const) {
      expect(NAV_THEME[scheme].colors.background).toBe(THEME[scheme].background);
      expect(NAV_THEME[scheme].colors.text).toBe(THEME[scheme].foreground);
      expect(NAV_THEME[scheme].colors.notification).toBe(THEME[scheme].destructive);
    }
    expect(NAV_THEME.dark.dark).toBe(true);
    expect(NAV_THEME.light.dark).toBe(false);
  });
});
