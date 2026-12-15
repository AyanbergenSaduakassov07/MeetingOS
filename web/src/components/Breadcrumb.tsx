import { Fragment } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { cn } from '@/lib/utils';

export interface Crumb {
  label: string;
  /** Omit for the current page. */
  to?: string;
}

/** "Workspace / Overview" trail above a page title; the last crumb is the current page. */
export function Breadcrumb({ items, className }: { items: Crumb[]; className?: string }) {
  const { t } = useTranslation();
  return (
    <nav
      aria-label={t('nav.breadcrumb')}
      className={cn('min-w-0 text-sm text-muted-foreground', className)}
    >
      <ol className="flex min-w-0 items-center gap-1.5">
        {items.map((item, index) => (
          <Fragment key={`${index}-${item.label}`}>
            {index > 0 && (
              <li aria-hidden="true" className="select-none text-muted-foreground/60">
                /
              </li>
            )}
            <li className={cn('min-w-0', index === items.length - 1 && 'truncate')}>
              {item.to ? (
                <Link to={item.to} className="hover:text-foreground hover:underline">
                  {item.label}
                </Link>
              ) : (
                <span aria-current="page">{item.label}</span>
              )}
            </li>
          </Fragment>
        ))}
      </ol>
    </nav>
  );
}
