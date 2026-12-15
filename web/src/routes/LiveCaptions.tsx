import { useQuery } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { type Caption, type LiveLanguage, liveApi } from '@/lib/live';

export const ORIGINAL = 'original';
const BASE_REM = 1.125; // text-lg
const SEARCH_FROM = 8; // show the filter once the list is long enough to need it

export function useLiveLanguages() {
  return useQuery({
    queryKey: ['live-languages'],
    queryFn: liveApi.languages,
    staleTime: Infinity,
  });
}

export function LanguagePicker({
  value,
  onChange,
  languages,
  id,
  originalLabel,
}: {
  value: string;
  onChange: (v: string) => void;
  languages: LiveLanguage[];
  id: string;
  originalLabel?: string;
}) {
  const { t } = useTranslation();
  const [filter, setFilter] = useState('');
  const needle = filter.trim().toLowerCase();
  // the chosen language stays listed so the trigger can always show it
  const shown = needle
    ? languages.filter(
        (l) => l.code === value || `${l.native} ${l.name} ${l.code}`.toLowerCase().includes(needle),
      )
    : languages;
  return (
    <div className="flex w-full flex-col gap-1 sm:w-56">
      {languages.length >= SEARCH_FROM && (
        <Input
          type="search"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          aria-label={t('live.searchLanguages')}
          placeholder={t('live.searchLanguages')}
          className="h-8"
        />
      )}
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger id={id} className="w-full">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value={ORIGINAL}>{originalLabel ?? t('live.original')}</SelectItem>
          {shown.map((l) => (
            <SelectItem key={l.code} value={l.code}>
              {l.native} · {l.name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}

/** Scrolling caption list: original text, with the chosen translation under it. */
export function CaptionList({
  captions,
  partial,
  lang,
  languages,
  scale = 1,
  sideBySide = false,
}: {
  captions: Caption[];
  partial: string;
  lang: string | null;
  languages: LiveLanguage[];
  scale?: number;
  sideBySide?: boolean;
}) {
  const { t } = useTranslation();
  const end = useRef<HTMLDivElement>(null);
  const rtl = languages.find((l) => l.code === lang)?.rtl ?? false;

  // biome-ignore lint/correctness/useExhaustiveDependencies: new captions are the trigger to scroll
  useEffect(() => {
    end.current?.scrollIntoView({ block: 'end' });
  }, [captions.length, partial]);

  if (!captions.length && !partial) {
    return <p className="py-12 text-center text-muted-foreground">{t('live.waiting')}</p>;
  }
  return (
    <div className="space-y-4 leading-relaxed" style={{ fontSize: `${scale * BASE_REM}rem` }}>
      {/* only finals are announced; the partial line sits outside the live region */}
      <div aria-live="polite" className="space-y-4">
        {captions.map((c) => {
          // null = loaded from the snapshot untranslated (said before this language was opened): show the original.
          const showTranslation = lang && c.language !== lang && c.translation !== null;
          return (
            <div key={c.segment_id}>
              {showTranslation ? (
                <div className={sideBySide ? 'grid grid-cols-2 gap-6' : undefined}>
                  <p
                    dir={rtl ? 'rtl' : 'ltr'}
                    className={`text-[1.111em] leading-[1.4] font-medium ${sideBySide ? 'order-2' : ''}`}
                  >
                    {c.translation ?? (
                      <span className="text-muted-foreground italic">
                        {c.translationFailed ? t('live.translationFailed') : t('live.translating')}
                      </span>
                    )}
                  </p>
                  <p
                    className={
                      sideBySide
                        ? 'order-1 text-[1.111em] leading-[1.4]'
                        : 'text-[0.778em] leading-[1.4] text-muted-foreground'
                    }
                  >
                    {c.text}
                  </p>
                </div>
              ) : (
                <p className="text-[1.111em] leading-[1.4]">{c.text}</p>
              )}
            </div>
          );
        })}
      </div>
      {partial && (
        <p
          data-testid="caption-partial"
          className="text-[1.111em] leading-[1.4] text-muted-foreground italic"
        >
          {partial}
        </p>
      )}
      <div ref={end} />
    </div>
  );
}
