import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { EmptyState } from '@/components/EmptyState';
import { ErrorNotice } from '@/components/ErrorNotice';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { AUDIT_ACTIONS, type AuditAction, api } from '@/lib/api';

const PAGE = 50;

/** Admin view of the append-only access log: who opened, played, exported or signed what. */
export function AuditLog() {
  const { t, i18n } = useTranslation();
  const [action, setAction] = useState<AuditAction | ''>('');
  const [objectId, setObjectId] = useState('');
  const [offset, setOffset] = useState(0);
  const filters = {
    action: action || undefined,
    objectId: objectId.trim() || undefined,
    offset,
    limit: PAGE,
  };
  const log = useQuery({ queryKey: ['audit', filters], queryFn: () => api.listAudit(filters) });
  const format = new Intl.DateTimeFormat(i18n.language, {
    dateStyle: 'medium',
    timeStyle: 'short',
  });

  return (
    <div className="mx-auto max-w-4xl px-6 py-8">
      <p className="text-sm text-muted-foreground">{t('audit.help')}</p>
      <div className="mt-4 flex flex-wrap gap-3">
        <label className="flex items-center gap-2 text-sm">
          {t('audit.action')}
          <select
            className="rounded-md border bg-background px-2 py-1"
            value={action}
            onChange={(event) => {
              setAction(event.target.value as AuditAction | '');
              setOffset(0);
            }}
          >
            <option value="">{t('audit.anyAction')}</option>
            {AUDIT_ACTIONS.map((value) => (
              <option key={value} value={value}>
                {t(`audit.actions.${value}`)}
              </option>
            ))}
          </select>
        </label>
        <label className="flex items-center gap-2 text-sm">
          {t('audit.object')}
          <input
            className="rounded-md border bg-background px-2 py-1"
            value={objectId}
            maxLength={200}
            onChange={(event) => {
              setObjectId(event.target.value);
              setOffset(0);
            }}
          />
        </label>
      </div>

      {log.isLoading && <Skeleton className="mt-6 h-40" />}
      {log.error && (
        <ErrorNotice
          message={t('audit.loadFailed')}
          error={log.error}
          onRetry={() => log.refetch()}
        />
      )}
      {log.data && log.data.length === 0 && (
        <EmptyState
          className="mt-6"
          title={t('audit.empty')}
          hint={t('audit.emptyHint')}
          action={
            (action || objectId) && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => {
                  setAction('');
                  setObjectId('');
                  setOffset(0);
                }}
              >
                {t('register.clearFilters')}
              </Button>
            )
          }
        />
      )}
      {log.data && log.data.length > 0 && (
        <table className="mt-6 w-full text-sm">
          <thead className="text-left text-muted-foreground">
            <tr>
              <th className="py-2 font-medium">{t('audit.when')}</th>
              <th className="py-2 font-medium">{t('audit.who')}</th>
              <th className="py-2 font-medium">{t('audit.action')}</th>
              <th className="py-2 font-medium">{t('audit.object')}</th>
              <th className="py-2 font-medium">{t('audit.ip')}</th>
            </tr>
          </thead>
          <tbody>
            {log.data.map((entry) => (
              <tr key={entry.id} className="border-t">
                <td className="py-2 whitespace-nowrap">{format.format(new Date(entry.at))}</td>
                <td className="py-2">{entry.actor}</td>
                <td className="py-2">{t(`audit.actions.${entry.action}`)}</td>
                <td className="py-2 font-mono text-xs">
                  {entry.object_type} {entry.object_id}
                </td>
                <td className="py-2 font-mono text-xs">{entry.ip ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="mt-4 flex gap-2">
        <button
          type="button"
          className="rounded-md border px-3 py-1 text-sm disabled:opacity-50"
          disabled={offset === 0}
          onClick={() => setOffset(Math.max(0, offset - PAGE))}
        >
          {t('audit.newer')}
        </button>
        <button
          type="button"
          className="rounded-md border px-3 py-1 text-sm disabled:opacity-50"
          disabled={(log.data?.length ?? 0) < PAGE}
          onClick={() => setOffset(offset + PAGE)}
        >
          {t('audit.older')}
        </button>
      </div>
    </div>
  );
}
