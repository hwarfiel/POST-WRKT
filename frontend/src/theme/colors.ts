/**
 * Color tokens for POST-WRKT, mirroring docs/BRANDING.md.
 *
 * Two full palettes (light/dark) share the same semantic keys so components
 * reference roles (e.g. `theme.natty`) rather than raw hexes. NATTY = green,
 * NOT-NATTY = red are fixed brand semantics. All foreground/background pairs are
 * chosen to clear WCAG AA contrast in both themes.
 */

export type ThemeColors = {
  background: string;
  surface: string;
  surfaceAlt: string;
  border: string;
  textPrimary: string;
  textSecondary: string;
  natty: string; // captured live in-app (green)
  notNatty: string; // uploaded from library (red)
  accent: string; // brand blue
  muscle: string; // the "like" reaction
  onAccent: string;
  danger: string;
};

export const lightColors: ThemeColors = {
  background: '#FFFFFF',
  surface: '#F4F6F8',
  surfaceAlt: '#E9EDF1',
  border: '#D8DEE4',
  textPrimary: '#0B0F14',
  textSecondary: '#54606B',
  natty: '#128A3B',
  notNatty: '#C42B2B',
  accent: '#1E63FF',
  muscle: '#E8A317',
  onAccent: '#FFFFFF',
  danger: '#C42B2B',
};

export const darkColors: ThemeColors = {
  background: '#0B0F14',
  surface: '#141A21',
  surfaceAlt: '#1E262F',
  border: '#2A333D',
  textPrimary: '#F4F6F8',
  textSecondary: '#9AA7B2',
  natty: '#3DDC7F',
  notNatty: '#FF6B6B',
  accent: '#5B8CFF',
  muscle: '#FFC24B',
  onAccent: '#0B0F14',
  danger: '#FF6B6B',
};

/** Shared spacing/radius scale so layout stays consistent across screens. */
export const spacing = {
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 24,
  xxl: 32,
} as const;

export const radius = {
  sm: 8,
  md: 12,
  lg: 20,
  pill: 999,
} as const;
