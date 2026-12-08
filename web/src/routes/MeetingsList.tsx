import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertCircle, Loader2, Upload } from 'lucide-react';
import { useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, useNavigate } from 'react-router-dom';
import { ConsentDialog } from '@/components/ConsentDialog';
import { ErrorNotice } from '@/components/ErrorNotice';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import { languageName } from '@/i18n';
import { api, type MeetingListEntry, type MeetingSort } from '@/lib/api';
import { formatTimestamp } from '@/lib/playback';
import { cn } from '@/lib/utils';

const STATUS_STYLES: Record<string, string> = {
  completed: 'bg-good-tint text-good',
  processing: 'bg-warn-tint text-warn',
  analyzing: 'bg-warn-tint text-warn',
  queued: 'bg-warn-tint text-warn',
  failed: 'bg-destructive/10 text-destructive',
};

const SORT_OPTIONS = ['newest', 'oldest', 'title'] as const;
const ITEM_TYPES = ['decisions', 'actions', 'risks', 'commitments'] as const;
const PAGE_SIZE = 50;
const SEARCH_MAX_LENGTH = 200;

function MeetingRow({ meeting }: { meeting: MeetingListEntry }) {
  const { t, i18n } = useTranslation();
  const populatedItems = ITEM_TYPES.filter((type) => meeting.item_counts[type] > 0);

  return (
    <li>
      <Link
        to={`/meetings/${meeting.id}`}
        data-testid="meeting-row"
        className="flex min-h-16 items-start gap-3 rounded-lg border border-border bg-card p-4 transition-colors hover:border-muted-foreground/30 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
      >
        <div className="min-w-0 flex-1">
          <p className="wrap-anywhere font-medium">{meeting.title}</p>
          {meeting.gist && (
            <p className="mt-1 line-clamp-1 text-sm text-muted-foreground">{meeting.gist}</p>
          )}
          <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-2 text-xs text-muted-foreground">
            {meeting.language && (
              <span className="rounded-md bg-muted px-2 py-0.5 font-medium text-foreground">
                {languageName(meeting.language, i18n.language)}
              </span>
            )}
            {meeting.created_at && (
              <span>{new Date(meeting.created_at).toLocaleDateString(i18n.language)}</span>
            )}
            {meeting.audio_duration_seconds != null && (
              <span className="font-mono tabular-nums">
                {formatTimestamp(meeting.audio_duration_seconds * 1000)}
              </span>
            )}
          </div>
          {populatedItems.length > 0 && (
            <dl className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs text-muted-foreground">
              {populatedItems.map((type) => (
                <div key={type} className="flex gap-1">
                  <dt>{t(`tabs.${type}`)}</dt>
                  <dd className="font-semibold tabular-nums text-foreground">
                    {meeting.item_counts[type]}
                  </dd>
                </div>
              ))}
            </dl>
          )}
        </div>
        <span
          className={cn(
            'shrink-0 rounded-full px-2.5 py-1 text-xs font-medium',
            STATUS_STYLES[meeting.status] ?? 'bg-muted text-muted-foreground',
          )}
        >
          {t(`status.${meeting.status}`, meeting.status)}
        </span>
      </Link>
    </li>
  );
}

