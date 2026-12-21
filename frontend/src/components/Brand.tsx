// The Rombo mark — the soft "A" (ADR 0016). One image, public/brand/rombo-mark.png, used as a mask so
// the mark takes currentColor: black on white in the app, white on dark panels, black on print.

export function BrandMark({ size = 26, className = "" }: { size?: number; className?: string }) {
  const mask = "url(/brand/rombo-mark.png) center / contain no-repeat";
  return (
    <span aria-hidden className={`inline-block shrink-0 bg-current ${className}`}
      style={{ width: size, height: size, mask, WebkitMask: mask, printColorAdjust: "exact", WebkitPrintColorAdjust: "exact" }} />
  );
}

/** Mark + "Rombo" (+ the tagline on documents and the login page). */
export function BrandLogo({ size = 26, tagline = false, className = "" }: { size?: number; tagline?: boolean; className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2 ${className}`}>
      <BrandMark size={size} className="text-ink" />
      <span className="leading-none">
        <b className="block font-semibold tracking-tight text-ink" style={{ fontSize: Math.round(size * 0.62) }}>Rombo</b>
        {tagline && <span className="mt-0.5 block text-2xs text-muted">фабрика сборки окон и дверей</span>}
      </span>
    </span>
  );
}
