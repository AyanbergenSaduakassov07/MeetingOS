import { cn } from '@/lib/utils';

/**
 * Saidkeep mark: two ribbons folding into an S around a speech bubble holding a kept quote.
 * Same paths as docs/brand/*.svg. Spec: docs/SAIDKEEP_DESIGN_SYSTEM.md.
 */
const RIBBONS =
  'M100 290C100 215 140 178 215 160L580 72V190C580 235 555 262 510 274L320 330C278 342 250 368 250 414V556L132 500C112 490 100 478 100 455ZM548 276L640 314C674 328 690 350 690 392V520C690 565 665 590 620 604L182 745V640C182 590 205 568 252 556L470 470C515 452 548 430 548 380Z';
const QUOTES =
  'M365 383a37 37 0 1 0-33 36.8c1.8 15-9.6 32.6-36 43.2l6 12C336 465 365 435 365 383ZM474 380a37 37 0 1 0-33 36.8c1.8 15-9.6 32.6-36 43.2l6 12C445 462 474 432 474 380Z';

export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="48 62 694 694" aria-hidden="true" className={cn('size-6 shrink-0', className)}>
      <path d={RIBBONS} className="fill-primary" />
      <path d={QUOTES} className="fill-primary" />
    </svg>
  );
}

/** Symbol + lowercase wordmark with the leaf dot. The accessible name is the product name. */
export function Logo({ className }: { className?: string }) {
  return (
    <span className={cn('flex items-center gap-2', className)}>
      <LogoMark />
      <span aria-hidden="true" className="text-[16px] font-bold tracking-[-0.04em] text-primary">
        saidkeep<span className="text-leaf">.</span>
      </span>
      <span className="sr-only">Saidkeep</span>
    </span>
  );
}
