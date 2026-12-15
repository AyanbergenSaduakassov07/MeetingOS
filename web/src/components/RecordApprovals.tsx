import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { languageName } from '@/i18n';
import { api, type LedgerKind } from '@/lib/api';
import { ErrorNotice } from './ErrorNotice';
import { Skeleton } from './ui/skeleton';

export function useRecordDetails(kind: LedgerKind, id: string) {
  return useQuery({
    queryKey: ['record-details', kind, id],
    queryFn: () => api.getRecordDetails(kind, id),
  });
}

export function RecordApprovals({ details }: { details: ReturnType<typeof useRecordDetails> }) {
  const { t, i18n } = useTranslation();
  const attribution = details.data?.decision_attribution;
  return (
    <section data-testid="record-approvals">
      <h2 className="text-base font-semibold">{t('record.approvalHistory')}</h2>
      {details.isError ? (
        <ErrorNotice
          className="mt-2"
          message={t('record.itemDetailsFailed')}
          onRetry={() => void details.refetch()}
        />
      ) : details.isLoading ? (
        <div className="mt-2" aria-busy="true">
          <span className="sr-only">{t('common.loading')}</span>
          <Skeleton className="h-10" />
        </div>
      ) : details.data?.approvals.length ? (
        <ol className="mt-2 divide-y divide-border border-y border-border">
          {details.data.approvals.map((entry) => (
            <li key={entry.id} className="space-y-1 py-2 text-sm">
              <p className="font-medium">
                {t(entry.version === null ? 'record.agreedBy' : 'record.approvedBy', {
                  name: entry.name,
                })}
              </p>
              <time dateTime={entry.occurred_at} className="text-muted-foreground">
                {new Date(entry.occurred_at).toLocaleString(i18n.language)}
              </time>
              <p className="text-muted-foreground">
                {entry.version === null
                  ? t('record.noApprovalVersion')
                  : t('record.approvedVersion', { version: entry.version })}
                {entry.language &&
                  entry.language !== 'original' &&
                  ` · ${languageName(entry.language, i18n.language)}`}
              </p>
            </li>
          ))}
        </ol>
      ) : (
        <div className="mt-2 space-y-2 text-sm text-muted-foreground">
          <p>{t('record.noApprovals')}</p>
          {attribution && (
            <div>
              <p>{t('record.decisionMadeBy', { name: attribution.name })}</p>
              <time dateTime={attribution.occurred_at}>
                {new Date(attribution.occurred_at).toLocaleString(i18n.language)}
              </time>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
