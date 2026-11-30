const BADGE_STYLES = {
  eligible: {
    pill: "bg-emerald-100 text-emerald-800 border-emerald-200",
    dot: "bg-emerald-500",
  },
  verified: {
    pill: "bg-emerald-100 text-emerald-800 border-emerald-200",
    dot: "bg-emerald-500",
  },
  warning: {
    pill: "bg-amber-100 text-amber-800 border-amber-200",
    dot: "bg-amber-500",
  },
  unverified: {
    pill: "bg-amber-100 text-amber-800 border-amber-200",
    dot: "bg-amber-500",
  },
  demo: {
    pill: "bg-amber-100 text-amber-800 border-amber-200",
    dot: "bg-amber-500",
  },
  blocked: {
    pill: "bg-rose-100 text-rose-800 border-rose-200",
    dot: "bg-rose-500",
  },
  rejected: {
    pill: "bg-rose-100 text-rose-800 border-rose-200",
    dot: "bg-rose-500",
  },
  neutral: {
    pill: "bg-stone-100 text-stone-700 border-stone-200",
    dot: "bg-stone-500",
  },
};

const SIZE_STYLES = {
  sm: "px-2.5 py-0.5 text-[10px]",
  md: "px-3 py-1 text-[11px]",
};

export function Badge({
  variant = "neutral",
  size = "sm",
  dot = false,
  className = "",
  children,
}) {
  const style = BADGE_STYLES[variant] || BADGE_STYLES.neutral;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-bold uppercase tracking-wider whitespace-nowrap ${style.pill} ${
        SIZE_STYLES[size] || SIZE_STYLES.sm
      } ${className}`}
    >
      {dot && <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${style.dot}`} />}
      <span>{children}</span>
    </span>
  );
}

export default Badge;
