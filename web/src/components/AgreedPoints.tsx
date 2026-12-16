import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { type AgreedSet, ApiError, api } from '@/lib/api';
import { ErrorNotice } from './ErrorNotice';
import { Badge } from './ui/badge';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from './ui/alert-dialog';
import { Button } from './ui/button';

/** The backend sends naive ISO stamps that are UTC; add the zone so the browser does not read them as local. */
const utc = (stamp: string) => new Date(/(Z|[+-]\d\d:?\d\d)$/.test(stamp) ? stamp : `${stamp}Z`);

function SetCard({ meetingId, set, language }: { meetingId: string; set: AgreedSet; language: string }) {
  const { t, i18n } = useTranslation();
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const revoke = useMutation({
    mutationFn: () => api.revokeAgreedSet(meetingId, set.set_id),
    onSuccess: () => {
      setOpen(false);
      return queryClient.invalidateQueries({ queryKey: ['agreed-sets', meetingId] });
    },
  });
  const revoked = set.revoked_at !== null;
  const error = revoke.error;

  return (
    <li className="space-y-2 rounded-lg border border-border p-3" data-testid="agreed-set">
      <div className="flex flex-wrap items-center gap-2">
        {revoked ? (
          <Badge variant="secondary" data-testid="agreed-revoked">
            {t('agreedStaff.revokedAt', { date: utc(set.revoked_at as string).toLocaleString(i18n.language) })}
          </Badge>
        ) : (
          <Badge variant="outline">{t('agreedStaff.active')}</Badge>
        )}
        {set.expires_at && (
          <span className="text-xs text-muted-foreground">
            {t('agreedStaff.expires', { date: utc(set.expires_at).toLocaleDateString(i18n.language) })}
          </span>
        )}
        <span className="text-xs text-muted-foreground">
          {t('agreedStaff.confirmations', { count: set.confirmations.length })}
        </span>
        {!revoked && (
          <Button
            type="button"
            size="sm"
            variant="outline"
            className="ml-auto"
            disabled={revoke.isPending}
            onClick={() => {
              revoke.reset();
              setOpen(true);
            }}
          >
            {t('agreedStaff.revoke')}
          </Button>
        )}
      </div>
      <ul className="list-disc space-y-1 pl-5 text-sm">
        {set.points.map((point, index) => (
          <li key={point.id ?? index}>{point.text[language.split('-')[0]] ?? Object.values(point.text)[0]}</li>
        ))}
      </ul>
      <AlertDialog open={open} onOpenChange={setOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{t('agreedStaff.revokeTitle')}</AlertDialogTitle>
            <AlertDialogDescription>{t('agreedStaff.revokeBody')}</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={revoke.isPending}>{t('common.cancel')}</AlertDialogCancel>
            <AlertDialogAction
              disabled={revoke.isPending}
              onClick={(event) => {
                event.preventDefault(); // keep the dialog open until the call settles
                revoke.mutate();
              }}
            >
              {revoke.isPending ? t('agreedStaff.revoking') : t('agreedStaff.revoke')}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
      {error && (
        <ErrorNotice
          message={
            error instanceof ApiError && error.status === 404 ? t('agreedStaff.notFound') : t('agreedStaff.failed')
          }
          error={error}
        />
      )}
    </li>
  );
}

/** Staff view of a meeting's agreed-points links. The guest URL is only returned at creation, so it is not listed. */
export function AgreedPoints({ meetingId, language }: { meetingId: string; language: string }) {
  const { t } = useTranslation();
  const sets = useQuery({ queryKey: ['agreed-sets', meetingId], queryFn: () => api.listAgreedSets(meetingId) });

  if (sets.isError) {
    return <ErrorNotice message={t('agreedStaff.failed')} error={sets.error} onRetry={() => sets.refetch()} />;
  }
  if (!sets.data) return <p className="text-sm text-muted-foreground">{t('common.loading')}</p>;
  if (sets.data.length === 0) return <p className="text-sm text-muted-foreground">{t('agreedStaff.empty')}</p>;
  return (
    <ul className="space-y-2" data-testid="agreed-points">
      {sets.data.map((set) => (
        <SetCard key={set.set_id} meetingId={meetingId} set={set} language={language} />
      ))}
    </ul>
  );
}
