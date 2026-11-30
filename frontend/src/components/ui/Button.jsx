import { forwardRef } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { SNAPPY_SPRING, getMotionTransition } from "../motion/motionConfig";

const VARIANTS = {
  primary:
    "bg-[#1B4332] text-[#FAF6F0] hover:bg-[#143325] border border-[#1B4332] hover:border-[#143325] shadow-[0_2px_6px_rgba(27,67,50,0.22)]",
  secondary:
    "bg-[#FFFDF9] text-stone-800 hover:bg-[#F3ECE1] hover:border-stone-400 border border-[#DDD3C4] shadow-[0_1px_2px_rgba(28,25,23,0.05)]",
  ghost:
    "bg-transparent text-stone-600 hover:text-stone-900 hover:bg-[#EDE3D4]/60 border border-transparent",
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
  const prefersReducedMotion = useReducedMotion();
  const isDisabled = disabled || loading;

  return (
    <motion.button
      ref={ref}
      type={type}
      disabled={isDisabled}
      whileTap={isDisabled || prefersReducedMotion ? undefined : { scale: 0.97 }}
      transition={getMotionTransition(prefersReducedMotion, SNAPPY_SPRING)}
      className={`inline-flex items-center justify-center font-bold uppercase tracking-wider transition-colors duration-150 select-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600/60 focus-visible:ring-offset-2 focus-visible:ring-offset-[#FAF6F0] disabled:opacity-50 disabled:pointer-events-none cursor-pointer ${
        VARIANTS[variant] || VARIANTS.primary
      } ${SIZES[size] || SIZES.md} ${className}`}
      {...props}
    >
      {loading ? <Spinner /> : leftIcon ? <span className="shrink-0 flex items-center">{leftIcon}</span> : null}
      {children != null && <span>{children}</span>}
      {!loading && rightIcon ? <span className="shrink-0 flex items-center">{rightIcon}</span> : null}
    </motion.button>
  );
});

export default Button;
