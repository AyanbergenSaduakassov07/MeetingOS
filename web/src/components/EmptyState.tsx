import type { ReactNode } from 'react';
import { cn } from '@/lib/utils';

/** Design-system empty state: a short title ending in a period, one sentence, at most one action. */
export function EmptyState({
  title,
  hint,
  action,
  className,
  testId = 'empty-state',
}: {
  title: string;
  hint?: string;
  action?: ReactNode;
  className?: string;
  testId?: string;
}) {
  return (
    <div
      className={cn('rounded-lg border border-dashed border-border p-8 text-center', className)}
      data-testid={testId}
    >
      <p className="text-sm font-semibold text-foreground">{title}</p>
      {hint && <p className="mx-auto mt-1 max-w-md text-sm text-muted-foreground">{hint}</p>}
      {action && <div className="mt-4 flex justify-center">{action}</div>}
    </div>
  );
}
