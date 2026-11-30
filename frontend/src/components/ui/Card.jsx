const SURFACE_VARIANTS = {
  default:
    "bg-[#FFFDF9] border border-[#E7DFD3] shadow-[0_1px_2px_rgba(28,25,23,0.04)]",
  tinted:
    "bg-[#F3ECE1]/90 border border-[#E3D8C8]",
  interactive:
    "bg-[#FFFDF9] border border-[#E7DFD3] shadow-[0_1px_2px_rgba(28,25,23,0.04)] transition-all duration-200 hover:-translate-y-0.5 hover:border-[#1B4332]/35 hover:shadow-[0_12px_28px_-14px_rgba(27,67,50,0.18)]",
};

export function Card({
  variant = "default",
  title = null,
  subtitle = null,
  action = null,
  noPadding = false,
  className = "",
  children,
  ...props
}) {
  const hasConvenienceHeader = title != null || subtitle != null || action != null;

  return (
    <section
      className={`rounded-2xl ${SURFACE_VARIANTS[variant] || SURFACE_VARIANTS.default} ${
        noPadding || !hasConvenienceHeader ? "" : "p-5 sm:p-6"
      } ${!hasConvenienceHeader && !noPadding ? "p-5 sm:p-6" : ""} ${className}`}
      {...props}
    >
      {hasConvenienceHeader && (
        <div
          className={`flex flex-wrap items-start justify-between gap-3 ${
            noPadding ? "px-5 sm:px-6 pt-5 sm:pt-6 pb-4" : "mb-4"
          }`}
        >
          <div className="min-w-0">
            {title && (
              <h2 className="text-base sm:text-lg font-semibold tracking-tight text-stone-900">
                {title}
              </h2>
            )}
            {subtitle && (
              <p className="text-xs sm:text-sm text-stone-500 mt-0.5 leading-relaxed">
                {subtitle}
              </p>
            )}
          </div>
          {action && <div className="shrink-0">{action}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

export function CardHeader({ className = "", children, ...props }) {
  return (
    <div className={`pb-4 border-b border-[#EFE7DA] mb-4 ${className}`} {...props}>
      {children}
    </div>
  );
}

export function CardContent({ className = "", children, ...props }) {
  return (
    <div className={className} {...props}>
      {children}
    </div>
  );
}

export function CardFooter({ className = "", children, ...props }) {
  return (
    <div className={`pt-4 mt-4 border-t border-[#EFE7DA] ${className}`} {...props}>
      {children}
    </div>
  );
}

export default Card;
