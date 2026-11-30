import { motion, useReducedMotion } from "framer-motion";
import { SNAPPY_SPRING, getMotionTransition } from "./motionConfig";

export function TabSelector({
  tabs = [],
  activeTab,
  onChange,
  layoutId = "activeTabPill",
  className = "",
  activeColor = "bg-[#1B4332] text-[#FAF6F0]",
  inactiveColor = "text-stone-600 hover:text-stone-900",
}) {
  const prefersReducedMotion = useReducedMotion();

  return (
    <div
      role="tablist"
      className={`inline-flex bg-[#EFE7DA]/85 border border-[#E7DFD3] p-1 rounded-full gap-1 max-w-full overflow-x-auto no-scrollbar whitespace-nowrap shadow-[inset_0_1px_2px_rgba(28,25,23,0.05)] ${className}`}
    >
      {tabs.map((tab) => {
        const key = typeof tab === "string" ? tab : tab.id || tab.value;
        const label = typeof tab === "string" ? tab : tab.label;
        const count = typeof tab === "object" ? tab.count : undefined;
        const isActive = activeTab === key;

        return (
          <button
            key={key}
            type="button"
            role="tab"
            aria-selected={isActive}
            onClick={() => onChange && onChange(key)}
            className={`relative px-3.5 sm:px-4 py-1.5 sm:py-2 text-[11px] sm:text-xs font-bold tracking-wide transition-colors rounded-full shrink-0 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600/50 ${
              isActive ? "text-[#FAF6F0]" : inactiveColor
            }`}
          >
            {isActive && (
              <motion.div
                layoutId={layoutId}
                className={`absolute inset-0 rounded-full shadow-sm ${activeColor}`}
                transition={getMotionTransition(prefersReducedMotion, SNAPPY_SPRING)}
              />
            )}
            <span className="relative z-10 inline-flex items-center gap-1.5">
              <span>{label}</span>
              {count != null && (
                <span
                  className={`font-mono tabular-nums text-[10px] px-1.5 py-0.5 rounded-full ${
                    isActive
                      ? "bg-white/15 text-[#FAF6F0]"
                      : "bg-stone-200/80 text-stone-700"
                  }`}
                >
                  {count}
                </span>
              )}
            </span>
          </button>
        );
      })}
    </div>
  );
}
