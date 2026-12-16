import { type QueryClient, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { type FormEvent, useEffect, useId, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { EmptyState } from '@/components/EmptyState';
import { ErrorNotice } from '@/components/ErrorNotice';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ApiError, api, type GlossaryTerm } from '@/lib/api';
import { useSession } from '@/lib/session';

const KEY = ['glossary'];
const parseAliases = (text: string) =>
  text
    .split(',')
    .map((a) => a.trim())
    .filter(Boolean);

const isForbidden = (error: unknown) => error instanceof ApiError && error.status === 403;

function refreshSessionOnForbidden(queryClient: QueryClient, error: unknown) {
  if (isForbidden(error)) void queryClient.invalidateQueries({ queryKey: ['session'] });
}

/** Why a write failed: 403 means the caller is not an admin (a race with a role change), 422 a bad or duplicate term. */
function useWriteError(error: unknown) {
  const { t } = useTranslation();
  if (!error) return null;
  if (isForbidden(error)) return t('glossary.adminOnly');
  if (error instanceof ApiError && error.status === 422) {
    return /already/i.test(error.message) ? t('glossary.duplicate') : error.message; // detail is English-only
  }
  return t('glossary.saveFailed');
}

function TermForm({
  initial,
  submitLabel,
  pendingLabel,
  onSubmit,
  onCancel,
  pending,
  error,
}: {
  initial?: GlossaryTerm;
  submitLabel: string;
  pendingLabel: string;
  onSubmit: (term: string, aliases: string[]) => void;
  onCancel?: () => void;
  pending: boolean;
  error: unknown;
}) {
  const { t } = useTranslation();
  const [term, setTerm] = useState(initial?.term ?? '');
  const [aliases, setAliases] = useState(initial?.aliases.join(', ') ?? '');
  const message = useWriteError(error);
  const errorId = useId();
  const invalid = message ? { 'aria-invalid': true, 'aria-describedby': errorId } : {};
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (pending) return; // Enter bypasses the disabled button
    onSubmit(term, parseAliases(aliases));
  };
  return (
    <form onSubmit={submit} className="space-y-2" data-testid="glossary-form">
      <div className="flex flex-wrap gap-2">
        <Input
          value={term}
          onChange={(e) => setTerm(e.target.value)}
          aria-label={t('glossary.term')}
          placeholder={t('glossary.term')}
          maxLength={100}
          className="min-w-40 flex-1"
          {...invalid}
        />
        <Input
          value={aliases}
          onChange={(e) => setAliases(e.target.value)}
          aria-label={t('glossary.aliases')}
          placeholder={t('glossary.aliases')}
          className="min-w-56 flex-[2]"
          {...invalid}
        />
        <Button type="submit" disabled={pending || !term.trim()}>
          {pending ? pendingLabel : submitLabel}
        </Button>
        {onCancel && (
          <Button type="button" variant="outline" onClick={onCancel} disabled={pending}>
            {t('common.cancel')}
          </Button>
        )}
      </div>
      {message && <p id={errorId} role="alert" className="text-sm text-destructive">{message}</p>}
    </form>
  );
}

