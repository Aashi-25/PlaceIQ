import { motion } from "framer-motion";

function DigitColumn({ digit }) {
  return (
    <div className="h-[1em] overflow-hidden inline-block relative leading-none">
      <motion.div
        initial={false}
        animate={{ y: `-${digit * 10}%` }}
        transition={{ type: "spring", stiffness: 280, damping: 28 }}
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
  const numStr = String(Math.round(value));
  return (
    <span className={`inline-flex items-center font-mono ${className}`}>
      {prefix && <span>{prefix}</span>}
      {numStr.split("").map((char, idx) => {
        if (/\d/.test(char)) {
          return <DigitColumn key={idx} digit={parseInt(char, 10)} />;
        }
        return <span key={idx}>{char}</span>;
      })}
      {suffix && <span>{suffix}</span>}
    </span>
  );
}
