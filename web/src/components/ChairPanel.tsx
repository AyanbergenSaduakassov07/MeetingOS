import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Check } from 'lucide-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ApiError, type ChairItem, api } from '@/lib/api';
import { ErrorNotice } from './ErrorNotice';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';

/** 403/404/422 show the backend's own detail; anything else gets a generic line. */
function useMessage() {
  const { t } = useTranslation();
  return (error: unknown) => {
    if (error instanceof ApiError && [403, 404, 422].includes(error.status) && error.message) return error.message;
    return t('chair.failed');
  };
}

function ChairRow({
  meetingId,
  item,
  people,
}: {
  meetingId: string;
  item: ChairItem;
  people: { id: string; name: string | null }[];
}) {
  const { t } = useTranslation();
  const message = useMessage();
  const queryClient = useQueryClient();
  const isDecision = item.kind === 'decision';
  const [owner, setOwner] = useState(item.owner_id ?? '');
  const [date, setDate] = useState(item.deadline ? item.deadline.slice(0, 10) : '');
  const confirm = useMutation({
    mutationFn: () =>
      api.confirmChair(meetingId, {
        record_id: item.id,
        ...(owner ? { owner_id: owner } : {}),
        // Only non-decisions take a deadline (the backend answers 422 otherwise).
        ...(!isDecision && date ? { deadline: `${date}T00:00:00Z` } : {}),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['chair', meetingId] }),
  });
  const ready = Boolean(owner) && (isDecision || Boolean(date));

  return (
    <li className="space-y-2 rounded-lg border border-border p-3" data-testid="chair-item">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="outline">{t(`chair.kind.${item.kind}`, { defaultValue: item.kind })}</Badge>
        {item.confirmed && (
          <Badge variant="secondary" data-testid="chair-confirmed">
            <Check aria-hidden="true" className="mr-1 size-3" />
            {t('chair.confirmed')}
          </Badge>
        )}
      </div>
      <p className="text-sm">{item.text}</p>
      {!item.confirmed && (
        <div className="flex flex-wrap items-end gap-3">
          <div className="space-y-1.5">
            <Label htmlFor={`chair-owner-${item.id}`}>{t('chair.owner')}</Label>
            <Select value={owner} onValueChange={setOwner}>
              <SelectTrigger id={`chair-owner-${item.id}`} className="w-52">
                <SelectValue placeholder={t('chair.chooseOwner')} />
              </SelectTrigger>
              <SelectContent>
                {people.map((person) => (
                  <SelectItem key={person.id} value={person.id}>
                    {person.name ?? person.id}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          {!isDecision && (
            <div className="space-y-1.5">
              <Label htmlFor={`chair-deadline-${item.id}`}>{t('chair.deadline')}</Label>
              <Input
                id={`chair-deadline-${item.id}`}
                type="date"
                className="w-40"
                value={date}
                onChange={(event) => setDate(event.target.value)}
              />
            </div>
          )}
          <Button type="button" size="sm" disabled={!ready || confirm.isPending} onClick={() => confirm.mutate()}>
            {confirm.isPending ? t('chair.confirming') : t('chair.confirm')}
          </Button>
        </div>
      )}
      {confirm.error && <ErrorNotice message={message(confirm.error)} error={confirm.error} />}
    </li>
  );
}

export function ChairPanel({ meetingId }: { meetingId: string }) {
  const { t } = useTranslation();
  const message = useMessage();
  const chair = useQuery({ queryKey: ['chair', meetingId], queryFn: () => api.getChair(meetingId) });
  // The org's people list: the same source the My work owner picker uses.
  const people = useQuery({ queryKey: ['my-work-people'], queryFn: () => api.getMyWork() });

  if (chair.isError) {
    return <ErrorNotice message={message(chair.error)} error={chair.error} onRetry={() => chair.refetch()} />;
  }
  if (!chair.data) return <p className="text-sm text-muted-foreground">{t('common.loading')}</p>;
  const { items, unconfirmed } = chair.data;

  return (
    <div className="space-y-3" data-testid="chair-panel">
      <p className="text-sm text-muted-foreground">{t('chair.hint')}</p>
      <output className="block text-sm font-medium" data-testid="chair-summary">
        {t('chair.unconfirmed', { count: unconfirmed })}
      </output>
      {people.isError && <p className="text-sm text-destructive">{t('chair.peopleFailed')}</p>}
      {items.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('chair.empty')}</p>
      ) : (
        <ul className="space-y-2">
          {items.map((item) => (
            <ChairRow key={item.id} meetingId={meetingId} item={item} people={people.data?.people ?? []} />
          ))}
        </ul>
      )}
    </div>
  );
}
