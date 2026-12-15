import { ClipboardCheck, House, ListChecks, Sparkles } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { NavLink } from 'react-router-dom';
import { cn } from '@/lib/utils';

const TABS = [
  { to: '/dashboard', icon: House, labelKey: 'nav.home' },
  { to: '/meetings', icon: ListChecks, labelKey: 'nav.meetings' },
  { to: '/follow-ups', icon: ClipboardCheck, labelKey: 'nav.commitments' },
  { to: '/copilot', icon: Sparkles, labelKey: 'nav.ask' },
];

/** Phone navigation (under 768px): the four everyday destinations, always in reach. */
export function BottomTabs() {
  const { t } = useTranslation();
  return (
    <nav
      aria-label={t('nav.quick')}
      data-testid="bottom-tabs"
      className="glass fixed inset-x-3 bottom-[calc(12px+env(safe-area-inset-bottom))] z-30 flex gap-1 rounded-full p-1.5"
    >
      {TABS.map(({ to, icon: Icon, labelKey }) => (
        <NavLink
          key={to}
          to={to}
          className={({ isActive }) =>
            cn(
              'flex min-h-12 min-w-0 flex-1 flex-col items-center justify-center gap-0.5 rounded-full px-1 text-[11px] font-medium transition-colors duration-150 ease-spring focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring',
              isActive ? 'bg-link-tint text-link' : 'text-muted-foreground',
            )
          }
        >
          <Icon aria-hidden="true" className="size-5 shrink-0" strokeWidth={1.75} />
          <span className="max-w-full truncate">{t(labelKey)}</span>
        </NavLink>
      ))}
    </nav>
  );
}
