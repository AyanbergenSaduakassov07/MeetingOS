import { useMutation, useQuery } from '@tanstack/react-query';
import { Send, Sparkles } from 'lucide-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { type Approval, ApiError, api } from '@/lib/api';
import { AiLabel } from './MinutesApproval';
import { ErrorNotice } from './ErrorNotice';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';

const LANGUAGES = ['en', 'ru', 'kk'] as const;

/** Maps a failed call to a translated message: 409 = not approved or nothing to follow up, 404 = gone. */
function useMessage() {
  const { t } = useTranslation();
  return (error: unknown) => {
    if (error instanceof ApiError && error.status === 409) return t('followupLetter.conflict');
    if (error instanceof ApiError && error.status === 404) return t('followupLetter.notFound');
    return t('followupLetter.failed');
  };
}

export function FollowUpLetter({ meetingId, language }: { meetingId: string; language: string }) {
  const { t } = useTranslation();
  const message = useMessage();
  const entities = useQuery({ queryKey: ['entities'], queryFn: api.listEntities });
  const [entityId, setEntityId] = useState('');
  const [lang, setLang] = useState(
    LANGUAGES.includes(language as (typeof LANGUAGES)[number]) ? language : 'en',
  );
  const [name, setName] = useState('');
  const [approval, setApproval] = useState<Approval | null>(null);
  const [sentAt, setSentAt] = useState<string | null>(null);

  const draft = useMutation({
    mutationFn: () => api.draftFollowup(meetingId, entityId, lang),
    onSuccess: (row) => {
      setApproval(row);
      setSentAt(null);
    },
  });
  // The draft starts in `draft`; a named reviewer must be set before the same person approves.
  const approve = useMutation({
    mutationFn: async () => {
      if (!approval) throw new Error('no draft');
      const reviewer = name.trim();
      if (approval.state === 'draft') await api.sendForReview(approval.id, [reviewer]);
      return api.approveMinutes(approval.id, reviewer);
    },
    onSuccess: setApproval,
  });
  const send = useMutation({
    mutationFn: () => {
      if (!approval) throw new Error('no draft');
      return api.sendFollowup(approval.id);
    },
    onSuccess: (result) => setSentAt(result.sent_at),
  });

  const approved = approval?.state === 'approved' || approval?.state === 'signed';
  const error = draft.error ?? approve.error ?? send.error;

  return (
    <div className="space-y-3" data-testid="followup-letter">
      <p className="text-sm text-muted-foreground">{t('followupLetter.hint')}</p>
      <div className="flex flex-wrap items-end gap-3">
        <div className="space-y-1.5">
          <Label htmlFor="followup-entity">{t('followupLetter.counterparty')}</Label>
          <Select value={entityId} onValueChange={setEntityId}>
            <SelectTrigger id="followup-entity" className="w-52">
              <SelectValue placeholder={t('followupLetter.choose')} />
            </SelectTrigger>
            <SelectContent>
              {(entities.data ?? []).map((entity) => (
                <SelectItem key={entity.id} value={entity.id}>
                  {entity.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="followup-language">{t('followupLetter.language')}</Label>
          <Select value={lang} onValueChange={setLang}>
            <SelectTrigger id="followup-language" className="w-28">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {LANGUAGES.map((code) => (
                <SelectItem key={code} value={code}>
                  {code.toUpperCase()}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <Button
          type="button"
          size="sm"
          disabled={!entityId || draft.isPending}
          onClick={() => draft.mutate()}
        >
          <Sparkles aria-hidden="true" />
          {draft.isPending ? t('followupLetter.drafting') : t('followupLetter.draft')}
        </Button>
      </div>
      {entities.isError && <p className="text-sm text-destructive">{t('followupLetter.noEntities')}</p>}
      {entities.isSuccess && entities.data.length === 0 && (
        <p className="text-sm text-muted-foreground">{t('followupLetter.noEntities')}</p>
      )}

      {approval && (
        <div className="space-y-2">
          <AiLabel approval={approval} />
          <pre
            className="whitespace-pre-wrap rounded-lg border border-border bg-muted/30 p-3 text-sm"
            data-testid="followup-text"
          >
            {approval.text}
          </pre>
          <div className="flex flex-wrap items-center gap-2">
            {!approved && (
              <>
                <Input
                  aria-label={t('approval.yourName')}
                  placeholder={t('approval.yourName')}
                  className="h-8 w-44"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                />
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={!name.trim() || approve.isPending}
                  onClick={() => approve.mutate()}
                >
                  {t('followupLetter.approve')}
                </Button>
              </>
            )}
            <Button
              type="button"
              size="sm"
              disabled={!approved || send.isPending || sentAt !== null}
              onClick={() => send.mutate()}
            >
              <Send aria-hidden="true" />
              {t('followupLetter.send')}
            </Button>
            {!approved && (
              <span className="text-xs text-muted-foreground">{t('followupLetter.needsApproval')}</span>
            )}
          </div>
          {sentAt && (
            <output className="block text-sm text-muted-foreground">
              {t('followupLetter.sent', { date: new Date(sentAt).toLocaleString() })}
            </output>
          )}
        </div>
      )}
      {error && <ErrorNotice message={message(error)} error={error} />}
    </div>
  );
}
