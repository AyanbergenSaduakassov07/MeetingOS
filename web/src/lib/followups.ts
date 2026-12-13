import type { CommitmentItem, LedgerRecord } from '@/lib/api';

const DAY_MS = 86_400_000;

const OPEN_STATUSES = {
  commitment: ['pending'],
  action_item: ['open', 'in_progress', 'blocked'],
};

export function completionRate(items: CommitmentItem[]): number | null {
  let settled = 0;
  let completed = 0;
  for (const { kind, status } of items) {
    if (kind !== 'commitment' && kind !== 'action_item' && kind !== 'poruchenie') continue;
    const statusKind = kind === 'poruchenie' ? 'action_item' : kind;
    if (OPEN_STATUSES[statusKind].includes(status)) continue;
    settled++;
    if (status === (kind === 'commitment' ? 'kept' : 'done')) completed++;
  }
  return settled ? completed / settled : null;
}

export function ledgerFollowUps(items: LedgerRecord[], now = Date.now()): CommitmentItem[] {
  return items
    .map((item) => {
      const due = item.due_date;
      // SQLite returns UTC timestamps without a timezone suffix.
      const dueAt = due && Date.parse(/(?:Z|[+-]\d\d:\d\d)$/i.test(due) ? due : `${due}Z`);
      const days = item.overdue && dueAt ? Math.max(0, Math.floor((now - dueAt) / DAY_MS)) : null;
      return { ...item, days_overdue: days };
    })
    .sort(
      (a, b) =>
        Number(b.overdue) - Number(a.overdue) ||
        (a.due_date ?? '9999').localeCompare(b.due_date ?? '9999'),
    );
}

export function formatCompletionRate(rate: number | null, language: string): string {
  return rate === null ? '—' : new Intl.NumberFormat(language, { style: 'percent' }).format(rate);
}
