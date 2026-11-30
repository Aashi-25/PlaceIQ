import { useState } from "react";

export function InfoTooltip({ text, label = "More info", className = "" }) {
  const [open, setOpen] = useState(false);

  return (
    <span
      className={`relative inline-flex items-center ${className}`}
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        onBlur={() => setOpen(false)}
        aria-label={label}
        className="w-4 h-4 rounded-full border border-stone-300 bg-[#FAF6F0] text-stone-500 hover:text-stone-900 hover:border-stone-500 text-[10px] font-mono font-bold inline-flex items-center justify-center transition-colors cursor-pointer shrink-0"
      >
        ?
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute left-1/2 -translate-x-1/2 bottom-full mb-2 w-60 rounded-xl bg-stone-900 text-[#FAF6F0] text-[11px] font-normal normal-case tracking-normal px-3 py-2 shadow-xl z-50 leading-relaxed pointer-events-none"
        >
          {text}
        </span>
      )}
    </span>
  );
}

export default InfoTooltip;
