import { useQuery } from '@tanstack/react-query';
import { type ReactNode, useId } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { INSET_GROUP } from '@/components/HomeBriefing';
import { api, type LedgerRecord } from '@/lib/api';
import { cn } from '@/lib/utils';
import { useMine } from '@/routes/Commitments';

function RecordRows({ records, testId }: { records: LedgerRecord[]; testId: string }) {
  const { t, i18n } = useTranslation();
  return (
    <ul className={cn(INSET_GROUP, 'mt-2')}>
      {records.map((r) => (
        <li
          key={`${r.kind}-${r.id}`}
          data-testid={testId}
          className="flex min-h-[52px] items-start gap-3 px-4 py-3"
        >
          <span
            className={cn(
              'shrink-0 rounded-full px-2 py-0.5 text-xs font-semibold',
              r.overdue ? 'bg-destructive/10 text-destructive' : 'bg-muted text-muted-foreground',
            )}
          >
            {r.overdue ? t('home.overdue') : t(`myWork.kinds.${r.kind}`, r.kind)}
          </span>
          <div className="min-w-0 flex-1">
            {/* Record text is meeting content, never translated. */}
            <p className="text-sm font-medium">{r.text}</p>
            <p className="mt-0.5 text-xs text-muted-foreground">
              {[
                r.owner_name,
                r.due_date &&
                  t('home.due', { date: new Date(r.due_date).toLocaleDateString(i18n.language) }),
              ]
                .filter(Boolean)
                .join(' · ')}
              {r.meeting_id && (
                <>
                  {(r.owner_name || r.due_date) && ' · '}
                  <Link
                    to={`/meetings/${r.meeting_id}`}
                    className="text-link underline underline-offset-2"
                  >
                    {r.meeting_title ?? t('myWork.meeting')}
                  </Link>
                </>
              )}
            </p>
          </div>
        </li>
      ))}
    </ul>
  );
}

function Section({
  id,
  title,
  count,
  empty,
  children,
}: {
  id: string;
  title: string;
  count: number;
  empty: string;
  children: ReactNode;
}) {
  return (
    <section aria-labelledby={id}>
      <h3 id={id} className="flex items-center gap-2 text-sm font-semibold">
        {title}
        <span className="rounded-full bg-muted px-2 font-mono text-xs text-muted-foreground">
          {count}
        </span>
      </h3>
      {count === 0 ? <p className="mt-1 text-sm text-muted-foreground">{empty}</p> : children}
    </section>
  );
}

/** Home's first block: what I owe, what others owe me, what waits for my approval, today's meetings. */
export function MyWork() {
  const { t, i18n } = useTranslation();
  const pickerId = useId();
  const [mine, setMine] = useMine();
  const work = useQuery({
    queryKey: ['my-work', mine],
    queryFn: () => api.getMyWork(mine || undefined),
  });
  const data = work.data;
  if (!data) return null;

  return (
    <section aria-labelledby="my-work-heading" data-testid="my-work" className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <h2 id="my-work-heading" className="text-xl font-semibold tracking-tight">
          {t('myWork.title')}
        </h2>
        <div>
          <label htmlFor={pickerId} className="sr-only">
            {t('followups.yourPerson')}
          </label>
          <select
            id={pickerId}
            data-testid="my-work-person"
            className="h-9 rounded-md border border-input bg-card px-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            value={data.person?.id ?? ''}
            onChange={(event) => setMine(event.target.value)}
          >
            <option value="">{t('followups.choosePerson')}</option>
            {data.people.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name ?? p.id}
              </option>
            ))}
          </select>
        </div>
      </div>

      {data.person ? (
        <>
          <Section
            id="owe-heading"
            title={t('myWork.owe')}
            count={data.owe.length}
            empty={t('myWork.oweEmpty')}
          >
            <RecordRows records={data.owe} testId="owe-row" />
          </Section>
          <Section
            id="waiting-heading"
            title={t('myWork.waiting')}
            count={data.waiting.length}
            empty={t('myWork.waitingEmpty')}
          >
            <RecordRows records={data.waiting} testId="waiting-row" />
          </Section>
        </>
      ) : (
        <p className="text-sm text-muted-foreground" data-testid="my-work-pick">
          {t('myWork.pickPerson')}
        </p>
      )}

      <Section
        id="approvals-heading"
        title={t('myWork.approvals')}
        count={data.approvals.length}
        empty={t('myWork.approvalsEmpty')}
      >
        <ul className={cn(INSET_GROUP, 'mt-2')}>
          {data.approvals.map((a) => (
            <li key={a.id} data-testid="approval-row" className="min-h-[52px] px-4 py-3 text-sm">
              <Link
                to={`/meetings/${a.meeting_id}`}
                className="text-link underline underline-offset-2"
              >
                {a.meeting_title ?? t('myWork.meeting')}
              </Link>
              <span className="ml-2 font-mono text-xs uppercase text-muted-foreground">
                {a.language} · v{a.version}
              </span>
            </li>
          ))}
        </ul>
      </Section>

      <Section
        id="today-heading"
        title={t('myWork.today')}
        count={data.today.length}
        empty={t('myWork.todayEmpty')}
      >
        <ul className={cn(INSET_GROUP, 'mt-2')}>
          {data.today.map((m) => (
            <li
              key={m.id}
              data-testid="today-row"
              className="flex min-h-[52px] items-center gap-3 px-4 py-3 text-sm"
            >
              <span className="font-mono text-xs text-muted-foreground">
                {m.starts_at &&
                  new Date(m.starts_at).toLocaleTimeString(i18n.language, {
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
              </span>
              <span className="min-w-0 flex-1 truncate font-medium">{m.title}</span>
              <Link to="/brief" className="text-link underline underline-offset-2">
                {t('myWork.brief')}
              </Link>
            </li>
          ))}
        </ul>
      </Section>
    </section>
  );
}
