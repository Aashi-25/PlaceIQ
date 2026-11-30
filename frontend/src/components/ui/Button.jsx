import { forwardRef } from "react";

const VARIANTS = {
  primary:
    "bg-stone-900 text-white hover:bg-emerald-700 border border-stone-900 hover:border-emerald-700 shadow-sm",
  secondary:
    "bg-white text-stone-800 hover:bg-stone-100 hover:border-stone-900 border border-stone-300 shadow-2xs",
  ghost:
    "bg-transparent text-stone-600 hover:text-stone-900 hover:bg-stone-200/60 border border-transparent",
  destructive:
    "bg-rose-50 text-rose-700 hover:bg-rose-100 border border-rose-200 shadow-2xs",
};

const SIZES = {
  sm: "h-8 px-3.5 text-[11px] rounded-full gap-1.5",
  md: "h-10 px-5 text-xs rounded-full gap-2",
  lg: "h-11 px-6 text-xs rounded-full gap-2",
};

function Spinner() {
  return (
    <svg
      className="h-3.5 w-3.5 animate-spin shrink-0"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <circle
        className="opacity-25"
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="3.5"
      />
      <path
        className="opacity-85"
        fill="currentColor"
        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
      />
    </svg>
  );
}

export const Button = forwardRef(function Button(
  {
    variant = "primary",
    size = "md",
    loading = false,
    disabled = false,
    leftIcon = null,
    rightIcon = null,
    type = "button",
    className = "",
    children,
    ...props
  },
  ref,
) {
  const isDisabled = disabled || loading;

  return (
    <button
      ref={ref}
      type={type}
      disabled={isDisabled}
      className={`inline-flex items-center justify-center font-bold uppercase tracking-wider transition-all duration-150 select-none active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600/60 focus-visible:ring-offset-2 focus-visible:ring-offset-[#FAF6F0] disabled:opacity-50 disabled:pointer-events-none cursor-pointer ${
        VARIANTS[variant] || VARIANTS.primary
      } ${SIZES[size] || SIZES.md} ${className}`}
      {...props}
    >
      {loading ? <Spinner /> : leftIcon ? <span className="shrink-0 flex items-center">{leftIcon}</span> : null}
      {children != null && <span>{children}</span>}
      {!loading && rightIcon ? <span className="shrink-0 flex items-center">{rightIcon}</span> : null}
    </button>
  );
});

export default Button;