function TermRow({ item, canEdit }: { item: GlossaryTerm; canEdit: boolean }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const editRef = useRef<HTMLButtonElement>(null);
  const [restoreFocus, setRestoreFocus] = useState(false);
  useEffect(() => {
    if (!editing && restoreFocus) {
      editRef.current?.focus();
      setRestoreFocus(false);
    }
  }, [editing, restoreFocus]);
  const closeForm = () => {
    setEditing(false);
    setRestoreFocus(true);
  };
  const refresh = () => queryClient.invalidateQueries({ queryKey: KEY });
  const update = useMutation({
    mutationFn: ({ term, aliases }: { term: string; aliases: string[] }) =>
      api.updateGlossaryTerm(item.id, term, aliases),
    onSuccess: async () => {
      await refresh();
      closeForm();
    },
    onError: async (error) => {
      refreshSessionOnForbidden(queryClient, error);
      if (error instanceof ApiError && error.status === 404) {
        await refresh(); // the term was deleted elsewhere
        closeForm();
      }
    },
  });
  const remove = useMutation({
    mutationFn: () => api.deleteGlossaryTerm(item.id),
    onSuccess: async () => {
      setConfirming(false);
      await refresh();
    },
    onError: async (error) => {
      refreshSessionOnForbidden(queryClient, error);
      if (error instanceof ApiError && error.status === 404) {
        setConfirming(false); // already gone
        await refresh();
      }
    },
  });
  useEffect(() => {
    if (!canEdit) {
      setEditing(false);
      setConfirming(false);
      update.reset();
      remove.reset();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- reset only when edit rights are lost
  }, [canEdit]);
  const removeMessage = isForbidden(remove.error) ? t('glossary.adminOnly') : t('glossary.deleteFailed');

  return (
    <li className="py-3" data-testid="glossary-term">
      {canEdit && editing ? (
        <TermForm
          initial={item}
          submitLabel={t('glossary.save')}
          pendingLabel={t('glossary.saving')}
          pending={update.isPending}
          error={update.error}
          onSubmit={(term, aliases) => update.mutate({ term, aliases })}
          onCancel={() => {
            update.reset();
            closeForm();
          }}
        />
      ) : (
        <div className="flex flex-wrap items-center gap-2">
          <div className="min-w-0 flex-1">
            <p className="font-medium">{item.term}</p>
            {item.aliases.length > 0 && (
              <p className="text-sm text-muted-foreground">{item.aliases.join(', ')}</p>
            )}
          </div>
          {canEdit && (
              <>
              <Button
                ref={editRef}
                type="button"
                size="sm"
                variant="outline"
                aria-label={t('glossary.editTerm', { term: item.term })}
                onClick={() => setEditing(true)}
              >
                {t('glossary.edit')}
              </Button>
              <Button
                type="button"
                size="sm"
                variant="outline"
                aria-label={t('glossary.deleteTerm', { term: item.term })}
                disabled={remove.isPending}
                onClick={() => {
                  remove.reset();
                  setConfirming(true);
                }}
              >
                {t('glossary.delete')}
              </Button>
              </>
          )}
        </div>
      )}
      {!canEdit && (isForbidden(update.error) || isForbidden(remove.error)) && (
        <p role="alert" className="text-sm text-destructive">{t('glossary.adminOnly')}</p>
      )}
      <AlertDialog open={canEdit && confirming} onOpenChange={setConfirming}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{t('glossary.deleteTitle')}</AlertDialogTitle>
            <AlertDialogDescription>{t('glossary.deleteBody', { term: item.term })}</AlertDialogDescription>
          </AlertDialogHeader>
          {remove.error && <p role="alert" className="text-sm text-destructive">{removeMessage}</p>}
          <AlertDialogFooter>
            <AlertDialogCancel disabled={remove.isPending}>{t('common.cancel')}</AlertDialogCancel>
            <AlertDialogAction
              disabled={remove.isPending}
              onClick={(event) => {
                event.preventDefault(); // stay open until the call settles
                remove.mutate();
              }}
            >
              {remove.isPending ? t('glossary.deleting') : t('glossary.delete')}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </li>
  );
}

/** Org glossary: terms and aliases that steer transcription, extraction and search. */
export function GlossarySettings() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [formKey, setFormKey] = useState(0); // remounting clears the add form after a save
  const { isAdmin } = useSession();
  const terms = useQuery({ queryKey: KEY, queryFn: api.listGlossary });
  const add = useMutation({
    mutationFn: ({ term, aliases }: { term: string; aliases: string[] }) =>
      api.addGlossaryTerm(term, aliases),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: KEY });
      add.reset();
      setFormKey((k) => k + 1);
    },
    onError: (error) => refreshSessionOnForbidden(queryClient, error),
  });

  return (
    <div className="mx-auto max-w-4xl px-6 py-6" data-testid="glossary-settings">
      <h2 className="font-display text-xl font-semibold">{t('glossary.title')}</h2>
      <p className="mt-2 max-w-2xl text-sm text-muted-foreground">{t('glossary.help')}</p>
      {isAdmin ? (
        <div className="mt-4">
          <TermForm
            key={formKey}
            submitLabel={t('glossary.add')}
            pendingLabel={t('glossary.adding')}
            pending={add.isPending}
            error={add.error}
            onSubmit={(term, aliases) => add.mutate({ term, aliases })}
          />
        </div>
      ) : (
        <p className="mt-4 text-sm text-muted-foreground" data-testid="glossary-readonly">
          {t('glossary.readOnly')}
        </p>
      )}
      {!isAdmin && isForbidden(add.error) && (
        <p role="alert" className="text-sm text-destructive">{t('glossary.adminOnly')}</p>
      )}
      <div className="mt-6">
        {terms.isError ? (
          <ErrorNotice message={t('glossary.loadFailed')} error={terms.error} onRetry={() => terms.refetch()} />
        ) : !terms.data ? (
          <p className="text-sm text-muted-foreground">{t('common.loading')}</p>
        ) : terms.data.length === 0 ? (
          <EmptyState title={t('glossary.emptyTitle')} hint={t('glossary.emptyHint')} />
        ) : (
          <ul className="divide-y divide-border rounded-lg border border-border bg-card px-4">
            {terms.data.map((item) => (
              <TermRow key={item.id} item={item} canEdit={isAdmin} />
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
