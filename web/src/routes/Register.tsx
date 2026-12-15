import { useTranslation } from 'react-i18next';
import { Link, useSearchParams } from 'react-router-dom';
import { EmptyState } from '@/components/EmptyState';
import { ErrorNotice } from '@/components/ErrorNotice';
import { ItemCard, type ItemKind } from '@/components/ItemCard';
import { type RegisterTab, RegisterTabs } from '@/components/RegisterTabs';
import {
  matchesQuery,
  RegisterToolbar,
  type ToolbarFilter,
  useToolbarQuery,
} from '@/components/RegisterToolbar';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import type { ExtractedItem, LedgerRecord, MeetingIntelligence } from '@/lib/api';
import { formatTimestamp } from '@/lib/playback';
import { LEDGER_KINDS, useLedgerRegister, useOrgIntelligence } from '@/lib/register';
import { cn } from '@/lib/utils';
import { useMine } from './Commitments';
import { StatusChip } from './DecisionRecord';

export type RegisterKind = 'decisions' | 'risks' | 'quality';

interface Row {
  item: ExtractedItem;
  kind: ItemKind;
}

const VERIFICATION_STATES = ['verified', 'low_confidence', 'unsupported', 'unverified'] as const;

function allItems(data: MeetingIntelligence): Row[] {
  return [
    ...data.decisions.map((item) => ({ item, kind: 'decision' as const })),
    ...data.action_items.map((item) => ({ item, kind: 'action' as const })),
    ...data.risks.map((item) => ({ item, kind: 'risk' as const })),
    ...data.commitments.map((item) => ({ item, kind: 'commitment' as const })),
  ];
}

function selectRows(data: MeetingIntelligence, params: URLSearchParams): Row[] {
  const verification = params.get('verification');
  return allItems(data).filter(
    ({ item }) => !verification || item.verification_status === verification,
  );
}

const KIND_OPTIONS = ['all', ...LEDGER_KINDS] as const;
type KindFilterValue = (typeof KIND_OPTIONS)[number];

function uniqueStatuses(statuses: string[]): string[] {
  return [...new Set(statuses)].sort();
}

const SEVERITY_STRIPE: Record<string, string> = {
  critical: 'border-l-destructive',
  high: 'border-l-destructive',
  medium: 'border-l-warn',
  low: 'border-l-border',
};

type TableRow = LedgerRecord & { severity?: string | null };

function quarterStart(now = new Date()): number {
  return new Date(now.getFullYear(), Math.floor(now.getMonth() / 3) * 3, 1).getTime();
}

/** Saved view predicate; unknown or absent views keep every row. */
function inView(view: string | null, record: LedgerRecord, mine: string): boolean {
  switch (view) {
    case 'overdue':
      return record.overdue;
    case 'mine':
      return mine !== '' && record.owner_id === mine;
    case 'quarter':
      return record.created_at !== null && Date.parse(record.created_at) >= quarterStart();
    case 'closed':
      return record.status === 'closed';
    case 'open':
      return record.status !== 'closed';
    default:
      return true;
  }
}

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

