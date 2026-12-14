/**
 * Saidkeep was called MeetingOS and stored preferences under `meetingos:*`.
 * Copy them to `saidkeep:*` once, before anything reads them (imported first in main.tsx).
 */
try {
  for (const key of Object.keys(localStorage)) {
    if (!key.startsWith('meetingos:')) continue;
    const next = `saidkeep:${key.slice('meetingos:'.length)}`;
    const value = localStorage.getItem(key);
    if (localStorage.getItem(next) === null && value !== null) localStorage.setItem(next, value);
    localStorage.removeItem(key);
  }
} catch {
  // Storage blocked (private mode): nothing to migrate.
}
