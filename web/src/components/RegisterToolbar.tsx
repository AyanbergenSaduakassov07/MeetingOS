import { Search, X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useSearchParams } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

const ALL = '__all';
const SEARCH_MAX_LENGTH = 200;

export interface ToolbarFilter {
  /** URL search param this filter writes. */
  param: string;
  label: string;
  options: readonly { value: string; label: string }[];
  /** Params cleared when this filter changes (e.g. status when the kind changes). */
  resets?: readonly string[];
  /** Value shown when the param is absent; omit to offer an "All" option. */
  fallback?: string;
}

/** Lower-cased search text from the URL, for client-side row matching. */
export function useToolbarQuery(): string {
  const [params] = useSearchParams();
  return (params.get('q') ?? '').trim().toLowerCase();
}

export function matchesQuery(query: string, ...texts: (string | null | undefined)[]): boolean {
  return !query || texts.some((text) => text?.toLowerCase().includes(query));
}

/** Filters, search, count and "Clear filters" for every register; state lives in the URL. */
export function RegisterToolbar({ filters, count }: { filters: ToolbarFilter[]; count: number }) {
  const { t } = useTranslation();
  const [params, setParams] = useSearchParams();
  const owned = ['q', ...filters.filter((f) => !f.fallback).map((f) => f.param)];
  const active = owned.some((param) => params.get(param));

  const update = (changes: Record<string, string | null>, resets: readonly string[] = []) => {
    const next = new URLSearchParams(params);
    for (const param of resets) next.delete(param);
    for (const [param, value] of Object.entries(changes)) {
      if (value) next.set(param, value);
      else next.delete(param);
    }
    setParams(next, { replace: true });
  };

  return (
    <div
      role="toolbar"
      aria-label={t('register.toolbar')}
      className="mt-4 flex flex-wrap items-center gap-2"
    >
      {filters.map((filter) => {
        const current = params.get(filter.param) ?? filter.fallback ?? ALL;
        const options = filter.options.some((o) => o.value === current)
          ? filter.options
          : current === ALL
            ? filter.options
            : [...filter.options, { value: current, label: current }];
        return (
          <Select
            key={filter.param}
            value={current}
            onValueChange={(value) =>
              update({ [filter.param]: value === ALL ? null : value }, filter.resets)
            }
          >
            <SelectTrigger aria-label={filter.label} className="h-10 w-auto min-w-40 gap-1.5">
              <span className="text-muted-foreground">{filter.label}:</span>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {!filter.fallback && <SelectItem value={ALL}>{t('register.all')}</SelectItem>}
              {options.map((option) => (
                <SelectItem key={option.value} value={option.value}>
                  {option.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        );
      })}
      <div className="relative order-first min-w-0 basis-full sm:order-none sm:max-w-72 sm:flex-1 sm:basis-auto">
        <Search
          aria-hidden="true"
          className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground"
        />
        <Input
          type="search"
          value={params.get('q') ?? ''}
          maxLength={SEARCH_MAX_LENGTH}
          onChange={(event) => update({ q: event.target.value })}
          placeholder={t('register.search')}
          aria-label={t('register.search')}
          className="h-10 pl-9"
        />
      </div>
      <p
        className="ml-auto text-sm text-muted-foreground tabular-nums"
        data-testid="register-total"
        data-value={count}
        aria-live="polite"
      >
        {t('register.count', { count })}
      </p>
      {active && (
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={() => update(Object.fromEntries(owned.map((param) => [param, null])))}
        >
          <X aria-hidden="true" className="size-4" />
          {t('register.clearFilters')}
        </Button>
      )}
    </div>
  );
}