function RegisterTable({
  rows,
  kind,
  showSeverity,
}: {
  rows: TableRow[];
  kind: KindFilterValue;
  showSeverity: boolean;
}) {
  const { t } = useTranslation();
  const th = 'px-3 py-2 text-left text-xs font-medium text-muted-foreground';
  return (
    <div className="mt-6 overflow-x-auto rounded-lg border border-border">
      <table className="w-full text-sm" data-testid="register-table">
        <thead className="sticky top-0 bg-muted text-muted-foreground">
          <tr>
            {showSeverity && <th className={th}>{t('register.severity')}</th>}
            <th className={th}>{t(kind === 'all' ? 'register.kind' : `register.kinds.${kind}`)}</th>
            <th className={th}>{t('register.owner')}</th>
            <th className={th}>{t('register.status')}</th>
            <th className={th}>{t('register.raisedIn')}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={`${row.kind}-${row.id}`}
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
                {kind === 'all' && (
                  <p className="text-xs text-muted-foreground">{t(`register.kinds.${row.kind}`)}</p>
                )}
                {row.kind === 'decision' ? (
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
                <RecordDetails record={row} />
              </td>
              <td className="px-3 py-2.5 text-xs" data-testid="register-owner">
                {row.owner_name ?? <span className="text-muted-foreground">—</span>}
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

function useToolbarFilters(kind: RegisterKind, statuses: string[]): ToolbarFilter[] {
  const { t } = useTranslation();
  const statusFilter: ToolbarFilter = {
    param: 'status',
    label: t('register.status'),
    options: statuses.map((value) => ({
      value,
      label: t(`decisionRecord.state.${value}`, value),
    })),
  };
  if (kind === 'quality') {
    return [
      {
        param: 'verification',
        label: t('register.status'),
        options: VERIFICATION_STATES.map((value) => ({
          value,
          label: t(`status.${value === 'low_confidence' ? 'lowConfidence' : value}`),
        })),
      },
    ];
  }
  if (kind === 'risks') return [];
  return [
    {
      param: 'kind',
      label: t('register.kind'),
      fallback: 'decision',
      resets: ['status'],
      options: KIND_OPTIONS.map((value) => ({
        value,
        label: value === 'all' ? t('register.all') : t(`register.kinds.${value}`),
      })),
    },
    statusFilter,
  ];
}

function useViewTabs(kind: RegisterKind, showMine: boolean): RegisterTab[] | null {
  const { t } = useTranslation();
  if (kind === 'quality') return null;
  if (kind === 'risks') {
    return [
      { value: 'open', label: t('register.views.open') },
      { value: 'closed', label: t('register.views.closed') },
    ];
  }
  return [
    { value: 'all', label: t('register.all') },
    { value: 'overdue', label: t('register.views.overdue') },
    ...(showMine ? [{ value: 'mine', label: t('register.views.mine') }] : []),
    { value: 'quarter', label: t('register.views.quarter') },
  ];
}

/** Cross-meeting list behind a dashboard counter. */
export function Register({ kind }: { kind: RegisterKind }) {
  const { t } = useTranslation();
  const [params] = useSearchParams();
  const query = useToolbarQuery();
  const periodParam = Number(params.get('period_days'));
  const periodDays = Number.isFinite(periodParam) && periodParam > 0 ? periodParam : null;
  const isLedger = kind === 'decisions';
  const isRisks = kind === 'risks';
  const kindFilter = KIND_OPTIONS.find((value) => value === params.get('kind')) ?? 'decision';
  const wantedStatuses = params.get('status')?.split(',').filter(Boolean) ?? [];
  const [mine] = useMine();
  const view = params.get('view') ?? (isRisks ? 'open' : null);
  // Intelligence feeds quality cards and the risk severity (the ledger carries none).
  const org = useOrgIntelligence(periodDays, !isLedger);
  // Status is filtered here, not on the server, so the status menu lists every status present.
  const ledger = useLedgerRegister(
    isRisks ? 'risk' : kindFilter,
    null,
    periodDays,
    kind !== 'quality',
  );
  const result = isLedger
    ? ledger
    : isRisks
      ? {
          isLoading: ledger.isLoading || org.isLoading,
          isError: ledger.isError,
          retry: ledger.retry,
        }
      : org;

  const groups = org.intelligence
    .map(({ meeting, data }) => ({
      meeting,
      rows: selectRows(data, params).filter(({ item }) =>
        matchesQuery(query, item.title, item.description, meeting.title),
      ),
    }))
    .filter((group) => group.rows.length > 0);

  const severityById = new Map(
    org.intelligence.flatMap(({ data }) => data.risks.map((risk) => [risk.id, risk.severity])),
  );
  const ledgerRows: TableRow[] = ledger.records
    .filter((record) =>
      matchesQuery(query, record.text, record.meeting_title, record.counterparty, record.quote),
    )
    .map((record) => ({ ...record, severity: severityById.get(record.id) }));

  const statuses = uniqueStatuses(isLedger ? ledgerRows.map((row) => row.status) : []);
  const byStatus = (row: TableRow) =>
    wantedStatuses.length === 0 || wantedStatuses.includes(row.status);
  const tableRows = ledgerRows
    .filter((row) => inView(view, row, mine))
    .filter(isRisks ? () => true : byStatus);
  const total =
    kind === 'quality'
      ? groups.reduce((sum, group) => sum + group.rows.length, 0)
      : tableRows.length;
  const filters = useToolbarFilters(kind, statuses);
  const tabs = useViewTabs(kind, mine !== '' || view === 'mine');

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6" data-testid={`register-${kind}`}>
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

      {tabs && <RegisterTabs tabs={tabs} label={t('register.views.label')} />}
      <RegisterToolbar filters={filters} count={result.isLoading ? 0 : total} />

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
          {[1, 2, 3].map((row) => (
            <Skeleton key={row} className={kind === 'quality' ? 'h-24' : 'h-10'} />
          ))}
        </div>
      ) : (
        !result.isError &&
        (total === 0 ? (
          <EmptyState
            className="mt-6"
            title={t('register.empty')}
            hint={t('register.emptyHint')}
            action={
              params.size > 0 && (
                <Button asChild variant="outline" size="sm">
                  <Link to={{ search: '' }}>{t('register.clearFilters')}</Link>
                </Button>
              )
            }
          />
        ) : kind === 'quality' ? (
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
        ) : (
          <RegisterTable
            kind={isLedger ? kindFilter : 'risk'}
            rows={tableRows}
            showSeverity={isRisks}
          />
        ))
      )}
    </div>
  );
}
