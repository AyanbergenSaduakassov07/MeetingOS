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
const PAGE_SIZE = 50;
const SEARCH_MAX_LENGTH = 200;

const COUNT_COLUMNS = ['decisions', 'actions', 'risks'] as const;
const TH = 'px-3 py-2.5 text-left text-xs font-medium text-muted-foreground';

function MeetingRow({ meeting }: { meeting: MeetingListEntry }) {
  const { t, i18n } = useTranslation();
  const language = meeting.language ? languageName(meeting.language, i18n.language) : null;
  const recorded = meeting.created_at
    ? new Date(meeting.created_at).toLocaleDateString(i18n.language)
    : null;

  return (
    <tr
      data-testid="meeting-row"
      className="relative border-t border-border align-top transition-colors hover:bg-muted/50 focus-within:bg-muted/50"
    >
      <td className="px-3 py-3">
        {/* Stretched link: the whole row is one click target, one tab stop. */}
        <Link
          to={`/meetings/${meeting.id}`}
          className="wrap-anywhere font-medium after:absolute after:inset-0 focus-visible:outline-none after:focus-visible:ring-2 after:focus-visible:ring-inset after:focus-visible:ring-ring"
        >
          {meeting.title}
        </Link>
        {meeting.gist && (
          <p className="mt-0.5 line-clamp-1 text-sm text-muted-foreground">{meeting.gist}</p>
        )}
        <p className="mt-1 text-xs text-muted-foreground sm:hidden">
          {[language, recorded].filter(Boolean).join(' · ')}
        </p>
      </td>
      <td className="hidden px-3 py-3 text-sm sm:table-cell">{language ?? '—'}</td>
      <td className="hidden px-3 py-3 text-sm whitespace-nowrap md:table-cell">
        {recorded ?? '—'}
      </td>
      <td className="hidden px-3 py-3 font-mono text-sm tabular-nums md:table-cell">
        {meeting.audio_duration_seconds != null
          ? formatTimestamp(meeting.audio_duration_seconds * 1000)
          : '—'}
      </td>
      {COUNT_COLUMNS.map((type) => (
        <td
          key={type}
          className={cn(
            'hidden px-3 py-3 text-right text-sm tabular-nums lg:table-cell',
            meeting.item_counts[type] === 0 ? 'text-muted-foreground' : 'font-semibold',
          )}
        >
          {meeting.item_counts[type]}
        </td>
      ))}
      <td className="px-3 py-3 text-right">
        <span
          className={cn(
            'inline-block rounded-full px-2.5 py-1 text-xs font-medium whitespace-nowrap',
            STATUS_STYLES[meeting.status] ?? 'bg-muted text-muted-foreground',
          )}
        >
          {t(`status.${meeting.status}`, meeting.status)}
        </span>
      </td>
    </tr>
  );
}

function MeetingsTableHead() {
  const { t } = useTranslation();
  return (
    <thead className="sticky top-0 z-10 bg-muted">
      <tr>
        <th className={TH}>{t('meetings.columns.title')}</th>
        <th className={cn(TH, 'hidden sm:table-cell')}>{t('meetings.columns.language')}</th>
        <th className={cn(TH, 'hidden md:table-cell')}>{t('meetings.recorded')}</th>
        <th className={cn(TH, 'hidden md:table-cell')}>{t('meetings.duration')}</th>
        {COUNT_COLUMNS.map((type) => (
          <th key={type} className={cn(TH, 'hidden text-right lg:table-cell')}>
            {t(`tabs.${type}`)}
          </th>
        ))}
        <th className={cn(TH, 'text-right')}>{t('meetings.columns.status')}</th>
      </tr>
    </thead>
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

      {(meetings.isLoading || rows.length > 0) && (
        <div className="mt-6 rounded-lg border border-border">
          <table className="w-full text-sm" aria-busy={meetings.isLoading || undefined}>
            <caption className="sr-only">{t('meetings.title')}</caption>
            <MeetingsTableHead />
            <tbody data-testid="meeting-list">
              {meetings.isLoading &&
                [1, 2, 3].map((row) => (
                  <tr key={row} className="border-t border-border">
                    <td colSpan={COUNT_COLUMNS.length + 5} className="px-3 py-3">
                      <div aria-hidden="true">
                        <Skeleton className="h-4 w-3/4 max-w-64" />
                        <Skeleton className="mt-2 h-3 w-1/2 max-w-32" />
                      </div>
                    </td>
                  </tr>
                ))}
              {rows.map((meeting) => (
                <MeetingRow key={meeting.id} meeting={meeting} />
              ))}
            </tbody>
          </table>
          {meetings.isLoading && <span className="sr-only">{t('common.loading')}</span>}
        </div>
      )}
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
