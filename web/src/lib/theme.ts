import { useSyncExternalStore } from 'react';

/** System / Light / Dark. index.html applies the stored choice before first paint; this keeps it live. */
export type ThemeChoice = 'system' | 'light' | 'dark';
export const THEME_CHOICES: ThemeChoice[] = ['system', 'light', 'dark'];

const KEY = 'saidkeep:theme';
const darkQuery = window.matchMedia('(prefers-color-scheme: dark)');
const listeners = new Set<() => void>();

function readChoice(): ThemeChoice {
  try {
    const stored = localStorage.getItem(KEY);
    if (stored === 'light' || stored === 'dark') return stored;
  } catch {
    // Storage blocked: follow the system.
  }
  return 'system';
}

let choice = readChoice();

function apply() {
  const dark = choice === 'dark' || (choice === 'system' && darkQuery.matches);
  document.documentElement.classList.toggle('dark', dark);
  for (const listener of listeners) listener();
}

export function setTheme(next: ThemeChoice) {
  choice = next;
  try {
    if (next === 'system') localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, next);
  } catch {
    // Storage blocked: the choice lasts for this page only.
  }
  apply();
}

darkQuery.addEventListener('change', apply);
apply();

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** The stored choice and whether dark is showing right now. */
export function useTheme() {
  const current = useSyncExternalStore(subscribe, () => choice);
  const isDark = useSyncExternalStore(subscribe, () =>
    document.documentElement.classList.contains('dark'),
  );
  return { choice: current, isDark, setTheme };
}
