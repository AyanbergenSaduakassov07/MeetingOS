import { useTranslation } from 'react-i18next';
import { Link, useSearchParams } from 'react-router-dom';
import { ErrorNotice } from '@/components/ErrorNotice';
import { ItemCard, type ItemKind } from '@/components/ItemCard';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Skeleton } from '@/components/ui/skeleton';
import type { ExtractedItem, LedgerRecord, MeetingIntelligence } from '@/lib/api';
import { formatTimestamp } from '@/lib/playback';
import { LEDGER_KINDS, useLedgerRegister, useOrgIntelligence } from '@/lib/register';
import { cn } from '@/lib/utils';
import { StatusChip } from './DecisionRecord';

export type RegisterKind = 'decisions' | 'risks' | 'quality';

interface Row {
  item: ExtractedItem;
  kind: ItemKind;
}

const CLOSED_RISK = new Set(['closed', 'mitigated']);
const VERIFICATION_STATES = ['verified', 'low_confidence', 'unsupported', 'unverified'] as const;

function allItems(data: MeetingIntelligence): Row[] {
  return [
    ...data.decisions.map((item) => ({ item, kind: 'decision' as const })),
    ...data.action_items.map((item) => ({ item, kind: 'action' as const })),
    ...data.risks.map((item) => ({ item, kind: 'risk' as const })),
    ...data.commitments.map((item) => ({ item, kind: 'commitment' as const })),
  ];
}

function selectRows(kind: RegisterKind, data: MeetingIntelligence, params: URLSearchParams): Row[] {
  if (kind === 'risks') {
    return data.risks
      .filter((item) => !CLOSED_RISK.has(item.status ?? 'open'))
      .map((item) => ({ item, kind: 'risk' }));
  }
  const verification = params.get('verification');
  return allItems(data).filter(
    ({ item }) => !verification || item.verification_status === verification,
  );
}

const KIND_OPTIONS = ['all', ...LEDGER_KINDS] as const;
type KindFilterValue = (typeof KIND_OPTIONS)[number];

