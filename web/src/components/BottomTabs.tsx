import { ClipboardCheck, House, ListChecks, Sparkles } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { NavLink } from 'react-router-dom';
import { cn } from '@/lib/utils';

const TABS = [
  { to: '/dashboard', icon: House, labelKey: 'nav.home' },
  { to: '/meetings', icon: ListChecks, labelKey: 'nav.meetings' },
  { to: '/follow-ups', icon: ClipboardCheck, labelKey: 'followups.title' },
  { to: '/copilot', icon: Sparkles, labelKey: 'nav.ask' },
];

/** Phone navigation (under 768px): the four everyday destinations, always in reach. */
export function BottomTabs() {
  const { t } = useTranslation();
  return (
    <nav
      aria-label={t('nav.quick')}
      data-testid="bottom-tabs"
      className="fixed inset-x-0 bottom-0 z-30 flex border-t border-border bg-sidebar pb-[env(safe-area-inset-bottom)]"
    >
      {TABS.map(({ to, icon: Icon, labelKey }) => (
        <NavLink
          key={to}
          to={to}
          className={({ isActive }) =>
            cn(
              'flex min-h-14 min-w-0 flex-1 flex-col items-center justify-center gap-0.5 px-1 text-[11px] font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring',
              isActive ? 'text-primary' : 'text-muted-foreground',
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
