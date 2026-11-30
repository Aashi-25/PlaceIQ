import { motion, useReducedMotion } from "framer-motion";
import { SMOOTH_SPRING, getMotionTransition } from "./motionConfig";

function DigitColumn({ digit, prefersReducedMotion }) {
  return (
    <div className="h-[1em] overflow-hidden inline-block relative leading-none">
      <motion.div
        initial={false}
        animate={{ y: `-${digit * 10}%` }}
        transition={getMotionTransition(prefersReducedMotion, SMOOTH_SPRING)}
        className="flex flex-col items-center"
      >
        {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => (
          <span key={n} className="h-[1em] flex items-center justify-center">
            {n}
          </span>
        ))}
      </motion.div>
    </div>
  );
}

export function RollingNumber({ value, prefix = "", suffix = "", className = "" }) {
  const prefersReducedMotion = useReducedMotion();
  const safeVal = Number.isFinite(Number(value)) ? Math.round(Number(value)) : 0;
  const numStr = String(safeVal);

  return (
    <span className={`inline-flex items-center font-mono tabular-nums ${className}`}>
      {prefix && <span>{prefix}</span>}
      {numStr.split("").map((char, idx) => {
        if (/\d/.test(char)) {
          return (
            <DigitColumn
              key={idx}
              digit={parseInt(char, 10)}
              prefersReducedMotion={prefersReducedMotion}
            />
          );
        }
        return <span key={idx}>{char}</span>;
      })}
      {suffix && <span>{suffix}</span>}
    </span>
  );
}