function KindFilter({ value }: { value: KindFilterValue }) {
  const { t } = useTranslation();
  const [params, setParams] = useSearchParams();
  return (
    <Select
      value={value}
      onValueChange={(kind) => {
        const next = new URLSearchParams(params);
        next.set('kind', kind);
        next.delete('status');
        setParams(next);
      }}
    >
      <SelectTrigger aria-label={t('register.kind')} className="mt-4 w-56">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {KIND_OPTIONS.map((kind) => (
          <SelectItem key={kind} value={kind}>
            {kind === 'all' ? t('register.all') : t(`register.kinds.${kind}`)}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

function QualityFilter({ params }: { params: URLSearchParams }) {
  const { t } = useTranslation();
  const active = params.get('verification');
  const hrefFor = (value: string | null) => {
    const next = new URLSearchParams(params);
    if (value) next.set('verification', value);
    else next.delete('verification');
    return `?${next}`;
  };
  const options = [
    { value: null, label: t('register.all') },
    ...VERIFICATION_STATES.map((value) => ({
      value,
      label: t(`status.${value === 'low_confidence' ? 'lowConfidence' : value}`),
    })),
  ];

  return (
    <nav aria-label={t('register.quality')} className="mt-4 flex flex-wrap gap-2">
      {options.map(({ value, label }) => (
        <Link
          key={value ?? 'all'}
          to={hrefFor(value)}
          aria-current={active === value ? 'page' : undefined}
          className={cn(
            'rounded-full border px-3 py-1 text-xs font-medium',
            active === value
              ? 'border-foreground bg-foreground text-background'
              : 'border-border text-muted-foreground hover:text-foreground',
          )}
        >
          {label}
        </Link>
      ))}
    </nav>
  );
}

const SEVERITY_STRIPE: Record<string, string> = {
  critical: 'border-l-destructive',
  high: 'border-l-destructive',
  medium: 'border-l-warn',
  low: 'border-l-border',
};

type TableRow = Pick<
  LedgerRecord,
  'id' | 'text' | 'status' | 'meeting_id' | 'meeting_title' | 'start_ms' | 'supersedes_id'
> & { severity?: string | null; record?: LedgerRecord };

function RecordDetails({ record }: { record: LedgerRecord }) {
  const { t } = useTranslation();
  return (
    <>
      {record.counterparty && (
        <p className="mt-1 text-xs text-muted-foreground">
          {t('register.counterparty', { name: record.counterparty })}
        </p>
      )}
      {record.quote && (
        <blockquote className="mt-2 text-xs italic text-muted-foreground">
          {record.quote}
        </blockquote>
      )}
      {record.quote_translation && (
        <figure className="mt-1 text-xs text-muted-foreground">
          <figcaption className="font-medium">{t('register.translation')}</figcaption>
          <blockquote lang={record.quote_translation_language ?? undefined} className="italic">
            {record.quote_translation}
          </blockquote>
        </figure>
      )}
      {record.kind === 'decision' && record.dissent.length > 0 && (
        <div className="mt-2 text-xs">
          <p className="font-medium">{t('register.dissent')}</p>
          <p className="whitespace-pre-line text-muted-foreground">
            {record.dissent.map(({ speaker, position }) => `${speaker} — ${position}`).join('\n')}
          </p>
        </div>
      )}
    </>
  );
}

function RegisterTable({ rows, kind }: { rows: TableRow[]; kind: KindFilterValue }) {
  const { t } = useTranslation();
  const showSeverity = kind === 'risk' && rows.some((row) => !row.record);
  const th = 'px-3 py-2 text-left text-xs font-medium text-muted-foreground';
  return (
    <div className="mt-6 overflow-x-auto rounded-lg border border-border">
      <table className="w-full text-sm" data-testid="register-table">
        <thead className="sticky top-0 bg-muted text-muted-foreground">
          <tr>
            {showSeverity && <th className={th}>{t('register.severity')}</th>}
            <th className={th}>{t(kind === 'all' ? 'register.kind' : `register.kinds.${kind}`)}</th>
            <th className={th}>{t('register.status')}</th>
            <th className={th}>{t('register.raisedIn')}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(({ record, ...row }) => (
            <tr
              key={`${record?.kind ?? kind}-${row.id}`}
              data-testid="register-row"
              className="border-t border-border align-top"
            >
              {showSeverity && (
                <td
                  className={cn(
                    'border-l-4 px-3 py-2.5 text-xs font-medium',
                    SEVERITY_STRIPE[row.severity ?? ''] ?? 'border-l-border',
                  )}
                >
                  {t(`register.sev.${row.severity ?? 'unknown'}`, row.severity ?? '—')}
                </td>
              )}
              <td className="px-3 py-2.5">
                {kind === 'all' && record && (
                  <p className="text-xs text-muted-foreground">
                    {t(`register.kinds.${record.kind}`)}
                  </p>
                )}
                {record?.kind === 'decision' ? (
                  <Link
                    to={`/decisions/${encodeURIComponent(row.id)}`}
                    className="font-medium text-link hover:underline"
                  >
                    {row.text}
                  </Link>
                ) : (
                  <span className="font-medium">{row.text}</span>
                )}
                {row.supersedes_id && (
                  <span className="ml-2 text-xs text-muted-foreground">
                    {t('status.revisited')}
                  </span>
                )}
                {record && <RecordDetails record={record} />}
              </td>
              <td className="px-3 py-2.5">
                <StatusChip value={row.status} />
              </td>
              <td className="px-3 py-2.5 text-xs text-muted-foreground">
                {row.meeting_id && (
                  <Link
                    to={`/meetings/${encodeURIComponent(row.meeting_id)}`}
                    className="text-link hover:underline"
                  >
                    {row.meeting_title ?? row.meeting_id}
                  </Link>
                )}
                {row.start_ms != null && (
                  <span className="ml-1.5 font-mono">{formatTimestamp(row.start_ms)}</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Cross-meeting list behind a dashboard counter. */
export function Register({ kind }: { kind: RegisterKind }) {
  const { t } = useTranslation();
  const [params] = useSearchParams();
  const periodParam = Number(params.get('period_days'));
  const periodDays = Number.isFinite(periodParam) && periodParam > 0 ? periodParam : null;
  const isLedger = kind === 'decisions';
  const kindFilter = KIND_OPTIONS.find((value) => value === params.get('kind')) ?? 'decision';
  const org = useOrgIntelligence(periodDays, !isLedger);
  const ledger = useLedgerRegister(kindFilter, params.get('status'), periodDays, isLedger);
  const result = isLedger ? ledger : org;

  const groups = org.intelligence
    .map(({ meeting, data }) => ({ meeting, rows: selectRows(kind, data, params) }))
    .filter((group) => group.rows.length > 0);
  const total = isLedger
    ? ledger.records.length
    : groups.reduce((sum, group) => sum + group.rows.length, 0);

  return (
    <div className="mx-auto max-w-4xl px-6 py-8" data-testid={`register-${kind}`}>
      <header className="flex flex-wrap items-baseline justify-between gap-3">
        <h1 className="font-display text-3xl font-semibold tracking-tight">
          {t(isLedger && kindFilter !== 'decision' ? 'register.ledger' : `register.${kind}`)}
        </h1>
        <Link
          to="/dashboard"
          className="text-sm text-muted-foreground underline-offset-2 hover:text-foreground hover:underline"
        >
          {t('commitments.backToDashboard')}
        </Link>
      </header>
      <p className="mt-1 text-sm text-muted-foreground">
        {periodDays ? t('register.period', { days: periodDays }) : t('register.allTime')}
      </p>

      {isLedger && <KindFilter value={kindFilter} />}
      {kind === 'quality' && <QualityFilter params={params} />}

      {result.isError && (
        <ErrorNotice className="mt-8" message={t('register.loadFailed')} onRetry={result.retry} />
      )}
      {org.failedCount > 0 && (
        <p role="alert" className="mt-4 text-sm text-warn">
          {t('register.partial', { count: org.failedCount })}
        </p>
      )}

      {result.isLoading ? (
        <div aria-busy="true" className="mt-6 space-y-2">
          <span className="sr-only">{t('common.loading')}</span>
          <Skeleton className="h-4 w-28" />
          {[1, 2, 3].map((row) => (
            <Skeleton key={row} className={kind === 'quality' ? 'h-24' : 'h-10'} />
          ))}
        </div>
      ) : (
        !result.isError && (
          <>
            <p className="mt-4 text-sm" data-testid="register-total" data-value={total}>
              {t('register.count', { count: total })}
            </p>
            {total === 0 ? (
              <p className="mt-6 rounded-lg border border-dashed border-border p-8 text-center text-sm text-muted-foreground">
                {t('register.empty')}
              </p>
            ) : isLedger ? (
              <RegisterTable
                kind={kindFilter}
                rows={ledger.records.map((record) => ({ ...record, record }))}
              />
            ) : kind === 'risks' ? (
              <RegisterTable
                kind="risk"
                rows={groups.flatMap(({ meeting, rows }) =>
                  rows.map(({ item }) => ({
                    id: item.id,
                    text: item.title,
                    status: item.status ?? 'open',
                    meeting_id: meeting.id,
                    meeting_title: meeting.title,
                    start_ms: item.source_start_ms,
                    supersedes_id: item.supersedes_id ?? null,
                    severity: item.severity,
                  })),
                )}
              />
            ) : (
              groups.map(({ meeting, rows }) => (
                <section key={meeting.id} className="mt-6">
                  <h2 className="mb-2 text-sm font-semibold">
                    <Link to={`/meetings/${meeting.id}`} className="hover:underline">
                      {meeting.title}
                    </Link>
                  </h2>
                  <div className="space-y-3">
                    {rows.map(({ item, kind: itemKind }) => (
                      <ItemCard key={item.id} item={item} kind={itemKind} />
                    ))}
                  </div>
                </section>
              ))
            )}
          </>
        )
      )}
    </div>
  );
}