export function MeetingsList() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const fileRef = useRef<HTMLInputElement>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const [search, setSearch] = useState('');
  const [sort, setSort] = useState<MeetingSort>('newest');
  const [offset, setOffset] = useState(0);

  const meetings = useQuery({
    queryKey: ['meetings', 'catalog', search, sort, offset],
    queryFn: ({ signal }) =>
      api.browseMeetings({ q: search, sort, offset, limit: PAGE_SIZE + 1 }, signal),
  });
  const rows = meetings.data?.slice(0, PAGE_SIZE) ?? [];
  const hasNextPage = (meetings.data?.length ?? 0) > PAGE_SIZE;

  const upload = useMutation({
    mutationFn: ({ file, note, language }: { file: File; note: string; language: string | null }) =>
      api.uploadMeeting(file, file.name.replace(/\.[^.]+$/, ''), note, language),
    onSuccess: async (meeting) => {
      setUploadError(null);
      await queryClient.invalidateQueries({ queryKey: ['meetings'] });
      navigate(`/meetings/${meeting.id}`);
    },
    onError: (error) =>
      setUploadError(error instanceof Error ? error.message : t('common.unknownError')),
  });

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 sm:py-10">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="font-display text-3xl font-semibold tracking-tight">
          {t('meetings.title')}
        </h1>

        <div>
          <input
            ref={fileRef}
            type="file"
            aria-label={t('nav.upload')}
            tabIndex={-1}
            accept="audio/*,.wav,.mp3,.m4a,.ogg,.flac,.webm"
            className="sr-only"
            data-testid="upload-input"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) setPendingFile(file);
              event.target.value = '';
            }}
          />
          <button
            type="button"
            data-testid="upload-button"
            disabled={upload.isPending}
            onClick={() => fileRef.current?.click()}
            className="inline-flex min-h-11 items-center gap-2 rounded-md bg-primary px-4 text-sm font-semibold text-primary-foreground transition-opacity duration-150 hover:opacity-90 disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
          >
            {upload.isPending ? (
              <Loader2 aria-hidden="true" className="size-4 animate-spin" />
            ) : (
              <Upload aria-hidden="true" className="size-4" />
            )}
            {upload.isPending ? t('meetings.uploading') : t('nav.upload')}
          </button>
        </div>
      </div>

      <ConsentDialog
        file={pendingFile}
        onCancel={() => setPendingFile(null)}
        onConfirm={(file, note, language) => {
          setPendingFile(null);
          upload.mutate({ file, note, language });
        }}
      />

      {uploadError && (
        <p
          role="alert"
          data-testid="upload-error"
          className="mt-4 flex items-center gap-2 rounded-md bg-destructive/10 px-4 py-3 text-sm text-destructive"
        >
          <AlertCircle aria-hidden="true" className="size-4 shrink-0" />
          {uploadError}
        </p>
      )}

      <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
        <search className="w-full sm:w-auto">
          <form
            className="flex flex-wrap items-center gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              const value = new FormData(event.currentTarget).get('q');
              setSearch(typeof value === 'string' ? value.trim() : '');
              setOffset(0);
            }}
            onReset={(event) => {
              setSearch('');
              setOffset(0);
              event.currentTarget.querySelector('input')?.focus();
            }}
          >
            <Input
              name="q"
              type="search"
              maxLength={SEARCH_MAX_LENGTH}
              placeholder={t('meetings.searchPlaceholder')}
              aria-label={t('meetings.searchPlaceholder')}
              className="min-w-0 flex-1 sm:min-w-60"
            />
            <Button type="submit" variant="secondary" className="rounded-md">
              {t('nav.search')}
            </Button>
            {search && (
              <Button type="reset" variant="ghost" className="rounded-md">
                {t('meetings.clearSearch')}
              </Button>
            )}
          </form>
        </search>
        <label className="flex items-center gap-2 text-sm text-muted-foreground">
          {t('meetings.sort')}
          <select
            value={sort}
            onChange={(event) => {
              setSort(event.target.value as MeetingSort);
              setOffset(0);
            }}
            className="h-10 rounded-md border border-input bg-background px-2 text-sm text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          >
            {SORT_OPTIONS.map((option) => (
              <option key={option} value={option}>
                {t(`meetings.sortOrder.${option}`)}
              </option>
            ))}
          </select>
        </label>
      </div>

      {meetings.isError && (
        <ErrorNotice
          className="mt-8"
          message={t('meetings.listFailed')}
          error={meetings.error}
          onRetry={() => void meetings.refetch()}
        />
      )}

      {meetings.isSuccess && rows.length === 0 && (
        <output className="mt-6 block rounded-lg border border-dashed border-border p-10 text-center">
          <span className="block font-medium">
            {t(search || offset ? 'meetings.noResults' : 'meetings.empty')}
          </span>
          {!search && offset === 0 && (
            <span className="mt-1 block text-sm text-muted-foreground">
              {t('meetings.emptyHint')}
            </span>
          )}
        </output>
      )}

      <ul
        aria-busy={meetings.isLoading || undefined}
        className="mt-6 space-y-2"
        data-testid="meeting-list"
      >
        {meetings.isLoading && (
          <>
            <li className="sr-only">{t('common.loading')}</li>
            {[1, 2, 3].map((row) => (
              <li
                key={row}
                aria-hidden="true"
                className="flex min-h-16 items-center gap-4 rounded-lg border border-border bg-card px-4 py-3"
              >
                <div className="min-w-0 flex-1 space-y-1">
                  <Skeleton className="h-4 w-3/4 max-w-64" />
                  <Skeleton className="h-3 w-1/2 max-w-32" />
                </div>
                <Skeleton className="h-6 w-16 rounded-full" />
              </li>
            ))}
          </>
        )}
        {rows.map((meeting) => (
          <MeetingRow key={meeting.id} meeting={meeting} />
        ))}
      </ul>
      {(offset > 0 || hasNextPage) && (
        <nav
          aria-label={t('meetings.pagination')}
          className="mt-5 flex flex-wrap items-center gap-3 text-sm"
        >
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={offset === 0}
            onClick={() => setOffset(offset - PAGE_SIZE)}
          >
            {t('meetings.previousPage')}
          </Button>
          <span className="text-muted-foreground">
            {t('meetings.page', { number: offset / PAGE_SIZE + 1 })}
          </span>
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={!hasNextPage}
            onClick={() => setOffset(offset + PAGE_SIZE)}
          >
            {t('meetings.nextPage')}
          </Button>
        </nav>
      )}
    </div>
  );
}
