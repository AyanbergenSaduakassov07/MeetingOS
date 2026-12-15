import type { LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import type { MeetingSummary, Stat } from '@/lib/api';
import { cn } from '@/lib/utils';

/** iOS-style spring-ish ease used for every overview transition. */
export const MOTION =
  'duration-200 ease-[cubic-bezier(.2,.8,.2,1)] motion-reduce:transition-none motion-reduce:transform-none';

const FOCUS =
  'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background';

/**
 * Where a server stat drills through to, plus the attributes tests compare
 * against a direct API query: a number nobody can get behind is taken on faith.
 */
export function statLink(stat: Stat) {
  const query = new URLSearchParams(stat.link.query).toString();
  const to = query ? `${stat.link.path}?${query}` : stat.link.path;
  return { to, 'data-value': stat.value, 'data-link': to };
}

/**
 * One large overview tile. The label+number link stretches over the whole card;
 * sub-line links sit above it (relative z-10) so each figure keeps its own register.
 */
export function BigStat({
  label,
  value,
  to,
  testId,
  warn = false,
  icon: Icon,
  iconTone,
  linkProps,
  children,
}: {
  icon: LucideIcon;
  /** Text colour class for the small glyph, e.g. text-good. */
  iconTone: string;
  label: string;
  value: number;
  to: string;
  testId?: string;
  warn?: boolean;
  linkProps?: Record<string, string | number>;
  children: ReactNode;
}) {
  return (
    <div
      className={cn(
        'relative rounded-[20px] bg-card p-6 shadow-[0_1px_2px_hsl(var(--foreground)/0.06)] ring-1 ring-border/70 transition-[translate,box-shadow] hover:-translate-y-px hover:shadow-[0_10px_28px_-12px_hsl(var(--foreground)/0.22)]',
        MOTION,
      )}
    >
      <Link
        to={to}
        data-testid={testId}
        {...linkProps}
        className={cn('block rounded-sm after:absolute after:inset-0 after:rounded-[20px]', FOCUS)}
      >
        <span className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
          <Icon
            aria-hidden="true"
            className={cn('size-[18px] shrink-0', iconTone)}
            strokeWidth={2.25}
          />
          {label}
        </span>
        <span
          className={cn(
            'mt-3 block text-[40px] font-bold leading-none tracking-tight tabular-nums',
            warn && 'text-warn',
          )}
        >
          {value}
        </span>
      </Link>
      <p className="relative z-10 mt-3 text-sm text-muted-foreground tabular-nums">{children}</p>
    </div>
  );
}

/** A clickable piece of a tile's sub-line, e.g. "1 overdue". */
export function SubLink({ stat, testId, text }: { stat: Stat; testId: string; text: string }) {
  return (
    <Link
      {...statLink(stat)}
      data-testid={testId}
      className={cn('rounded-sm underline-offset-2 hover:text-foreground hover:underline', FOCUS)}
    >
      {text}
    </Link>
  );
}

const DAY_MS = 86_400_000;

function startOfDay(date: Date): number {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime();
}

/** Meetings per local day for the 7 days ending today, oldest first. */
export function lastSevenDays(meetings: MeetingSummary[], now = new Date()) {
  const today = startOfDay(now);
  const days = Array.from({ length: 7 }, (_, i) => ({ start: today - (6 - i) * DAY_MS, count: 0 }));
  for (const meeting of meetings) {
    const stamp = meeting.actual_start ?? meeting.created_at;
    if (!stamp) continue;
    const day = days.find((d) => d.start === startOfDay(new Date(stamp)));
    if (day) day.count += 1;
  }
  return days;
}

/** Meetings since Monday of the current week. */
export function countThisWeek(meetings: MeetingSummary[], now = new Date()): number {
  const monday = startOfDay(now) - ((now.getDay() + 6) % 7) * DAY_MS;
  return meetings.filter((m) => {
    const stamp = m.actual_start ?? m.created_at;
    return stamp ? new Date(stamp).getTime() >= monday : false;
  }).length;
}

export function ActivityChart({ meetings }: { meetings: MeetingSummary[] }) {
  const { t, i18n } = useTranslation();
  const days = lastSevenDays(meetings);
  const max = Math.max(1, ...days.map((d) => d.count));
  const weekday = (start: number, style: 'narrow' | 'short') =>
    new Date(start).toLocaleDateString(i18n.language, { weekday: style });
  const summary = days.map((d) => `${weekday(d.start, 'short')} ${d.count}`).join(', ');

  return (
    <section aria-labelledby="activity-heading" data-testid="activity-chart" className="mt-12">
      <div className="flex items-baseline justify-between gap-3">
        <h2 id="activity-heading" className="text-xl font-semibold tracking-tight">
          {t('dashboard.activity')}
        </h2>
        <span className="text-sm text-muted-foreground">{t('dashboard.last7')}</span>
      </div>
      <div
        role="img"
        aria-label={t('dashboard.activityLabel', { days: summary })}
        className="relative mt-6 h-44"
      >
        <div className="absolute inset-x-0 bottom-0 border-t border-border" />
        <div className="absolute inset-0 grid grid-cols-7 items-end gap-3 px-2 sm:gap-6 sm:px-6">
          {days.map((day, index) => (
            <div
              key={day.start}
              data-count={day.count}
              className={cn(
                'mx-auto w-full max-w-20 rounded-t-md transition-[height]',
                MOTION,
                index === days.length - 1 ? 'bg-evergreen' : 'bg-sage/50',
              )}
              // A zero day keeps a 3px stub so the week still reads as seven slots.
              style={{ height: day.count ? `${(day.count / max) * 100}%` : '3px' }}
            />
          ))}
        </div>
      </div>
      <div
        aria-hidden="true"
        className="mt-3 grid grid-cols-7 gap-3 px-2 text-center text-base text-muted-foreground sm:gap-6 sm:px-6"
      >
        {days.map((day, index) => (
          <span
            key={day.start}
            className={cn(index === days.length - 1 && 'font-semibold text-foreground')}
          >
            {weekday(day.start, 'narrow')}
          </span>
        ))}
      </div>
    </section>
  );
}
