import { useCallback, useEffect, useState } from 'react';

export type ColorSchemePreference = 'light' | 'dark' | 'light dark';
export type ResolvedColorScheme = 'light' | 'dark';

const STORAGE_KEY = 'color-scheme';

function readStoredPreference(): ColorSchemePreference {
  try {
    const val = window.localStorage.getItem(STORAGE_KEY);
    if (val === 'light' || val === 'dark') {
      return val;
    }
  } catch {
    // ignore storage access issues
  }
  return 'light dark';
}

function getSystemScheme(): ResolvedColorScheme {
  if (typeof window === 'undefined' || !window.matchMedia) return 'light';
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

function applyMetaColorScheme(pref: ColorSchemePreference): void {
  const meta = document.querySelector<HTMLMetaElement>('meta[name="color-scheme"]');
  if (meta) {
    meta.content = pref;
  }
}

export function useColorScheme() {
  const [preference, setPreference] = useState<ColorSchemePreference>(() => readStoredPreference());
  const [systemScheme, setSystemScheme] = useState<ResolvedColorScheme>(() => getSystemScheme());

  const resolvedScheme: ResolvedColorScheme =
    preference === 'light dark' ? systemScheme : preference;

  useEffect(() => {
    applyMetaColorScheme(preference);
  }, [preference]);

  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: dark)');
    const handleMediaChange = (e: MediaQueryListEvent) => {
      setSystemScheme(e.matches ? 'dark' : 'light');
    };
    media.addEventListener('change', handleMediaChange);

    const handleStorage = (e: StorageEvent) => {
      if (e.key === STORAGE_KEY) {
        setPreference(readStoredPreference());
      }
    };
    window.addEventListener('storage', handleStorage);

    return () => {
      media.removeEventListener('change', handleMediaChange);
      window.removeEventListener('storage', handleStorage);
    };
  }, []);

  // Two-state toggle: flips current visual scheme, removes override when matching OS
  const toggleScheme = useCallback(() => {
    const currentResolved: ResolvedColorScheme =
      preference === 'light dark' ? systemScheme : preference;
    const target: ResolvedColorScheme = currentResolved === 'dark' ? 'light' : 'dark';

    try {
      if (target === systemScheme) {
        window.localStorage.removeItem(STORAGE_KEY);
        setPreference('light dark');
        applyMetaColorScheme('light dark');
      } else {
        window.localStorage.setItem(STORAGE_KEY, target);
        setPreference(target);
        applyMetaColorScheme(target);
      }
    } catch {
      const nextPref: ColorSchemePreference = target === systemScheme ? 'light dark' : target;
      setPreference(nextPref);
      applyMetaColorScheme(nextPref);
    }
  }, [preference, systemScheme]);

  return {
    preference,
    systemScheme,
    resolvedScheme,
    toggleScheme,
  };
}
