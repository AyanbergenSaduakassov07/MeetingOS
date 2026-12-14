import { useSearchParams } from 'react-router-dom';
import { cn } from '@/lib/utils';

export interface RegisterTab {
  /** Value written to the `view` param; the first tab is the default and clears it. */
  value: string;
  label: string;
}

export const VIEW_PARAM = 'view';

/** Saved views above the toolbar; the active one lives in the URL so it composes with the filters. */
export function RegisterTabs({ tabs, label }: { tabs: RegisterTab[]; label: string }) {
  const [params, setParams] = useSearchParams();
  const current = tabs.find((tab) => tab.value === params.get(VIEW_PARAM)) ?? tabs[0];

  const select = (value: string) => {
    const next = new URLSearchParams(params);
    if (value === tabs[0]?.value) next.delete(VIEW_PARAM);
    else next.set(VIEW_PARAM, value);
    setParams(next, { replace: true });
  };

  return (
    <nav aria-label={label} className="mt-5 flex flex-wrap gap-1 border-b border-border">
      {tabs.map((tab) => {
        const active = tab === current;
        return (
          <button
            key={tab.value}
            type="button"
            aria-pressed={active}
            onClick={() => select(tab.value)}
            className={cn(
              '-mb-px min-h-10 border-b-2 px-3 text-sm font-medium focus-visible:outline-2 focus-visible:outline-ring',
              active
                ? 'border-primary text-foreground'
                : 'border-transparent text-muted-foreground hover:text-foreground',
            )}
          >
            {tab.label}
          </button>
        );
      })}
    </nav>
  );
}
