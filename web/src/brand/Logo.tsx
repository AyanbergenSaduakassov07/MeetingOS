import { cn } from '@/lib/utils';

/** Kept quote: a closing quotation resting on a record line. Spec: docs/SAIDKEEP_DESIGN_SYSTEM.md. */
const QUOTE =
  'M8 12a3.5 3.5 0 0 1 7 0c0 3.9-2.3 6.9-5.6 8l-.9-1.7c1.6-.8 2.6-2 2.9-3.3A3.5 3.5 0 0 1 8 12z';

export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true" className={cn('size-6 shrink-0', className)}>
      <rect width="32" height="32" rx="8" className="fill-primary" />
      <g className="fill-primary-foreground">
        <path d={QUOTE} />
        <path d={QUOTE} transform="translate(8.6 0)" />
      </g>
      <rect x="8" y="23.2" width="16" height="2.2" rx="1.1" className="fill-sage" />
    </svg>
  );
}

/** Symbol + lowercase wordmark. The accessible name is the product name. */
export function Logo({ className }: { className?: string }) {
  return (
    <span className={cn('flex items-center gap-2', className)}>
      <LogoMark />
      <span
        aria-hidden="true"
        className="text-[15px] font-semibold tracking-[-0.03em] text-primary"
      >
        saidkeep
      </span>
      <span className="sr-only">Saidkeep</span>
    </span>
  );
}
