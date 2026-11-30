const BADGE_STYLES = {
  eligible: {
    pill: "bg-emerald-50 text-emerald-900 border-emerald-200/90",
    dot: "bg-emerald-600",
  },
  verified: {
    pill: "bg-emerald-50 text-emerald-900 border-emerald-200/90",
    dot: "bg-emerald-600",
  },
  warning: {
    pill: "bg-amber-50 text-amber-900 border-amber-200/90",
    dot: "bg-amber-500",
  },
  unverified: {
    pill: "bg-amber-50 text-amber-900 border-amber-200/90",
    dot: "bg-amber-500",
  },
  demo: {
    pill: "bg-amber-50/90 text-amber-900 border-amber-200/90",
    dot: "bg-amber-500",
  },
  blocked: {
    pill: "bg-rose-50 text-rose-900 border-rose-200/90",
    dot: "bg-rose-500",
  },
  rejected: {
    pill: "bg-rose-50 text-rose-900 border-rose-200/90",
    dot: "bg-rose-500",
  },
  neutral: {
    pill: "bg-[#EFE7DA]/85 text-stone-700 border-[#DFD4C2]",
    dot: "bg-stone-500",
  },
};

const SIZE_STYLES = {
  sm: "px-2 py-0.5 text-[10px]",
  md: "px-2.5 py-1 text-[11px]",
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
      className={`inline-flex items-center gap-1.5 rounded-full border font-semibold uppercase tracking-wider whitespace-nowrap ${style.pill} ${
        SIZE_STYLES[size] || SIZE_STYLES.sm
      } ${className}`}
    >
      {dot && <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${style.dot}`} />}
      <span>{children}</span>
    </span>
  );
}

export default Badge;
