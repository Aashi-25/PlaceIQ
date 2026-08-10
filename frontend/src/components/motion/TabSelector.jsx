import { motion } from "framer-motion";

export function TabSelector({
  tabs = [],
  activeTab,
  onChange,
  layoutId = "activeTabPill",
  className = "",
  activeColor = "bg-emerald-500 text-white",
  inactiveColor = "text-stone-600 hover:text-stone-900",
}) {
  return (
    <div className={`flex bg-stone-200/70 p-1.5 rounded-full gap-1 ${className}`}>
      {tabs.map((tab) => {
        const key = typeof tab === "string" ? tab : tab.id || tab.value;
        const label = typeof tab === "string" ? tab : tab.label;
        const isActive = activeTab === key;

        return (
          <button
            key={key}
            type="button"
            onClick={() => onChange && onChange(key)}
            className={`relative px-5 py-2 text-xs font-bold uppercase tracking-wider transition-colors rounded-full ${
              isActive ? "text-white" : inactiveColor
            }`}
          >
            {isActive && (
              <motion.div
                layoutId={layoutId}
                className={`absolute inset-0 rounded-full ${activeColor}`}
                transition={{ type: "spring", stiffness: 500, damping: 35 }}
              />
            )}
            <span className="relative z-10">{label}</span>
          </button>
        );
      })}
    </div>
  );
}
